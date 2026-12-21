"""Burst: run one pytest command across many cloud machines and write one ordinary pytest output.

burst-adapter.sh calls this from the repo's test adapter; nobody needs to call it by hand.

    python burst_pytest.py --cwd <folder> --out <file> --exit-file <file> [--timeout <s>] [--state <folder>] [--adapter <text>] -- <pytest arguments>
    python burst_pytest.py --cwd <folder> --why [--adapter <text>] -- <pytest arguments>      says where this run would go; runs nothing

Exit 0:  the answer is in --out and --exit-file, with pytest's own exit codes (0 passed, 1 failures, 5 no tests).
Exit 76: this run belongs on this machine (a few files, a database, coverage, a flag of the adapter's own that
         burst.json's pytest_args lacks ...). Nothing was sent. A few whole files that burst.json's slow_paths names
         go all the same, spread over every machine.
Exit 75: the cloud couldn't give a whole answer (no snapshot, no room on the account, a machine died, a missing
         dependency, starting the machines took the run's time). Nothing is in --out: the adapter runs the tests on
         this machine, so the cloud is never why a test run goes red.
"""
from __future__ import annotations

import argparse
import asyncio
import fnmatch
import json
import os
import re
import shlex
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burst_cloud import (META_DIR, RUN, WORK, Fleet, Payload, active_snapshot, client, env_prefix, package_check, payload_for, prepare,  # noqa: E402
                         say, snapshot_meta, stop_on_signal, write_whole)
from burst_files import CACHE_PARTS, SETTINGS, BurstError, Settings, clean, find_root, listed, load_settings, plain_output, read_text, refusal, require_yes, section  # noqa: E402

DONE, CLOUD_FAILED, LOCAL = 0, 75, 76
FEW = 4                                 # fewer test files than this: starting machines costs more than it saves
MARK = "\nBURST-RAN "
TAKES_VALUE = {
    "-c", "-k", "-m", "-n", "-o", "-p", "-r", "-W", "--basetemp", "--capture", "--confcutdir", "--config-file", "--cov", "--cov-config",
    "--cov-report", "--deselect", "--dist", "--durations", "--durations-min", "--durations-path", "--group", "--ignore",
    "--ignore-glob", "--import-mode", "--junit-prefix", "--junit-xml", "--junitxml", "--log-cli-level", "--log-file", "--log-level",
    "--maxfail", "--maxprocesses", "--numprocesses", "--override-ini", "--pdbcls", "--pythonwarnings", "--rootdir", "--show-capture",
    "--splits", "--splitting-algorithm", "--tb", "--timeout", "--timeout-method", "--tx", "--verbosity",
}
STAYS = {                               # flags that need this machine: its files, its screen, its earlier results
    "-c": "its own config file", "-f": "a watch loop", "-h": "help", "-V": "help", "--basetemp": "a local folder", "--cache-clear": "the local cache",
    "--cache-show": "the local cache", "--co": "a listing", "--collect-only": "a listing", "--confcutdir": "a local folder",
    "--config-file": "its own config file", "--debug": "a debug file", "--durations-path": "its own split", "--ff": "the local cache",
    "--failed-first": "the local cache", "--fixtures": "a listing", "--fixtures-per-test": "a listing", "--group": "its own split",
    "--help": "help", "--html": "a report file", "--json-report": "a report file", "--json-report-file": "a report file",
    "--junit-xml": "a report file", "--junitxml": "a report file", "--last-failed": "the local cache", "--lf": "the local cache",
    "--log-file": "a log file", "--looponfail": "a watch loop", "--markers": "a listing", "--new-first": "the local cache", "--nf": "the local cache",
    "--pdb": "the debugger", "--report-log": "a report file", "--rootdir": "a local folder", "--setup-only": "a listing",
    "--setup-plan": "a listing", "--splits": "its own split", "--stepwise": "the local cache", "--store-durations": "its own split",
    "--sw": "the local cache", "--trace": "the debugger", "--version": "help",
}
OURS = {"-n", "--numprocesses", "--dist", "--maxprocesses", "--tx"}     # Burst sets these: "auto" sees the host's CPUs, not the machine's


