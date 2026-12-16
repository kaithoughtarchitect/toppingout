"""Burst: the cloud side. Opens and closes Daytona machines, and works out what to send them.

The one promise here: no machine outlives its run. Each is deleted when its part is done, on an error, on a timeout
and on Ctrl-C; a delete that fails is tried again; and if this computer dies mid-run, Daytona deletes the machine itself
at the end of the lifetime it was created with. The daytona package is imported only where it is used.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shlex
import signal
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burst_files import META_DIR, BurstError, Manifest, Settings, collect, digests, pack, snapshot_keys  # noqa: E402

WORK = "/work"                          # the snapshot's copy of the repo
RUN = "/tmp/work_run"                   # a fresh, empty folder: a fixture, or a change too big to lay over /work
UPLOAD = "/tmp/burst.tar.gz"
MAX_CHANGED, MAX_CHANGED_BYTES = 250, 8 * 1024 * 1024
MAX_UPLOAD = 200 * 1024 * 1024
KEYS = ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "LANGSMITH_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY",
        "OPENROUTER_API_KEY", "DAYTONA_API_KEY", "DAYTONA_JWT_TOKEN", "DAYTONA_ORGANIZATION_ID")
PLUGIN = Path(__file__).resolve().parent / "burst_plugin.py"


def say(text: str) -> None:
    print(f"[burst] {text}", file=sys.stderr, flush=True)


def load_api_key() -> str:
    """The Daytona key, from the environment or ~/.daytona_api_key. Never printed, never sent to a machine."""
    key = os.environ.get("DAYTONA_API_KEY", "").strip()
    path = Path.home() / ".daytona_api_key"
    if not key and path.is_file():
        key = path.read_text(encoding="utf-8").strip()
    if not key:
        raise BurstError(f"no Daytona key: put it in {path} (or DAYTONA_API_KEY)")
    return key


def client() -> Any:
    try:
        from daytona import AsyncDaytona, DaytonaConfig
    except ImportError:
        raise BurstError("the daytona package isn't installed here (.venv-burst, requirements-burst.txt)") from None
    return AsyncDaytona(DaytonaConfig(api_key=load_api_key()))


# ---- machines -------------------------------------------------------------------------------------------------------

class Fleet:
    """Every machine one run opens, so every one is deleted whatever happens."""

    def __init__(self, v0: Any, s: Settings, run_id: str, lifetime_s: float) -> None:
        self.v0, self.s, self.run_id = v0, s, run_id
        self.minutes = max(5, int(lifetime_s // 60) + 5)
        self.live: dict = {}
        self.opening: set = set()
        self.closed: set = set()
        self.unsure = False                             # a start failed or was cut off: it may still have made a machine
        self.seconds = 0.0
        self._born: dict = {}

    async def open(self, part: str) -> Any:
        from daytona.v0 import CreateSandboxFromSnapshotParams

        # auto_stop_interval: Daytona stops a quiet machine after 15 minutes by default, and an ephemeral one is
        # deleted when it stops, so a long part needs the run's whole lifetime. ttl_minutes: the backstop.
        params = CreateSandboxFromSnapshotParams(
            snapshot=self.s.snapshot, target=self.s.region, ephemeral=True, auto_stop_interval=self.minutes,
            ttl_minutes=self.minutes, labels={"burst": self.s.project, "burst_run": self.run_id, "burst_part": part[:40]})
        # shielded: if the run is cancelled while the machine is being made, close_all() still learns its id
        task = asyncio.ensure_future(self.v0.create(params, timeout=120))
        self.opening.add(task)
        try:
            box = await asyncio.shield(task)
        except asyncio.CancelledError:
            raise                                       # the task is still in opening, for close_all()
        except Exception:
            # a start that timed out has often made its machine already (the client names it on the error): the run's
            # label finds it in close_all()
            self.opening.discard(task)
            self.unsure = True
            raise
        self.opening.discard(task)
        self._adopt(box)
        return box

    def _adopt(self, box: Any) -> None:
        self.live[box.id] = box
        self._born[box.id] = time.monotonic()

    async def close(self, box: Any) -> None:
        for wait in (0, 1, 3):
            await asyncio.sleep(wait)
            try:
                await self.v0.delete(box)
            except Exception as e:                      # noqa: BLE001  any failure: try again, then say so
                why = e
                continue
            self.live.pop(box.id, None)
            self.closed.add(box.id)
            self.seconds += time.monotonic() - self._born.pop(box.id, time.monotonic())
            return
        say(f"WARNING: couldn't delete machine {box.id} ({why}). Daytona deletes it within {self.minutes} minutes; "
            "or run burst_snapshot.py machines --delete")

    async def close_all(self) -> None:
        for task in list(self.opening):
            try:
                self._adopt(await asyncio.wait_for(task, 60))
            except (Exception, asyncio.CancelledError):  # noqa: BLE001  failed or cut off: the machine may exist anyway
                self.unsure = True
            self.opening.discard(task)
        await asyncio.gather(*(self.close(b) for b in list(self.live.values())))
        if self.unsure:
            await self.sweep()

    async def sweep(self) -> None:
        """Delete every machine with this run's label that is still on the account."""
        try:
            from daytona.v0 import ListSandboxesQuery

            left = [b async for b in self.v0.list(ListSandboxesQuery(labels={"burst_run": self.run_id})) if b.id not in self.closed]
        except Exception as e:                          # noqa: BLE001
            say(f"WARNING: couldn't look for machines a failed start may have left ({e}). Daytona deletes them within "
                f"{self.minutes} minutes; or run burst_snapshot.py machines --delete")
            return
        await asyncio.gather(*(self.close(b) for b in left))


