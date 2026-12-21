"""Burst: set it up, look at what it would send, and keep its snapshot current. /f-setup runs these.

    python burst_snapshot.py init [--python 3.12]     write burst.json from what the repo holds (never over an existing one)
    python burst_snapshot.py files [--all]            what would be uploaded and what stays here. Offline, sends nothing
    python burst_snapshot.py yes "<owner's words>"    record the owner's yes, with today's date. Nothing is sent without it
    python burst_snapshot.py build [--replace]        upload the repo, install its dependencies, check it. Uses machine time
    python burst_snapshot.py check                    the key, the snapshot, and any machine still running
    python burst_snapshot.py machines [--delete]      this project's machines on the account, and delete them
    python burst_snapshot.py remove                   delete the snapshot, and with it the uploaded code

Run from the repo (or pass --repo). Exit 0 done, 1 a check failed, 2 can't start.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shlex
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burst_cloud import (MAX_UPLOAD, META_DIR, WORK, Fleet, active_snapshot, client, env_prefix, is_missing, load_api_key, package_check,  # noqa: E402
                         save_meta, snapshot_meta, write_whole)
from burst_files import (PYTEST_SPLIT, SETTINGS, BurstError, Settings, collect, digests, find_root, key_shaped, load_settings, pack,  # noqa: E402
                         require_yes, settings_from, snapshot_keys)
from burst_files import plain_output, read_text as _read, section as _section  # noqa: E402
from burst_pytest import adapter_flags  # noqa: E402

TOOLS = (f"python -m pip install --no-cache-dir {PYTEST_SPLIT} && (python -c 'import xdist' 2>/dev/null || "
         "python -m pip install --no-cache-dir pytest-xdist)")


# ---- init: a first guess, for a person to check ---------------------------------------------------------------------

def adapter_run_tests(root: Path) -> list:
    """The pytest flags the repo adapter's own run_tests adds, as words: the cloud runs need them too."""
    text = _read(root / "foreman" / "test-adapter.sh")
    m = re.search(r"^[ \t]*(?:function[ \t]+)?run_tests[ \t]*\([ \t]*\)(.*?)(?=^[ \t]*(?:function[ \t]+)?\w+[ \t]*\([ \t]*\)|\Z)", text, re.M | re.S)
    return [w for _, _, words in adapter_flags(m.group(1) if m else "") for w in words]