# ---- where does this run go? ----------------------------------------------------------------------------------------

def parse(args: Sequence[str]) -> tuple:
    """([(flag, value or None, the words themselves)], [test paths])."""
    flags, targets, i, args = [], [], 0, list(args)
    while i < len(args):
        word = args[i]
        i += 1
        if word == "--":
            targets += args[i:]
            break
        if not word.startswith("-") or word == "-":
            targets.append(word)
            continue
        name, eq, value = word.partition("=")
        if not word.startswith("--") and not eq and word[:2] in TAKES_VALUE and len(word) > 2:
            name, eq, value = word[:2], "=", word[2:]                   # -mslow, -n4, -rfE
        if eq:
            flags.append((name, value, [word]))
        elif name in TAKES_VALUE and i < len(args):
            flags.append((name, args[i], [word, args[i]]))
            i += 1
        else:
            flags.append((name, None, [word]))
    return flags, targets


def leaves_out(expr: str, marker: str) -> bool:
    """True when a -m expression surely leaves the marker's tests out: "not db", "not db and not slow"."""
    expr = expr.strip()
    while expr.startswith("(") and expr.endswith(")") and "(" not in expr[1:] and ")" not in expr[:-1]:
        expr = expr[1:-1].strip()
    terms = re.split(r"\s+and\s+", expr)
    return (not re.search(r"\bor\b|[()]", expr)
            and any(re.fullmatch(rf"not\s+{re.escape(marker)}", t.strip()) for t in terms)
            and not any(t.strip() == marker for t in terms))


def count_files(cwd: Path, targets: Sequence[str], s: Settings, stop: int) -> int:
    """How many test files these paths cover, counting no further than stop."""
    seen = set()
    for t in targets or ["."]:
        path = cwd / t.split("::", 1)[0]
        if path.is_file():
            seen.add(path.resolve())
        for folder, dirs, names in os.walk(path) if path.is_dir() else ():
            dirs[:] = [d for d in dirs if d not in CACHE_PARTS and not d.startswith(".")]
            seen.update((Path(folder) / n).resolve() for n in names if any(fnmatch.fnmatch(n, p) for p in s.test_files))
            if len(seen) >= stop:
                return len(seen)
    return len(seen)


def relative_targets(cwd: Path, targets: Sequence[str]) -> Optional[list]:
    """The test paths as the cloud will see them, or None when one is outside the code that is sent."""
    root, out = find_root(cwd)[0], []
    for t in targets:
        path, sep, test = t.partition("::")
        full = (cwd / path).resolve()
        if not full.exists() or (full != root and root not in full.parents):
            return None
        rel = os.path.relpath(full, cwd.resolve()).replace(os.sep, "/")
        out.append(rel + sep + test)
    return out


PYTEST_CONFIGS = (("pytest.ini", ""), (".pytest.ini", ""), ("pyproject.toml", "tool.pytest.ini_options"), ("tox.ini", "pytest"),
                  ("setup.cfg", "tool:pytest"))


def pytest_config(start: Path) -> tuple:
    """(its folder, its addopts as words) for the config file pytest reads from here, found as pytest finds it; (None, [])."""
    for folder in (start, *start.parents):
        for name, part in PYTEST_CONFIGS:
            text = read_text(folder / name) if (folder / name).is_file() else None
            if text is not None and (not part or re.search(rf"^\[{re.escape(part)}\]", text, re.M)):
                return folder, addopts(section(text, part or "pytest"))
    return None, []