@contextmanager
def stop_on_signal():
    """Ctrl-C or a kill cancels the running task once, so its clean-up runs. Works on Windows too."""
    loop, owner, fired, installed = asyncio.get_running_loop(), asyncio.current_task(), [], []

    def stop() -> None:
        if not fired:
            fired.append(1)
            owner.cancel()

    for sig in (signal.SIGINT, signal.SIGTERM):
        prev = signal.getsignal(sig)
        try:
            loop.add_signal_handler(sig, stop)
            installed.append((sig, prev, True))
        except (NotImplementedError, RuntimeError, ValueError):
            try:
                signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop))
                installed.append((sig, prev, False))
            except ValueError:                           # not the main thread
                pass
    try:
        yield
    finally:
        for sig, prev, on_loop in installed:
            if on_loop:
                loop.remove_signal_handler(sig)
            signal.signal(sig, prev if prev is not None else signal.SIG_DFL)


# ---- the snapshot ---------------------------------------------------------------------------------------------------

def is_missing(e: BaseException) -> bool:
    return "NotFound" in type(e).__name__


async def active_snapshot(v0: Any, s: Settings) -> Any:
    """The project's snapshot, woken up if Daytona put it to sleep (it does after two weeks without use)."""
    try:
        snap = await v0.snapshot.get(s.snapshot)
    except Exception as e:                              # noqa: BLE001
        if is_missing(e):
            raise BurstError(f"no snapshot {s.snapshot} yet: run burst_snapshot.py build") from None
        raise BurstError(f"Daytona didn't answer: {type(e).__name__}: {e}") from None
    if str(snap.state).upper().endswith("INACTIVE"):
        say(f"waking up snapshot {s.snapshot}")
        await v0.snapshot.activate(snap.id)
        for _ in range(90):
            snap = await v0.snapshot.get(s.snapshot)
            if not str(snap.state).upper().endswith(("INACTIVE", "ACTIVATING", "PENDING", "PULLING")):
                break
            await asyncio.sleep(2)
    if str(snap.state).upper().rsplit(".", 1)[-1] != "ACTIVE":
        raise BurstError(f"snapshot {s.snapshot} is {snap.state}: run burst_snapshot.py build --replace")
    return snap


def cache_path(snapshot_id: str) -> Path:
    return Path.home() / ".cache" / "topping-out-burst" / (re.sub(r"[^A-Za-z0-9_.-]", "_", snapshot_id) + ".json")


def save_meta(snapshot_id: str, meta: dict) -> None:
    path = cache_path(snapshot_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, json.dumps(meta, sort_keys=True))


def write_whole(path: Path, text: str) -> None:
    """Write through a temporary file, so a reader never sees half of it."""
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


async def snapshot_meta(fleet: Fleet, snap: Any) -> dict:
    """{"keys": ..., "seed": {path: digest}}: what the snapshot holds. Read from it once, then kept on this machine."""
    try:
        meta = json.loads(cache_path(snap.id).read_text(encoding="utf-8"))
        if isinstance(meta.get("seed"), dict) and isinstance(meta.get("keys"), dict):
            return meta
    except (OSError, ValueError):
        pass
    box = await fleet.open("meta")
    try:
        raw = await box.fs.download_file(f"{WORK}/{META_DIR}/snapshot.json")
        meta = json.loads(raw.decode("utf-8"))
        meta["keys"], meta["seed"]                      # noqa: B018  both must be there
    except Exception as e:                              # noqa: BLE001  never cached: the next run asks again
        raise BurstError(f"can't read what snapshot {snap.name} holds ({type(e).__name__}); if this repeats, run burst_snapshot.py build --replace") from None
    finally:
        await fleet.close(box)
    save_meta(snap.id, meta)
    return meta


# ---- what a machine gets --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Payload:
    over: bool                          # True: only the changes, laid over the snapshot's copy; False: everything
    data: bytes
    sent: int
    deleted: int
    reinstall: bool
    sub: str                            # the folder the tests run from, inside the repo
    is_git: bool

    @property
    def workdir(self) -> str:
        return WORK if self.over else RUN