def guess(root: Path, python: str = "") -> tuple:
    """(settings as a dict, the things a person must check)."""
    check, py = [], _read(root / "pyproject.toml")
    ini = "\n".join([_section(py, "tool.pytest.ini_options"), _section(_read(root / "pytest.ini"), "pytest"),
                     _section(_read(root / "setup.cfg"), "tool:pytest"), _section(_read(root / "tox.ini"), "pytest")])
    version = python or (re.findall(r"^\s*(3\.\d+)", _read(root / ".python-version")) or [""])[0]
    if not version:
        version = f"3.{sys.version_info[1]}"
        check.append(f"image: Python {version} is this machine's; use the version CI uses")
    reqs = sorted(p.name for p in root.glob("requirements*.txt") if "burst" not in p.name)
    files, install = list(reqs), []
    if reqs:
        install.append("python -m pip install --no-cache-dir " + " ".join(f"-r {r}" for r in reqs))
        check.append(f"install: it installs every {', '.join(reqs)}; leave out one the tests don't need")
    elif "[project]" in py:
        extras = [e for e in re.findall(r"^\s*([A-Za-z0-9_-]+)\s*=\s*\[", _section(py, "project.optional-dependencies"), re.M) if re.fullmatch(r"dev|tests?|testing", e)]
        files.append("pyproject.toml")
        install.append(f"python -m pip install --no-cache-dir -e '.{'[' + ','.join(extras) + ']' if extras else ''}'")
        check.append("install: a guess from pyproject.toml; use the command CI uses")
    else:
        check.append("install: nothing found; write the commands CI uses to install the project")
    for lock in ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock"):
        if (root / lock).is_file():
            files.append(lock)
            check.append(f"install: the repo has {lock}; install from it into the system Python, as CI does")
    paths = re.findall(r"[\w./-]+", (re.findall(r"^\s*pythonpath\s*=\s*(.+)$", ini, re.M) or [""])[0])
    if not paths and (root / "src").is_dir():
        paths = ["src"]
    packages = sorted({p.parent.name for base in (paths or ["."]) for p in (root / base).glob("*/__init__.py")
                       if not re.fullmatch(r"tests?|docs?|examples?|scripts?|benchmarks?", p.parent.name)})
    check.append(f"packages: {', '.join(packages)}; each must load from the code that is sent" if packages
                 else 'packages: none found; name what the code imports as, or ["-"] when there is nothing to import')
    markers = [m for m in re.findall(r"^\s*[\"']?([A-Za-z_]\w*)\s*[:(\"']", ini, re.M)
               if re.search(r"postgres|mysql|mongo|redis|docker|database|^db$|integration|elastic|kafka|rabbit", m, re.I)]
    if markers:
        check.append(f"keep_local_markers: {', '.join(markers)} look like they need a service on this machine. Keep one only if its tests "
                     "fail without the service: a run that can select them always stays here. Tests that skip without it need only "
                     "their variable in keep_local_env")
    check.append("keep_local_env: add the variable that points the tests at a database or service, if there is one")
    try:
        m = collect(root, settings_from({"project": "x"}))
        heavy: dict = {}
        for f in m.files:
            if "/" in f and not f.startswith(("tests/", "test/", "src/")):
                top = f.split("/", 1)[0] + "/"
                heavy[top] = heavy.get(top, 0) + (root / f).stat().st_size
        big = [f"{t} ({b / 1048576:.0f} MB)" for t, b in sorted(heavy.items(), key=lambda x: -x[1]) if b > 20 * 1048576]
        if big:
            check.append(f"skip: {', '.join(big)} would be uploaded; add each the tests don't read to skip")
        data_files = sorted(f for f, why in m.left_out.items() if why == "local data" and f in m.tracked and re.search(r"(^|/)tests?/", f))
        if data_files:
            check.append(f"allow_data: {', '.join(data_files[:5])}{' ...' if len(data_files) > 5 else ''} stay here; add each one a test opens, "
                         "or the cloud run fails it")
    except BurstError:
        pass
    own = adapter_run_tests(root)
    if own:
        check.append(f"pytest_args: {shlex.join(own)} copied from the adapter's run_tests; a cloud run takes these instead of the adapter's own")
    name = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-")[:40] or "project"
    data = {"project": name, "owner_yes": "", "region": "eu", "image": f"python:{version}-slim", "apt": list(Settings.apt), "setup": [],
            "install_files": files, "install": install, "env": {}, "pythonpath": paths, "packages": packages or ["-"],
            "pytest_args": (["--no-cov"] if "--cov" in ini else []) + own, "test_files": list(Settings.test_files), "never_upload": [],
            "skip": list(Settings.skip), "allow_data": [], "keep_local_markers": markers, "keep_local_env": [], "slow_paths": [], "strip_env": [],
            "machines": Settings.machines, "workers": Settings.workers, "cpu": Settings.cpu, "memory": Settings.memory, "disk": Settings.disk}
    return data, check


def init(root: Path, path: Path, python: str) -> int:
    if path.exists():
        print(f"{path} is already there: edit it by hand")
        return 2
    data, check = guess(root, python)
    settings_from(data)
    write_whole(path, json.dumps(data, indent=2) + "\n")
    print(f"wrote {path}. Check each of these before anything is sent:")
    for line in check:
        print(f"  - {line}")
    return 0


# ---- files: what the owner is asked to agree to ---------------------------------------------------------------------