def addopts(body: str) -> list:
    """The words of an addopts line: ini (continued on indented lines), a toml string or a toml list."""
    listed = re.search(r"^addopts\s*=\s*\[(.*?)\]", body, re.M | re.S)
    if listed:
        return [a or b for a, b in re.findall(r'"([^"]*)"|\'([^\']*)\'', listed.group(1))]
    m = re.search(r"^addopts\s*=[ \t]*(.*(?:\n[ \t]+\S.*)*)", body, re.M)
    value = (m.group(1) if m else "").strip()
    if value[:1] in ("'", '"') and value[-1:] == value[:1]:
        value = value[1:-1]
    try:
        return shlex.split(value)
    except ValueError:
        return []


QUIET = OURS | {"-r", "--durations", "--durations-min", "--tb", "--color", "--code-highlight", "--quiet", "--verbose", "--no-header", "-l", "--showlocals"}


def adapter_flags(text: str) -> list:
    """The pytest flags an adapter's run_tests adds itself, as parse() gives them, leaving out what only changes the output
    and what a variable sets (${TEST_WORKERS:+-n ...}, "$@")."""
    text = re.sub(r"\$\{[^{}]*\}", " ", text or "")
    m = re.search(r"(?:^|\s)(?:-m\s+pytest|[^\s=;|&<>]*pytest(?:\.exe)?)(?=\s)([^\n;|&<>]*)", text)
    try:
        words = shlex.split(re.split(r'"?\$[@*]"?', m.group(1))[0]) if m else []
    except ValueError:
        return []
    return [(n, v, w) for n, v, w in parse(words)[0] if n not in QUIET and not re.fullmatch(r"-[qv]+", n) and not any("$" in x for x in w)]


def mentions(cwd: Path, targets: Sequence[str], s: Settings, marker: str, start: Path, top: Optional[Path]) -> bool:
    """Does a test file or conftest.py this run reads name the marker? Code sets a marker, so its name is in a file.
    start: where the targets meet; top: the config file's folder, where pytest stops loading conftest.py files.
    Folders the upload skips (the records, say) are left out: they aren't in the cloud copy either."""
    said = re.compile(rf"mark\.{re.escape(marker)}\b|[\"']{re.escape(marker)}[\"']")
    root, files, up = find_root(cwd)[0], [], [start, *start.parents]
    stop = (top or cwd).resolve()                       # no config file: pytest's rootdir is where it was started
    for folder in up[:up.index(stop) + 1] if stop in up else [start]:
        files.append(folder / "conftest.py")
    for t in targets or ["."]:
        path = cwd / t.split("::", 1)[0]
        files.append(path)
        for folder, dirs, names in os.walk(path) if path.is_dir() else ():
            rel = os.path.relpath(folder, root).replace(os.sep, "/")
            rel = "" if rel == "." else rel + "/"
            dirs[:] = [d for d in dirs if d not in CACHE_PARTS and not d.startswith(".") and not listed(f"{rel}{d}/", s.skip)]
            files += [Path(folder) / n for n in names if n == "conftest.py" or any(fnmatch.fnmatch(n, p) for p in s.test_files)]
    return any(f.is_file() and said.search(read_text(f)) for f in files)


def all_slow(cwd: Path, targets: Sequence[str], s: Settings) -> bool:
    """True when every target is a whole test file or folder in (or under) one of burst.json's slow_paths. A single test
    (file::test) never is: a check that narrow belongs on this machine."""
    if not s.slow_paths or not targets:
        return False
    root = find_root(cwd)[0]
    slow = [(root / p).resolve() for p in s.slow_paths]
    for t in targets:
        full = (cwd / t).resolve()
        if "::" in t or not any(full == p or p in full.parents for p in slow):
            return False
    return True


def machines_for(cwd: Path, targets: Sequence[str], s: Settings, files: int) -> int:
    """How many machines a run takes: no more than it has files, except a run of slow_paths, which spreads its tests over
    every machine (pytest-split leaves a machine with no share an empty run, which counts as finished)."""
    if all_slow(cwd, targets, s):
        return s.machines
    return min(s.machines, max(1, files), len(targets) if targets and all("::" in t for t in targets) else s.machines)


