"""How much time did a job spend running tests? For the dev report's "Test time" line.

Usage:
    python run_times.py <folder> [<folder> ...]
    python run_times.py <folder> [...] --suggest [--service <capture name> ...] [--profile <repo profile>]
    python run_times.py <folder> [...] --slow-local [--service <capture name> ...] [--limit <seconds>]

Reads every .txt file under the folders (the day folder, or a job's capture and work-order folders), takes each
run's closing summary line (pytest: "== 12 passed, 1 failed in 34.56s ==", unittest: "Ran 12 tests in 3.4s"),
skips identical copies (a saved base copied into a base-vs-head folder is one run, not two), and prints:

    runs <n>, <h:mm> in all
    whole-suite runs <n>, <h:mm>   (a run with at least 90% of the largest test count seen)
    other runs <n>, <h:mm>
    in Burst <n> of these, <h:mm>, machine time <h:mm>   (only when the Burst add-on ran some)
    local runs over 60 s <n>, <h:mm>   (only when there are some: runs on this machine, not in Burst)
    slowest tests (from --durations): <seconds> <test id>   (the five slowest, if any output has them)

--suggest prints one line, or nothing: what would make a slow pytest suite faster (/f-setup and /f-signoff ask for it,
never a job in the middle of its work). Under 5 minutes: nothing. In one process: this machine's own workers first, they
are free. Already on workers: the Burst add-on. Mostly tests that need a service here (the captures named with --service,
such as a database gate): that Burst won't help. With --profile, a "no" in the repo profile's Burst row keeps it quiet
until the suite takes twice as long as it did then.

--slow-local lists every run on this machine (not in Burst) that took over --limit seconds (60 by default), slowest
first, leaving out the captures named with --service, or prints nothing. The foreman reads it over a work order's
folder in its review, and marks a builder's TRY runs: a check while it iterates stays under about 30 s (WORK-ORDER.txt,
"While you iterate"), so a TRY run on the list is a loop to fix.

Stdlib only. A file with no summary line is not a run and is left out.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import NamedTuple

PYTEST = re.compile(r"=+ (?P<body>[^=\n]*?) in (?P<secs>[0-9.]+)s(?: \([0-9:]+\))? =+\s*$", re.M)
UNITTEST = re.compile(r"^Ran (?P<n>\d+) tests? in (?P<secs>[0-9.]+)s\s*$", re.M)
COUNT = re.compile(r"(\d+) (passed|failed|error|errors|skipped|xfailed|xpassed)")
BURST = re.compile(r"^===== BURST SUMMARY: (?P<machines>\d+) machines?, (?P<secs>[0-9.]+)s of machine time =====\s*$", re.M)
BURST_FIRST = re.compile(r"^shards=\d+ exit_code=-?\d+ total_wall_s=(?P<wall>[0-9.]+)\s*$", re.M)   # the form before the add-on: no total line
SHARD = re.compile(r"^===== SHARD \d+/\d+ \(exit=-?\d+, boot=([0-9.]+)s, up=([0-9.]+)s, unpack=([0-9.]+)s, pytest=([0-9.]+)s\)", re.M)  # that form's machine time
WORKERS = re.compile(r"^(?:created: \d+/(?P<a>\d+) workers?|(?P<b>\d+) workers? \[)", re.M)
LONG = 300          # seconds: a whole suite under this is fast enough to leave alone
SLOW_LOCAL = 60     # seconds: a run on this machine past this is worth a look when it repeats while a builder iterates
DURATION = re.compile(r"^(?P<secs>[0-9.]+)s (?:call|setup|teardown)\s+(?P<id>\S+)\s*$", re.M)


class Run(NamedTuple):
    tests: int
    secs: float
    kind: str = ""            # pytest, unittest or burst
    workers: int = 1
    machine_secs: float = 0.0
    name: str = ""            # the capture's name, such as g1_tests
    path: str = ""            # where its output is, from the folder given


def counted(body: str) -> int:
    return sum(int(c.group(1)) for c in COUNT.finditer(body) if c.group(2) != "skipped")


def run_of(text: str):
    """(tests, seconds) of the run's last summary line, or None when the file holds no run."""
    m = list(PYTEST.finditer(text))
    if m:
        first = BURST_FIRST.search(text)
        if first:                                       # each machine's own line counts only its part
            return sum(counted(x.group("body")) for x in m), float(first.group("wall"))
        return counted(m[-1].group("body")), float(m[-1].group("secs"))
    m = list(UNITTEST.finditer(text))
    if m:
        return int(m[-1].group("n")), float(m[-1].group("secs"))
    return None