def show_files(root: Path, s: Settings, everything: bool) -> int:
    m = collect(root, s)
    sizes = {f: (m.root / f).stat().st_size for f in m.files}
    print(f"would be uploaded: {len(m.files)} files, {sum(sizes.values()) / 1048576:.1f} MB"
          + (f" (big: Burst refuses more than {MAX_UPLOAD // 1048576} MB packed; add the folders the tests don't read to skip)" if sum(sizes.values()) > MAX_UPLOAD else ""))
    tops: dict = {}
    for f in m.files:
        top = f.split("/", 1)[0] + ("/" if "/" in f else "")
        n, b = tops.get(top, (0, 0))
        tops[top] = (n + 1, b + sizes[f])
    for top, (n, b) in sorted(tops.items(), key=lambda x: -x[1][1])[: None if everything else 15]:
        print(f"  {n:6d} files {b / 1048576:7.1f} MB  {top}")
    if everything:
        for f in sorted(m.files):
            print(f"  + {f}")
    untracked = sorted(set(m.files) - m.tracked)
    if untracked:
        print(f"of these, {len(untracked)} aren't in git yet: " + ", ".join(untracked[:10]) + (" ..." if len(untracked) > 10 else ""))
    if m.named:
        print(f"of these, {len(m.named)} are in a skipped folder and go because a test names them: " + ", ".join(sorted(m.named)[:10]) + (" ..." if len(m.named) > 10 else ""))
    print("stays on this machine: everything git ignores, and:")
    why: dict = {}
    for f, reason in m.left_out.items():
        why.setdefault(reason, []).append(f)
    for reason, names in sorted(why.items()):
        shown = names if everything else names[:5]
        print(f"  {len(names):6d}  {reason}: " + ", ".join(shown) + (" ..." if len(names) > len(shown) else ""))
    keys = key_shaped(m)
    if keys:
        print(f"look at these before the yes: {len(keys)} file(s) to be uploaded hold text shaped like a key (names only): " + ", ".join(keys))
    return 0


# ---- build ----------------------------------------------------------------------------------------------------------