def stays_local(args: Sequence[str], s: Settings, cwd: Path, env: Mapping[str, str], adapter: str = "") -> str:
    """Why this run belongs on this machine, or "" when it may go to the cloud. Force never beats a service or coverage.
    adapter: the text of the adapter's own run_tests, whose flags the cloud run must have too."""
    for name in s.keep_local_env:
        if env.get(name, "").strip():
            return f"{name} is set: these tests use a service on this machine"
    if env.get("PYTEST_ADDOPTS", "").strip():
        return "PYTEST_ADDOPTS is set on this machine"
    flags, targets = parse(args)
    keyword = False
    for name, value, _ in flags:
        if name.startswith("--cov"):
            return "coverage is measured on this machine"
        if name in STAYS:
            return f"{name} needs this machine ({STAYS[name]})"
        if (name in ("-n", "--numprocesses") and value in ("0", "1")) or (name == "-p" and value == "no:xdist"):
            return "it asks for one process"
        for marker in s.keep_local_markers:
            if name in ("-m", "-k") and re.search(rf"{re.escape(marker)}", value or "", re.I) and not (name == "-m" and leaves_out(value, marker)):
                return f"{name} {value!r} can select {marker} tests, which use a service on this machine"
        keyword = keyword or name == "-k"
    have = {(n, v) for n, v, _ in parse([*s.pytest_args, *args])[0]}
    missing = [shlex.join(w) for n, v, w in adapter_flags(adapter) if (n, v) not in have]
    if missing:
        return f"the adapter's run_tests adds {', '.join(missing)}, which pytest_args in burst.json doesn't: add it there and run the proof again"
    if relative_targets(cwd, targets) is None:
        return "a test path isn't in the code that would be sent"
    if env.get("FOREMAN_BURST_FORCE", "").strip() != "1":
        if keyword:
            return "-k picks a few tests"
        n = count_files(cwd, targets, s, FEW)
        if n < FEW and not all_slow(cwd, targets, s):
            return f"only {n} test file(s)"
    if s.keep_local_markers:                                # the -m pytest ends up with: the last one, the ini's addopts first
        paths = [(cwd / t.split("::", 1)[0]).resolve() for t in targets] or [cwd.resolve()]
        start = Path(os.path.commonpath([str(p) for p in paths]))  # where pytest starts looking for its config file
        start = start if start.is_dir() else start.parent
        top, opts = pytest_config(start)
        chosen = [v for n, v, _ in parse([*opts, *s.pytest_args, *args])[0] if n == "-m"]
        for marker in s.keep_local_markers:
            if not (chosen and leaves_out(chosen[-1], marker)) and mentions(cwd, targets, s, marker, start, top):
                return (f"it can select {marker} tests (no -m leaves them out), which use a service on this machine. If they skip "
                        f"without it, take {marker} out of keep_local_markers in burst.json")
    return ""


# ---- one machine ----------------------------------------------------------------------------------------------------

@dataclass
class Part:
    number: int
    exit_code: int
    output: str
    ran: dict
    seconds: float = 0.0


def pytest_command(p: Payload, s: Settings, number: int, parts: int, flags: Sequence[tuple], targets: Sequence[str], timed: bool) -> str:
    here = f"{p.workdir}/{p.sub}" if p.sub else p.workdir
    ran = f"{p.workdir}/{META_DIR}/ran.json"
    kept = [w for name, _, words in flags if name not in OURS for w in words]
    names = {f[0] for f in flags}
    cmd = ["python", "-m", "pytest", "-p", "burst_plugin", "-n", str(s.workers), "--dist", "worksteal"]
    if "-r" not in names:
        cmd.append("-rfE")
    if "--durations" not in names:
        cmd.append("--durations=30")
    if parts > 1:
        cmd += ["--splits", str(parts), "--group", str(number), "--splitting-algorithm", "least_duration"]
        if timed:
            cmd += ["--durations-path", f"{p.workdir}/{META_DIR}/times.json"]
    cmd += [*s.pytest_args, *kept, *targets]
    check = package_check(s, p.workdir) if p.is_git else "true"
    return (env_prefix(s, p.workdir) + f"export BURST_RAN={shlex.quote(ran)}; rm -f {shlex.quote(ran)}; cd {shlex.quote(here)} && "
            f"{{ {check} 2>&1 || exit 97; }} && {{ {shlex.join(cmd)} 2>&1; rc=$?; printf '\\nBURST-RAN '; "
            f"cat {shlex.quote(ran)} 2>/dev/null; exit $rc; }}")