def details(text: str, name: str = ""):
    r = run_of(text)
    if r is None:
        return None
    burst = BURST.search(text)
    if burst or BURST_FIRST.search(text):
        machine = float(burst.group("secs")) if burst else sum(float(x) for m in SHARD.findall(text) for x in m)
        return Run(*r, "burst", 1, machine, name)
    if not PYTEST.search(text):
        return Run(*r, "unittest", 1, 0.0, name)
    w = WORKERS.search(text)
    return Run(*r, "pytest", int(w.group("a") or w.group("b")) if w else 1, 0.0, name)


def hm(secs: float) -> str:
    m = int(round(secs / 60))
    return f"{m // 60}:{m % 60:02d}"


def read(folders: list[Path]) -> tuple:
    """(every run, the slowest time of every test that an output lists)"""
    seen, runs, slow = set(), [], {}
    for folder in folders:
        for f in sorted(folder.rglob("*.txt")):
            text = f.read_text(encoding="utf-8", errors="replace")
            digest = hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()
            if digest in seen or text.startswith("GATE CAPTURE"):    # run-gates.sh's summary repeats the end of every output
                continue
            r = details(text, f.stem)
            if r is None:
                continue
            r = r._replace(path=f"{folder.name}/{f.relative_to(folder).as_posix()}")
            seen.add(digest)
            runs.append(r)
            for d in DURATION.finditer(text):
                slow[d.group("id")] = max(slow.get(d.group("id"), 0.0), float(d.group("secs")))
    return runs, slow


def report(folders: list[Path]) -> str:
    runs, slow = read(folders)
    if not runs:
        return "runs 0"
    top = max(r.tests for r in runs)
    whole = [r.secs for r in runs if r.tests >= 0.9 * top]
    other = [r.secs for r in runs if r.tests < 0.9 * top]
    burst = [r for r in runs if r.kind == "burst"]
    lines = [f"runs {len(runs)}, {hm(sum(r.secs for r in runs))} in all",
             f"whole-suite runs {len(whole)}, {hm(sum(whole))}   (at least 90% of {top} tests)",
             f"other runs {len(other)}, {hm(sum(other))}"]
    if burst:
        lines.append(f"in Burst {len(burst)} of these, {hm(sum(r.secs for r in burst))}, machine time {hm(sum(r.machine_secs for r in burst))}")
    local = [r.secs for r in runs if r.kind != "burst" and r.secs > SLOW_LOCAL]
    if local:
        lines.append(f"local runs over {SLOW_LOCAL} s {len(local)}, {hm(sum(local))}   (not in Burst; --slow-local lists them)")
    if slow:
        lines.append("slowest tests (from --durations):")
        lines += [f"  {s:8.2f}s {i}" for i, s in sorted(slow.items(), key=lambda x: -x[1])[:5]]
    return "\n".join(lines)


def slow_local(folders: list[Path], service: list[str], limit: float = SLOW_LOCAL) -> str:
    """Every run on this machine past the limit, slowest first, or an empty string."""
    runs, _ = read(folders)
    local = sorted((r for r in runs if r.kind != "burst" and r.secs > limit and r.name not in service), key=lambda r: -r.secs)
    if not local:
        return ""
    tried = sum(1 for r in local if r.name.startswith("try-"))
    lines = [f"LOCAL RUNS OVER {limit:g} s: {len(local)}, {hm(sum(r.secs for r in local))} in all, not in Burst"
             + (f", leaving out {', '.join(service)}" if service else "") + f"; {tried} of them TRY runs while iterating"]
    lines += [f"  {r.secs:8.1f}s {r.tests:6d} tests  {r.path}" + ("  TRY" if r.name.startswith("try-") else "") for r in local]
    lines.append("A check while the builder iterates stays under about 30 s. A wider one runs 4 test files or more, or the files "
                 "burst.json's slow_paths names, so Burst takes it where it is on (WORK-ORDER.txt, \"While you iterate\"). "
                 "The TRY runs are the loop to fix; NEW, BEFORE and AFFECTED run once each are expected.")
    return "\n".join(lines)