def image_for(s: Settings, bundle: str) -> Any:
    """The snapshot's recipe: the base image, the system packages, the code in /work, then the project's own install."""
    from daytona.v0 import Image

    system = []
    if s.apt:
        system.append(f"apt-get update && apt-get install -y --no-install-recommends {' '.join(s.apt)} && rm -rf /var/lib/apt/lists/*")
    return (Image.base(s.image)
            .env({**s.env, "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "PIP_ROOT_USER_ACTION": "ignore"})
            .run_commands(*system, *s.setup)
            .add_local_file(bundle, "/tmp/burst-seed.tar.gz")
            .run_commands(f"mkdir -p {WORK} && tar -xzf /tmp/burst-seed.tar.gz -C {WORK} && rm -f /tmp/burst-seed.tar.gz")
            .workdir(WORK)
            .run_commands(*s.install, TOOLS))


def seed(root: Path, s: Settings) -> tuple:
    """(the upload, what it holds). The second part goes along too, so another machine can read it back."""
    m = collect(root, s)
    if not m.is_git:
        raise BurstError(f"{root} isn't a git repo")
    meta = {"keys": snapshot_keys(m.root, s), "seed": digests(m)}
    return pack(m, m.files, s, {"snapshot.json": json.dumps(meta, sort_keys=True).encode("utf-8")}), meta


async def build(root: Path, s: Settings, replace: bool) -> int:
    from daytona.v0 import CreateSnapshotParams, Resources

    data, meta = seed(root, s)
    print(f"uploading {len(meta['seed'])} files ({len(data) / 1048576:.1f} MB packed) to Daytona, region {s.region}", flush=True)
    async with client() as daytona:
        v0 = daytona.v0
        try:
            old = await v0.snapshot.get(s.snapshot)
        except Exception as e:                          # noqa: BLE001
            if not is_missing(e):
                raise BurstError(f"Daytona didn't answer: {type(e).__name__}: {e}") from None
            old = None
        if old is not None and not replace:
            print(f"snapshot {s.snapshot} is already there: add --replace to build it again")
            return 1
        if old is not None:
            await v0.snapshot.delete(old.id)
            for _ in range(60):
                try:
                    await v0.snapshot.get(s.snapshot)
                except Exception as e:                  # noqa: BLE001
                    if is_missing(e):
                        break
                await asyncio.sleep(1)
        started, here = time.monotonic(), os.getcwd()
        with tempfile.TemporaryDirectory(prefix="burst-") as tmp:
            (Path(tmp) / "seed.tar.gz").write_bytes(data)
            os.chdir(tmp)                               # the recipe names the bundle by a relative path
            try:
                snap = await v0.snapshot.create(
                    CreateSnapshotParams(name=s.snapshot, image=image_for(s, "seed.tar.gz"), region_id=s.region,
                                         resources=Resources(cpu=s.cpu, memory=s.memory, disk=s.disk)),
                    on_logs=lambda line: print(f"  {line}", flush=True), timeout=1800)
            finally:
                os.chdir(here)
        save_meta(snap.id, meta)
        print(f"built {snap.name} in {time.monotonic() - started:.0f}s", flush=True)
        fleet = Fleet(v0, s, f"verify-{int(time.time())}", 600)
        try:
            box = await fleet.open("verify")
            res = await box.process.exec(
                env_prefix(s, WORK) + f"cd {WORK} && {package_check(s, WORK)} && python -c 'import pytest_split, xdist' && "
                f"python --version && python -m pytest --version && test -f {META_DIR}/snapshot.json && echo SNAPSHOT-OK", timeout=180)
        finally:
            await fleet.close_all()
        print((res.result or "").strip())
        if res.exit_code != 0 or "SNAPSHOT-OK" not in (res.result or ""):
            print("the snapshot was built, but a machine made from it isn't right: fix burst.json, then build --replace")
            return 1
    print("READY: now prove it (prove-burst.sh) before this machine's switch goes on")
    return 0


# ---- the account ----------------------------------------------------------------------------------------------------

async def list_machines(v0: Any, s: Settings) -> list:
    from daytona.v0 import ListSandboxesQuery

    return [b async for b in v0.list(ListSandboxesQuery(labels={"burst": s.project}))]


async def machines(s: Settings, delete: bool) -> int:
    async with client() as daytona:
        found = await list_machines(daytona.v0, s)
        for b in found:
            print(f"  {b.id}  {b.state}" + ("  deleting" if delete else ""))
            if delete:
                await daytona.v0.delete(b)
        print(f"{len(found)} machine(s) of project {s.project} on the account")
    return 0


async def check(root: Path, s: Settings) -> int:
    ok = True
    async with client() as daytona:
        snap = await active_snapshot(daytona.v0, s)
        fleet = Fleet(daytona.v0, s, f"check-{int(time.time())}", 300)
        try:
            meta = await snapshot_meta(fleet, snap)
        finally:
            await fleet.close_all()
        now = snapshot_keys(find_root(root)[0], s)
        print(f"snapshot {snap.name}: {snap.state}")
        if meta["keys"].get("image") != now["image"]:
            ok = False
            print("  STALE: image, apt, setup or env changed: runs stay on this machine until build --replace")
        elif meta["keys"].get("deps") != now["deps"]:
            print("  dependencies changed: every machine reinstalls them on each run; build --replace saves that time")
        left = await list_machines(daytona.v0, s)
        print(f"machines still on the account: {len(left)}")
    return 0 if ok else 1


async def remove(s: Settings) -> int:
    async with client() as daytona:
        try:
            snap = await daytona.v0.snapshot.get(s.snapshot)
        except Exception as e:                          # noqa: BLE001
            if is_missing(e):
                print(f"no snapshot {s.snapshot} on the account")
                return 0
            raise
        await daytona.v0.snapshot.delete(snap.id)
        print(f"deleted snapshot {s.snapshot} and the code in it")
    return 0


def record_yes(path: Path, words: str) -> int:
    words = " ".join(words.split())
    if not words:
        print("give the owner's own words")
        return 2
    data = json.loads(path.read_text(encoding="utf-8"))
    data["owner_yes"] = f'{date.today().isoformat()}: "{words}"'
    settings_from(data)
    write_whole(path, json.dumps(data, indent=2) + "\n")
    print(f"recorded: {data['owner_yes']}")
    return 0


def main(argv: Sequence[str]) -> int:
    plain_output()
    ap = argparse.ArgumentParser(description="Set up Burst and keep its snapshot current.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--settings", default=str(SETTINGS))
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("init").add_argument("--python", default="")
    sub.add_parser("files").add_argument("--all", action="store_true")
    sub.add_parser("yes").add_argument("words")
    sub.add_parser("build").add_argument("--replace", action="store_true")
    sub.add_parser("check")
    sub.add_parser("machines").add_argument("--delete", action="store_true")
    sub.add_parser("remove")
    args = ap.parse_args(argv)
    path, root = Path(args.settings), find_root(Path(args.repo))[0]
    try:
        if args.do == "init":
            return init(root, path, args.python)
        s = load_settings(path)
        if args.do == "yes":
            return record_yes(path, args.words)
        if args.do == "files":
            return show_files(root, s, args.all)
        load_api_key()
        if args.do in ("machines", "remove"):           # turning it off never needs the yes
            return asyncio.run(machines(s, args.delete) if args.do == "machines" else remove(s))
        require_yes(s)
        return asyncio.run(build(root, s, args.replace) if args.do == "build" else check(root, s))
    except BurstError as e:
        print(f"can't: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