def payload_for(cwd: Path, s: Settings, meta: Mapping[str, Any], times: Optional[Mapping[str, float]] = None) -> Payload:
    """The smallest safe upload: the changes since the snapshot, or the whole folder when that isn't possible."""
    m: Manifest = collect(cwd, s)
    sub = cwd.resolve().relative_to(m.root).as_posix()
    extra = {"burst_plugin.py": PLUGIN.read_bytes()}
    if times:
        extra["times.json"] = json.dumps(dict(times)).encode("utf-8")
    reinstall, over, files, gone = False, False, list(m.files), []
    if m.is_git:
        keys = snapshot_keys(m.root, s)
        if meta["keys"].get("image") != keys["image"]:
            raise BurstError("burst.json's image, apt, setup or env changed since the snapshot was built: run burst_snapshot.py build --replace")
        reinstall = meta["keys"].get("deps") != keys["deps"]
        now, seed = digests(m), meta["seed"]
        changed = [f for f in m.files if seed.get(f) != now[f]]
        gone = [f for f in seed if f not in now]
        size = sum((m.root / f).stat().st_size for f in changed)
        if len(changed) <= MAX_CHANGED and size <= MAX_CHANGED_BYTES and len(gone) <= 4 * MAX_CHANGED:
            over, files = True, changed
            extra["deleted.json"] = json.dumps(gone).encode("utf-8")
    data = pack(m, files, s, extra)
    if len(data) > MAX_UPLOAD:
        raise BurstError(f"the upload is {len(data) // 1048576} MB: add the big folders to \"skip\" in burst.json")
    return Payload(over, data, len(files), len(gone) if over else 0, reinstall, "" if sub == "." else sub, m.is_git)


DELETE = ("import json, pathlib, sys; root = pathlib.Path(sys.argv[1]).resolve(); "
          "ps = [(root / f).resolve() for f in json.loads((root / sys.argv[2]).read_text())]; "
          "[p.unlink(missing_ok=True) for p in ps if root in p.parents]")


def unpack_command(p: Payload, dest: str = "") -> str:
    """Put the upload in place. dest: work on a copy there instead, and leave the snapshot's folder alone."""
    d = shlex.quote(dest or p.workdir)
    if not p.over:
        return f"rm -rf {d} && mkdir -p {d} && tar -xzf {UPLOAD} -C {d} && rm -f {UPLOAD}"
    copy = f"rm -rf {d} && cp -a {WORK} {d} && " if dest and dest != WORK else ""
    return f"{copy}tar -xzf {UPLOAD} -C {d} && rm -f {UPLOAD} && python -c {shlex.quote(DELETE)} {d} {META_DIR}/deleted.json"


def env_prefix(s: Settings, workdir: str) -> str:
    """No paid or cloud key exists on the machine, and the code comes from workdir, never from an installed copy."""
    paths = [f"{workdir}/{META_DIR}", *(workdir if p in (".", "") else f"{workdir}/{p.rstrip('/')}" for p in s.pythonpath)]
    plain = {**s.env, "PYTHONPATH": ":".join(paths), "CI": "true", "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONHASHSEED": "0"}                     # the same order of sets everywhere, or machines could split different lists
    sets = " ".join(f"{k}={shlex.quote(v)}" for k, v in sorted(plain.items()))
    return f"unset {' '.join(sorted({*KEYS, *s.strip_env}))} 2>/dev/null; export {sets}; "


CHECK = ("import importlib.util as u, os, sys\n"
         "root = os.path.realpath(sys.argv[1]) + os.sep\n"
         "for n in sys.argv[2:]:\n"
         "    s = u.find_spec(n)\n"
         "    at = (s.origin if s.origin and os.path.sep in s.origin else list(s.submodule_search_locations or [''])[0]) if s else ''\n"
         "    if not os.path.realpath(at).startswith(root):\n"
         "        sys.exit('package ' + n + (' loads from ' + at if at else ' is not found') + ', not from the code that was sent')\n")


def package_check(s: Settings, workdir: str) -> str:
    """A command that fails unless the repo's packages load from the code just sent (not from an installed copy)."""
    names = [p for p in s.packages if p != "-"]
    return f"python -c {shlex.quote(CHECK)} {shlex.quote(workdir)} {' '.join(map(shlex.quote, names))}" if names else "true"


def install_command(s: Settings, workdir: str) -> str:
    return env_prefix(s, workdir) + f"cd {shlex.quote(workdir)} && " + " && ".join(f"( {c} )" for c in s.install or ("true",))


async def prepare(box: Any, p: Payload, s: Settings, dest: str = "") -> None:
    """Send the code to one machine and install what changed. Raises BurstError when any step fails."""
    await box.fs.upload_file(p.data, UPLOAD, timeout=300)
    steps: Sequence[tuple[str, str, int]] = [("unpacking the code", unpack_command(p, dest), 180)]
    if p.reinstall:
        steps = [*steps, ("installing the changed dependencies", install_command(s, dest or p.workdir), 900)]
    for what, command, limit in steps:
        res = await box.process.exec(command, timeout=limit)
        if res.exit_code != 0:
            raise BurstError(f"{what} failed on a machine (exit {res.exit_code}): {(res.result or '').strip()[-400:]}")