def burst_row(profile) -> str:
    """The repo profile's Burst row, or nothing."""
    if not profile or not Path(profile).is_file():
        return ""
    for line in Path(profile).read_text(encoding="utf-8", errors="replace").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 2 and cells[1].lower().startswith("burst"):
            return cells[2].lstrip("`* ")
    return ""


def suggest(folders: list[Path], service: list[str], profile=None) -> str:
    """One line for the owner, or an empty string."""
    runs, _ = read(folders)
    row = burst_row(profile)
    if any(r.kind == "burst" for r in runs) or re.match(r"on\b", row, re.I):
        return ""                                       # it is already in use
    py = [r for r in runs if r.kind == "pytest"]
    quickest = lambda rs: min(rs, key=lambda r: r.secs)  # noqa: E731  one run on a busy machine must not decide it
    top = max((r.tests for r in py if r.name not in service), default=0)
    suite = quickest([r for r in py if r.name not in service and r.tests >= 0.9 * top]) if top else Run(0, 0.0)
    gates = [[r for r in py if r.name == s] for s in service]
    held = sum(quickest([r for r in g if r.tests >= 0.9 * max(x.tests for x in g)]).secs for g in gates if g)
    if suite.secs + held < LONG:
        return ""
    said_no = re.match(r"no\b.*?(\d+(?:\.\d+)?) ?min", row, re.I)
    if said_no and suite.secs + held < 2 * 60 * float(said_no.group(1)):
        return ""
    clock = lambda s: f"{int(s) // 60} min {int(s) % 60:02d} s"  # noqa: E731
    if held > suite.secs:
        return (f"TEST TIME: {clock(held)} of {clock(suite.secs + held)} is tests that need a service on this machine. Burst won't help with those; "
                "a faster throwaway database will (TEST-ADAPTERS.md, \"A throwaway database is often the slow part\").")
    if suite.secs < LONG:
        return ""
    if suite.workers < 2:
        return (f"TEST TIME: {suite.tests} tests took {clock(suite.secs)} in one process. Try this machine's own workers first, they are free: "
                "snippets/parallel_proof.sh (TEST-ADAPTERS.md, \"Speed\").")
    return (f"TEST TIME: {suite.tests} tests took {clock(suite.secs)} with {suite.workers} workers. The Burst add-on could cut that by running them on rented "
            "machines. It is opt-in: the code is uploaded to Daytona, and it needs an account and a key. Ask the owner (/f-setup, Step 1d).")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip().splitlines()[2])
        return 2
    ap = argparse.ArgumentParser(description="How much time did a job spend running tests?")
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--suggest", action="store_true")
    ap.add_argument("--service", action="append", default=[], help="a capture whose tests need a service on this machine, such as g2_integration")
    ap.add_argument("--slow-local", action="store_true", help="list the runs on this machine past --limit seconds")
    ap.add_argument("--limit", type=float, default=SLOW_LOCAL, help="seconds, for --slow-local (default 60)")
    ap.add_argument("--profile", help="the repo profile, for the owner's earlier answer")
    args = ap.parse_args(argv)
    folders = [Path(a) for a in args.folders]
    missing = [str(f) for f in folders if not f.is_dir()]
    if missing:
        print("not a folder: " + ", ".join(missing))
        return 2
    if args.slow_local:
        line = slow_local(folders, args.service, args.limit)
    else:
        line = suggest(folders, args.service, args.profile) if args.suggest else report(folders)
    if line:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