async def run_part(fleet: Fleet, gate: asyncio.Semaphore, p: Payload, s: Settings, number: int, parts: int,
                   flags: Sequence[tuple], targets: Sequence[str], timed: bool, timeout: float, clock: dict) -> Part:
    """One machine, one part of the suite. A start that fails is tried once more on a new machine; a test run never is.
    clock["tests"]: when the first machine began its tests."""
    async with gate:
        for last in (False, True):
            box = None
            try:
                box = await fleet.open(str(number))
                await prepare(box, p, s)
                break
            except Exception as e:                      # noqa: BLE001
                if box is not None:
                    await fleet.close(box)
                if last:
                    raise e if isinstance(e, BurstError) else BurstError(f"machine {number} didn't start: {type(e).__name__}: {e}") from None
            except asyncio.CancelledError:
                if box is not None:
                    await fleet.close(box)
                raise
        started = time.monotonic()
        clock.setdefault("tests", started)
        try:
            res = await box.process.exec(pytest_command(p, s, number, parts, flags, targets, timed), timeout=int(timeout))
        except Exception as e:                          # noqa: BLE001
            raise BurstError(f"machine {number} was lost during its tests: {type(e).__name__}: {e}") from None
        finally:
            await fleet.close(box)
    text, _, raw = (res.result or "").rpartition(MARK)
    code = int(res.exit_code)
    if code not in (0, 1, 5) or not raw:
        why = {97: "the tests would not have used the code that was sent", 2: "pytest stopped early (a missing dependency?)",
               4: "pytest refused its arguments (is pytest-xdist installed there?)", 137: "killed, most likely out of memory: lower \"workers\" in burst.json"}
        tail = (text or res.result or "").strip()[-600:]
        raise BurstError(f"machine {number}: {why.get(code, 'pytest did not finish')} (exit {code})\n{tail}")
    try:
        ran = json.loads(raw)
    except ValueError:
        raise BurstError(f"machine {number} sent back an unreadable list of its tests") from None
    return Part(number, code, text, ran, time.monotonic() - started)


# ---- one answer -----------------------------------------------------------------------------------------------------

def check_whole(parts: Sequence[Part], stops_early: bool) -> None:
    """Every test must have run on exactly one machine, or the answer proves nothing."""
    lists = {(p.ran.get("list"), p.ran.get("total")) for p in parts}
    if len(lists) != 1 or None in next(iter(lists)):
        raise BurstError("the machines didn't collect the same tests in the same order, so some could have been missed")
    total, given = parts[0].ran["total"], sum(p.ran.get("selected", 0) for p in parts)
    names = [t for p in parts for t in p.ran.get("times", {})]
    if given != total or len(set(names)) != len(names) or (len(names) != total and not stops_early):
        raise BurstError(f"the machines ran {len(set(names))} of {total} tests")


COUNT = re.compile(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors?)\b")
# pytest's closing line; -q prints it without the borders
LAST = re.compile(r"^(?:=+ )?(?P<body>(?:\d+ \w+|no tests ran)(?:, \d+ \w+)*) in [0-9.]+s(?: \([0-9:]+\))?(?: =+)?\s*$", re.M)


