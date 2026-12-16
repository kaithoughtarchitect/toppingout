"""Burst: run a job's mutation probes side by side, each on its own cloud machine.

    python burst_probes.py <probe harness> [P01 P03 ...] [--cwd <worktree>]

The harness is the job's own copy of snippets/mutation_probes.py, unchanged: each machine runs that file's own probe()
on a private copy of the code, so BITES, GREEN, DIRTY and UNRUN mean exactly what they mean on your machine. Around it,
four checks that only matter on another machine: the code under test loads from that copy; the named tests pass there
before anything is broken; the broken file is still valid Python; and the file and its tests are back to green after.
Any check that fails makes the probe UNRUN, never BITES.

Exit 0: every probe bites. Exit 1: any other answer. Exit 75: the cloud couldn't answer, or ran out of time. Exit 76:
probes that belong on this machine (a service variable is set). On 75 and 76 run the harness itself, as without Burst.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import re
import shlex
import sys
import time
from pathlib import Path
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burst_cloud import Fleet, Payload, active_snapshot, client, env_prefix, package_check, payload_for, prepare, say, snapshot_meta, stop_on_signal  # noqa: E402
from burst_files import SETTINGS, BurstError, Settings, find_root, load_settings, plain_output, require_yes  # noqa: E402

COPY = "/tmp/probe_copy"
HOME = "/tmp/burst_probe"
MARK = "BURST-PROBE "
SETUP_S = 300                           # on top of each round of probes: waking the snapshot, the upload

# Runs on the machine, beside the harness. Every verdict is the harness's own; this only refuses one it can't trust.
DRIVER = r'''
import importlib.util, json, sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("job_probes", sys.argv[1])
h = importlib.util.module_from_spec(spec)
sys.modules["job_probes"] = h          # before exec_module: a dataclass looks its module up here
spec.loader.exec_module(h)
p = next(x for x in h.PROBES if x.name.split()[0].upper() == sys.argv[2])
name, runs, real = p.name, [], h.run_tests

def run_tests(tests, extra=None):
    ok, output = real(tests, extra)
    runs.append((ok, output))
    return ok, output

def answer(line):
    print("BURST-PROBE " + json.dumps(line))
    sys.exit(0)

ok, output = real(p.tests, p.env)
seen = h.counts(output)
if not ok or seen["ran"] == 0 or seen["ran"] == seen["skipped"]:
    answer(f"UNRUN    {name}: its tests don't pass on the cloud machine before anything is broken. Nothing proved.\n{output[-400:]}")
path = Path(h.ROOT) / p.path
if path.suffix == ".py" and not p.delete:
    text = path.read_text(encoding="utf-8")
    try:
        compile(text.replace(p.old, p.new, 1), str(path), "exec")
    except (SyntaxError, ValueError) as e:
        answer(f"UNRUN    {name}: the broken file isn't valid Python ({e}), so any test would fail. Nothing proved.")
h.run_tests = run_tests
line = h.probe(p)
if line.startswith("BITES"):
    broken, restored = runs[0][1], runs[-1]
    if any(m in broken for m in ("SyntaxError:", "IndentationError:", "TabError:", "ERROR collecting ")):
        line = f"UNRUN    {name}: the broken run crashed while loading instead of failing a test. Nothing proved.\n{broken[-400:]}"
    elif not restored[0]:
        line = f"UNRUN    {name}: its tests aren't green again after the file was put back.\n{restored[1][-400:]}"
answer(line)
'''


def load_harness(path: Path, root: Path) -> Any:
    """The job's harness, read against this tree. Registered in sys.modules first, or its dataclass fails to load."""
    before = os.environ.get("PROBE_ROOT")
    os.environ["PROBE_ROOT"] = str(root)
    try:
        spec = importlib.util.spec_from_file_location("burst_job_probes", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["burst_job_probes"] = mod
        spec.loader.exec_module(mod)
        return mod
    finally:
        if before is None:
            os.environ.pop("PROBE_ROOT", None)
        else:
            os.environ["PROBE_ROOT"] = before


def chosen(mod: Any, ids: Sequence[str]) -> list:
    known = {p.name.split()[0].upper(): p for p in mod.PROBES}
    if not known:
        raise SystemExit("the probe list is empty; an empty harness would otherwise exit 0")
    if len(known) != len(mod.PROBES):
        raise SystemExit("two probes share an id (the first word of the name)")
    unknown = sorted({i.upper() for i in ids} - set(known))
    if unknown:
        raise SystemExit(f"unknown probe id(s): {', '.join(unknown)} (known: {', '.join(sorted(known))})")
    return [p for k, p in known.items() if not ids or k in {i.upper() for i in ids}]


async def run_probe(fleet: Fleet, gate: asyncio.Semaphore, p: Payload, s: Settings, harness: Path, pid: str, name: str, timeout: float) -> str:
    async with gate:
        box = await fleet.open(pid)
        try:
            await prepare(box, p, s, dest=COPY)
            await box.process.exec(f"mkdir -p {HOME}", timeout=30)
            remote = f"{HOME}/{harness.name}"
            await box.fs.upload_file(harness.read_bytes(), remote, timeout=60)
            await box.fs.upload_file(DRIVER.encode("utf-8"), f"{HOME}/driver.py", timeout=60)
            res = await box.process.exec(
                env_prefix(s, COPY) + f"export PROBE_ROOT={COPY}; cd {COPY} && {{ {package_check(s, COPY)} 2>&1 || exit 97; }} && "
                f"python {HOME}/driver.py {shlex.quote(remote)} {shlex.quote(pid)} 2>&1", timeout=int(timeout))
        except BurstError:
            raise
        except Exception as e:                          # noqa: BLE001
            raise BurstError(f"probe {pid}: its machine was lost: {type(e).__name__}: {e}") from None
        finally:
            await fleet.close(box)
    out = res.result or ""
    if res.exit_code == 97:
        raise BurstError(f"probe {pid}: {out.strip()[-400:]}")
    lines = [ln for ln in out.splitlines() if ln.startswith(MARK)]
    if not lines:
        return f"UNRUN    {name}: the probe stopped before it gave an answer (exit {res.exit_code}).\n{out.strip()[-600:]}"
    return json.loads(lines[-1][len(MARK):])


async def run_all(s: Settings, cwd: Path, harness: Path, probes: Sequence[Any], timeout: float) -> list:
    async with client() as daytona:
        fleet = Fleet(daytona.v0, s, f"probes-{int(time.time())}-{os.getpid()}", timeout)
        jobs: list = []
        with stop_on_signal():
            try:
                snap = await active_snapshot(fleet.v0, s)
                p = payload_for(cwd, s, await snapshot_meta(fleet, snap))
                gate = asyncio.Semaphore(s.machines)
                jobs = [asyncio.ensure_future(run_probe(fleet, gate, p, s, harness, q.name.split()[0].upper(), q.name, timeout)) for q in probes]
                return list(await asyncio.gather(*jobs))
            finally:
                for j in jobs:
                    j.cancel()
                await asyncio.gather(*jobs, return_exceptions=True)
                await fleet.close_all()


def main(argv: Sequence[str]) -> int:
    plain_output()
    ap = argparse.ArgumentParser(description="Run a job's mutation probes on cloud machines.")
    ap.add_argument("harness")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--timeout", type=int, default=1200, help="seconds for each probe's machine")
    ap.add_argument("--settings", default=str(SETTINGS))
    args = ap.parse_args(argv)
    harness = Path(args.harness).resolve()
    if not harness.is_file() or not re.fullmatch(r"[A-Za-z0-9_.-]+\.py", harness.name):
        print(f"no such probe harness: {harness}")
        return 2
    try:
        s = load_settings(Path(args.settings))
        require_yes(s)
        for var in s.keep_local_env:
            if os.environ.get(var, "").strip():
                say(f"{var} is set: these probes use a service on this machine")
                return 76
        root, _ = find_root(Path(args.cwd))
        mod = load_harness(harness, root)
        mod.ROOT = root
        probes = chosen(mod, args.ids)
        if mod.check_anchors(probes):                   # free, and here: a rotten anchor never costs a machine
            return 1
        mod.audit(probes)
        rounds = -(-len(probes) // max(1, s.machines))  # more probes than machines: they queue
        whole = args.timeout * rounds + SETUP_S
        lines = asyncio.run(asyncio.wait_for(run_all(s, root, harness, probes, args.timeout), whole))
    except BurstError as e:
        say(f"NO ANSWER: {e}")
        return 75
    except (asyncio.CancelledError, KeyboardInterrupt):
        say("stopped by a signal; every machine was deleted")
        return 130
    except (asyncio.TimeoutError, TimeoutError):
        say(f"NO ANSWER: the probes took more than {whole}s in the cloud; every machine was deleted")
        return 75
    except Exception as e:                              # noqa: BLE001  a bug here must never read as a failed probe
        say(f"NO ANSWER: {type(e).__name__}: {e}")
        return 75
    print(f"mutation probes - {len(probes)} of {len(mod.PROBES)}, each on its own cloud machine\n")
    for line in lines:
        print(" ", line)
    bit = sum(1 for line in lines if line.startswith("BITES"))
    print(f"\n{bit}/{len(lines)} bite")
    return 0 if lines and bit == len(lines) == len(probes) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