def counted(p: Part) -> dict:
    """{word: n} for one part: the plugin's own tally, or (from an older plugin) the part's closing line."""
    if isinstance(p.ran.get("counts"), dict):
        return {("errors" if w == "error" else w): int(n) for w, n in p.ran["counts"].items() if n}
    closing, out = LAST.findall(p.output), {}
    for n, word in COUNT.findall(closing[-1] if closing else ""):
        word = "errors" if word.startswith("error") else word
        out[word] = out.get(word, 0) + int(n)
    return out


MISSING = re.compile(r"No such file or directory: '([^'\n]+)'")


def left_here(parts: Sequence[Part], s: Settings, sub: str = "") -> list:
    """The files a cloud run didn't find because "skip" kept them on this machine: that failure is the upload's, not the code's."""
    found = set()
    for raw in MISSING.findall("\n".join(p.output for p in parts)):
        path = raw.replace("\\", "/")
        inside = next((path[len(d) + 1:] for d in (WORK, RUN) if path.startswith(d + "/")), None)
        if inside is None and path.startswith("/"):
            continue                                    # a temp folder, or somewhere else on the machine
        rel = clean(inside if inside is not None else f"{sub}/{path}" if sub else path)
        if refusal(rel, s) == "skip":
            found.add(rel)
    return sorted(found)


def report(parts: Sequence[Part], code: int, wall: float, machine_s: float, head: str, left: Sequence[str] = ()) -> str:
    """One output for the whole run. It ends with pytest's own closing line, so every reader of a pytest output reads it right."""
    lines, totals = [head], {}
    for p in sorted(parts, key=lambda x: x.number):
        text = p.output.strip("\n")
        if code != 5 and p.exit_code == 5:              # an empty part of a full run is not "no tests ran"
            text = text.replace("no tests ran", "no tests in this part")
        for word, n in counted(p).items():
            totals[word] = totals.get(word, 0) + n
        lines += [f"===== PART {p.number} of {len(parts)} (exit {p.exit_code}) =====", text]
    if left:
        lines.append("[burst] these missing files are in a folder \"skip\" keeps on this machine, so the error happens only in the cloud "
                     "(write the file's path out in the test and it is sent, or take the folder out of \"skip\"): " + ", ".join(left))
    lines.append(f"===== BURST SUMMARY: {len(parts)} machines, {machine_s:.0f}s of machine time =====")
    body = ", ".join(f"{totals[w]} {'error' if w == 'errors' and totals[w] == 1 else w}"
                     for w in ("failed", "passed", "skipped", "xfailed", "xpassed", "errors") if totals.get(w)) or "no tests ran"
    lines.append(f"===== {body} in {wall:.2f}s =====")
    return "\n".join(lines) + "\n"


def exit_code(parts: Sequence[Part]) -> int:
    codes = {p.exit_code for p in parts}
    return 5 if codes == {5} else 1 if 1 in codes else 0


def read_times(state: Optional[Path]) -> dict:
    try:
        data = json.loads((state / ".burst-times.json").read_text(encoding="utf-8")) if state else {}
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


async def burst(args: argparse.Namespace, s: Settings, pytest_args: Sequence[str], clock: dict) -> tuple:
    """(output, exit code) for the whole run, or BurstError."""
    cwd, state = Path(args.cwd).resolve(), Path(args.state) if args.state else None
    flags, targets = parse(pytest_args)
    targets = relative_targets(cwd, targets) or []
    started = time.monotonic()
    async with client() as daytona:
        fleet = Fleet(daytona.v0, s, f"run-{int(time.time())}-{os.getpid()}", args.timeout)
        jobs: list = []
        try:
            snap = await active_snapshot(fleet.v0, s)
            meta = await snapshot_meta(fleet, snap)
            times = read_times(state)
            p = payload_for(cwd, s, meta, times)
            if not p.is_git:
                times = {}
            files = count_files(cwd, targets, s, s.machines)
            parts = machines_for(cwd, targets, s, files)
            say(f"{parts} machines, {p.sent} file(s) sent, {p.deleted} removed"
                + (", dependencies changed: reinstalling (rebuild the snapshot to save this time)" if p.reinstall else ""))
            gate = asyncio.Semaphore(s.machines)
            jobs = [asyncio.ensure_future(run_part(fleet, gate, p, s, i, parts, flags, targets, bool(times), args.timeout, clock))
                    for i in range(1, parts + 1)]
            done = await asyncio.gather(*jobs)
        finally:
            for j in jobs:
                j.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)
            await fleet.close_all()
    check_whole(done, stops_early=any(f[0] in ("-x", "--exitfirst", "--maxfail") for f in flags))
    code, wall = exit_code(done), time.monotonic() - started
    if state and p.is_git:
        fresh = dict(read_times(state))
        for d in done:
            fresh.update(d.ran.get("times", {}))
        write_whole(state / ".burst-times.json", json.dumps(fresh, sort_keys=True))
    head = f"[burst] {parts} machines x {s.workers} workers, {p.sent} file(s) sent, snapshot {s.snapshot}"
    return report(done, code, wall, fleet.seconds, head, left_here(done, s, p.sub)), code


async def guarded(args: argparse.Namespace, s: Settings, pytest_args: Sequence[str]) -> tuple:
    """burst(), with the two ways it can be stopped turned into pytest-style answers. The machines are gone in both.
    Out of time is a hang (124) only when the tests had at least half of it; when starting the machines (a reinstall, a
    slow snapshot) took the time, the cloud gave no answer and the tests run here."""
    clock: dict = {}
    with stop_on_signal():
        try:
            return await asyncio.wait_for(burst(args, s, pytest_args, clock), args.timeout)
        except asyncio.CancelledError:
            return "[burst] stopped by a signal; every machine was deleted\n", 130
        except (asyncio.TimeoutError, TimeoutError):
            began = clock.get("tests")
            if began is None or time.monotonic() - began < args.timeout / 2:
                raise BurstError(f"starting the machines took most of the {args.timeout}s this run may take, "
                                 "so the tests never had their time; every machine was deleted") from None
            return f"[burst] stopped after {args.timeout}s (the hang guard); every machine was deleted\n", 124


def main(argv: Sequence[str]) -> int:
    plain_output()
    ap = argparse.ArgumentParser(description="Run one pytest command across cloud machines.")
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--out")
    ap.add_argument("--exit-file")
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--state", help="the folder that keeps this machine's test times (.burst-times.json)")
    ap.add_argument("--settings", default=str(SETTINGS))
    ap.add_argument("--adapter", default="", help="the text of the adapter's own run_tests (burst-adapter.sh passes it)")
    ap.add_argument("--why", action="store_true")
    ap.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = ap.parse_args(argv)
    rest = args.pytest_args[1:] if args.pytest_args[:1] == ["--"] else args.pytest_args
    if not args.why and not (args.out and args.exit_file):
        ap.error("--out and --exit-file are needed")
    try:
        s = load_settings(Path(args.settings))
        require_yes(s)
        why = stays_local(rest, s, Path(args.cwd).resolve(), os.environ, args.adapter)
        if args.why:
            print(f"this machine: {why}" if why else "the cloud")
            return LOCAL if why else DONE
        if why:
            say(f"STAYS HERE: {why}")
            return LOCAL
        text, code = asyncio.run(guarded(args, s, rest))
    except BurstError as e:
        say(f"NO ANSWER: {e}")
        return CLOUD_FAILED
    except Exception as e:                              # noqa: BLE001  a bug here must never cost a test run
        say(f"NO ANSWER: {type(e).__name__}: {e}")
        return CLOUD_FAILED
    Path(args.out).write_bytes(text.encode("utf-8", "replace"))
    Path(args.exit_file).write_text(f"{code}\n", encoding="utf-8")
    return DONE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
