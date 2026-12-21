"""Burst: the settings, and which files may leave this machine. Stdlib only; nothing here uses the network.

Three rules decide every file, in this order:
  1. never, whatever the settings say: secrets, keys, sign-in files, caches, links that lead outside the repo
  2. never, unless "allow_data" names it: databases, dumps and media (local data more often than test data)
  3. the owner's two lists: "never_upload" (never), and "skip" (left out to keep the upload small: by default the
     records, foreman/, work-sessions/ and scratch/; except a text
     file that a page under docs/ links to, so a test that checks the docs' links still passes; and except a file
     that a test names, so a test that reads it finds it in the cloud too: see tests_name)
These rules go by name and place. None reads a file's text, so a key typed inside a code file would go along.
In a git repo only tracked files and untracked files git doesn't ignore are looked at, so an ignored file never goes.
"""
from __future__ import annotations

import ast
import bisect
import fnmatch
import hashlib
import io
import json
import os
import posixpath
import re
import stat
import subprocess
import sys
import tarfile
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Iterable, Mapping

SETTINGS = Path(__file__).resolve().parent / "burst.json"
META_DIR = ".burst"                     # Burst's own folder inside the cloud copy; a repo's own .burst/ is never sent
PYTEST_SPLIT = "pytest-split==0.11.0"
MTIME = 1577836800                      # 2020-01-01: one fixed time (0 would break tools that build zip files)
MAX_PLAIN_FILES, MAX_PLAIN_BYTES = 200, 5 * 1024 * 1024    # a folder outside git is a small fixture, never a home folder

ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template"}
SECRET_PARTS = {".git", ".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker"}
SECRET_NAMES = {
    ".daytona_api_key", ".git-credentials", ".htpasswd", ".netrc", "_netrc", ".npmrc", ".pgpass", ".pypirc",
    "auth.json", "credentials", "credentials.json", "id_dsa", "id_ecdsa", "id_ed25519", "id_rsa", "models-store.json",
    "secrets.json", "secrets.toml", "secrets.yaml", "secrets.yml", "settings.local.json", "token.json",
}
SECRET_EXTS = (".jks", ".kdbx", ".key", ".keystore", ".p12", ".pem", ".pfx", ".ppk", ".tfstate", ".tfvars")
CACHE_PARTS = {
    ".langgraph_api", ".mypy_cache", ".nox", ".pytest_cache", ".ruff_cache", ".tox", ".venv", ".venv-burst",
    "__pycache__", "node_modules", "venv",
}
DATA_EXTS = (
    ".avi", ".bak", ".db", ".dump", ".duckdb", ".mdb", ".mkv", ".mov", ".mp3", ".mp4", ".sqlite", ".sqlite-shm",
    ".sqlite-wal", ".sqlite3", ".wav", ".webm",
)
LINKED_EXTS = {".csv", ".json", ".md", ".mjs", ".py", ".sh", ".sql", ".toml", ".ts", ".txt", ".yaml", ".yml"}
LINK = re.compile(r"\]\(([^)\s]+)")
PATH_CALLS = {"Path", "PurePath", "PurePosixPath", "join", "joinpath"}     # calls that join their arguments into a path
MAX_NAMED = 300                         # a longer text in a test is prose, not a path
# text in the exact format of a real key, for the owner to look at before the yes (the rules above go by name, not
# text). Each pattern's group is the random part: a test's made-up key ("sk-CANARY-...") is neither long nor random enough.
KEY_SHAPES = tuple(re.compile(p) for p in (
    r"sk-or-v1-([0-9a-f]{64})", r"sk-ant-api\d\d-([A-Za-z0-9_-]{80,})", r"sk-proj-([A-Za-z0-9_-]{80,})",
    r"sk-([A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20})", r"AKIA([0-9A-Z]{16})", r"gh[pousr]_([A-Za-z0-9]{36})", r"AIza([0-9A-Za-z_-]{35})",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----\r?\n([A-Za-z0-9+/=]{40,})"))
PLACEHOLDER = re.compile(r"abcdef|012345|xxxxxx|your|example|dummy|fake|redacted", re.I)


def looks_random(body: str) -> bool:
    """A real key's random part uses much of its alphabet; a made-up one repeats a few words."""
    chars = set(body)
    alphabet = 16 if chars <= set("0123456789abcdefABCDEF") else 36 if chars <= set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ") else 64
    return len(chars) >= min(len(body) // 2, int(0.6 * alphabet)) and not PLACEHOLDER.search(body)
SECRET_WORD = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL", re.I)


class BurstError(Exception):
    """The cloud can't give an answer. The test adapter then runs the tests on this machine instead."""


# ---- settings -------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Settings:
    project: str = ""                                   # names the snapshot (burst-<project>) and labels every machine
    owner_yes: str = ""                                 # the date and the owner's words; empty = nothing is uploaded
    region: str = "eu"
    image: str = "python:3.12-slim"
    apt: tuple = ("ca-certificates", "curl", "git")
    setup: tuple = ()                                   # shell commands run once, before the project's own install
    install_files: tuple = ()                           # what decides the dependencies: a change reinstalls them
    install: tuple = ()                                 # how CI installs the project, run in the repo's root
    env: dict = field(default_factory=dict)             # plain values only: a name that looks like a secret is refused
    pythonpath: tuple = ()                              # folders that hold the code, as pytest sees them, e.g. "src"
    packages: tuple = ()                                # what this repo's code imports as; ["-"] when it has none
    pytest_args: tuple = ()                             # added to every cloud run, e.g. --no-cov
    test_files: tuple = ("test_*.py", "*_test.py")
    never_upload: tuple = ()
    skip: tuple = ("foreman/", "scratch/", "work-sessions/")   # the method's records: in one project, 914 MB of 980
    allow_data: tuple = ()
    keep_local_markers: tuple = ()                      # pytest markers whose tests need a service on this machine
    keep_local_env: tuple = ()                          # variables that, when set, point the tests at such a service
    slow_paths: tuple = ()                              # test files or folders slow enough to send even one, over every machine
    strip_env: tuple = ()                               # extra paid keys, from the repo profile
    machines: int = 5                                   # what a new account's first tier fits (10 cores at once);
    workers: int = 2                                    # the second tier fits 25 machines of 4 cores, 8 GB and 10 GB
    cpu: int = 2
    memory: int = 2
    disk: int = 4

    @property
    def snapshot(self) -> str:
        return f"burst-{self.project}"


def settings_from(data: object) -> Settings:
    """Settings from burst.json's contents. A wrong name or type is an error, never a silent default."""
    if not isinstance(data, dict):
        raise BurstError("burst.json is not a JSON object")
    known = {f.name: f for f in fields(Settings)}
    data = {k: v for k, v in data.items() if not k.startswith("//")}
    unknown = sorted(set(data) - set(known))
    if unknown:
        raise BurstError(f"burst.json has settings this version doesn't know: {', '.join(unknown)}")
    defaults, out = Settings(), {}
    for name, value in data.items():
        want = type(getattr(defaults, name))
        if want is tuple:
            if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
                raise BurstError(f"burst.json: {name} must be a list of texts")
            value = tuple(value)
        elif want is int:
            if type(value) is not int or value < 1:
                raise BurstError(f"burst.json: {name} must be a whole number of 1 or more")
        elif want is dict:
            if not isinstance(value, dict) or not all(isinstance(v, str) for v in value.values()):
                raise BurstError(f"burst.json: {name} must map names to texts")
        elif not isinstance(value, str):
            raise BurstError(f"burst.json: {name} must be a text")
        out[name] = value
    s = Settings(**out)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", s.project):
        raise BurstError("burst.json: project must be a short name in small letters, digits and dashes")
    secret = sorted(n for n in s.env if SECRET_WORD.search(n))
    if secret:
        raise BurstError(f"burst.json: env holds {', '.join(secret)}: no key or password ever goes to the cloud")
    odd = sorted(n for n in (*s.env, *s.strip_env, *s.keep_local_env) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", n))
    if odd:
        raise BurstError(f"burst.json: not a variable name: {', '.join(odd)}")
    far = sorted(p for p in s.slow_paths if p.startswith(("/", "\\")) or re.match(r"[A-Za-z]:", p) or ".." in re.split(r"[\\/]", p))
    if far:
        raise BurstError(f"burst.json: slow_paths must be paths inside the repo, such as tests/integration/: {', '.join(far)}")
    if any("\n" in c for c in (*s.setup, *s.install, *s.apt)):
        raise BurstError("burst.json: each command must be one line")
    return s


def load_settings(path: Path = SETTINGS) -> Settings:
    try:
        return settings_from(json.loads(path.read_text(encoding="utf-8")))
    except FileNotFoundError:
        raise BurstError(f"no settings yet ({path}): run burst_snapshot.py init") from None
    except (OSError, ValueError) as e:
        raise BurstError(f"can't read {path}: {e}") from None


def require_yes(s: Settings) -> None:
    if not s.owner_yes.strip():
        raise BurstError("the owner hasn't agreed to upload this repo's code (owner_yes is empty in burst.json)")


def plain_output() -> None:
    """Print as UTF-8, replacing what can't be written. On Windows, output sent to a file or a pipe (an agent's shell,
    the adapter's log) is cp1252 by default, and one character outside it (pip's progress bar in a build log, a test id)
    raised mid-run and stopped the snapshot build or the probe run."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):            # not a text stream that can change (a test's stand-in)
            pass


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def section(text: str, name: str) -> str:
    """The lines of one [section] of a toml or ini file. Enough here; tomllib would need Python 3.11."""
    m = re.search(rf"^\[{re.escape(name)}\]\s*$(.*?)(?=^\[|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


# ---- which files ----------------------------------------------------------------------------------------------------

def clean(rel: str) -> str:
    """A repo path with "/" separators and no leading "./". Never lstrip("./"): that turns ".env" into "env"."""
    rel = rel.replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    return rel


def listed(rel: str, patterns: Iterable[str]) -> bool:
    """True when a list names this path: "folder/" for everything in it, otherwise a path or a pattern."""
    low = clean(rel).lower()
    for p in patterns:
        p = clean(p).lower()
        if low.startswith(p) if p.endswith("/") else fnmatch.fnmatchcase(low, p):
            return True
    return False


def never(rel: str) -> str:
    """Why a path may not leave this machine whatever the settings say, or "" when none of these rules apply."""
    low = clean(rel).lower()
    parts = low.split("/")
    if not low or low.startswith("/") or ".." in parts or re.match(r"[a-z]:", low):
        return "outside the repo"
    if parts[0] == META_DIR:
        return "Burst's own folder"
    for part in parts:
        if part in SECRET_PARTS or part.startswith(".secrets") or (part.startswith(".env") and part not in ENV_EXAMPLES):
            return "secret"
        if part in CACHE_PARTS:
            return "cache"
    name = parts[-1]
    if name in SECRET_NAMES or name.endswith(SECRET_EXTS) or name.startswith("service-account"):
        return "secret"
    if re.search(r"\.env(\.[^.]+)?$", name) and not name.endswith((".example", ".sample", ".template")):   # prod.env, db.env.local
        return "secret"
    if low.startswith(".claude/worktrees/"):
        return "another worktree"
    return ""


def refusal(rel: str, s: Settings, linked: Iterable[str] = ()) -> str:
    """Why a path stays here, or "" when it may go."""
    why = never(rel)
    if why:
        return why
    if clean(rel).lower().endswith(DATA_EXTS) and not listed(rel, s.allow_data):
        return "local data"
    if listed(rel, s.never_upload):
        return "never_upload"
    if listed(rel, s.skip) and rel not in linked:
        return "skip"
    return ""


def git(cwd: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout


def find_root(cwd: Path) -> tuple[Path, bool]:
    """(the folder to send, is it a git repo). A folder git ignores is a fixture, so it is sent on its own."""
    cwd = cwd.resolve()
    try:
        top = Path(git(cwd, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
    except (OSError, subprocess.CalledProcessError):
        return cwd, False
    if cwd != top:
        ignored = subprocess.run(["git", "-C", str(top), "check-ignore", "-q", str(cwd)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if ignored.returncode == 0:
            return cwd, False
    return top, True


@dataclass(frozen=True)
class Manifest:
    root: Path
    is_git: bool
    files: dict                                         # path -> file mode
    left_out: dict                                      # path -> why
    linked: frozenset                                   # files under "skip" that go along: a docs page links to them, or a test names them
    tracked: frozenset
    to_lf: frozenset                                    # text this Windows checkout holds with CRLF and git stores with LF
    named: frozenset = frozenset()                      # the ones of "linked" that a test names

    def content(self, rel: str) -> bytes:
        """The bytes to send: what a Linux checkout would hold, or a script from a Windows one couldn't even start."""
        data = (self.root / rel).read_bytes()
        return data.replace(b"\r\n", b"\n") if rel in self.to_lf else data


def _git_paths(root: Path, *args: str) -> list[str]:
    return [p for p in git(root, *args).decode("utf-8", "surrogateescape").split("\0") if p]


def _crlf_only_here(root: Path) -> frozenset:
    """Files whose CRLF comes from git's own conversion on this machine (core.autocrlf, or a text attribute)."""
    try:
        auto = git(root, "config", "core.autocrlf").decode().strip().lower() in ("true", "input")
    except subprocess.CalledProcessError:
        auto = False
    out = set()
    for line in _git_paths(root, "ls-files", "--eol", "-co", "--exclude-standard", "-z"):
        info, _, rel = line.partition("\t")
        stored, here, attr = info.split(None, 2) if len(info.split(None, 2)) == 3 else (*info.split(None, 1), "")
        if here not in ("w/crlf", "w/mixed") or "eol=crlf" in attr or "-text" in attr:
            continue
        if stored == "i/lf" or (stored == "i/" and (auto or "text" in attr)):
            out.add(rel)
    return frozenset(out)


def _plain_paths(root: Path) -> list[str]:
    out = []
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in CACHE_PARTS and d not in SECRET_PARTS)
        out += [(Path(folder) / n).relative_to(root).as_posix() for n in names]
        if len(out) > MAX_PLAIN_FILES:
            raise BurstError(f"{root} isn't a git repo and holds more than {MAX_PLAIN_FILES} files: Burst sends a git repo, or a small fixture")
    return sorted(out)


def docs_links(root: Path, paths: set) -> set:
    """Files that a page under docs/ links to with a relative link."""
    found = set()
    top = os.path.realpath(root)
    for rel in paths:
        if not (rel.startswith("docs/") and rel.endswith(".md")):
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for target in LINK.findall(text):
            target = target.split("#", 1)[0]
            if not target or "://" in target or target.startswith("/"):
                continue
            full = os.path.realpath(os.path.join(top, os.path.dirname(rel), target))
            hit = os.path.relpath(full, top).replace(os.sep, "/") if full.startswith(top + os.sep) else ""
            if hit in paths and Path(hit).suffix.lower() in LINKED_EXTS:
                found.add(hit)
    return found


def _path_parts(node: ast.AST) -> list:
    """A path as a test writes it, in parts: the text that is written out, and None for each part worked out at run time."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):                 # f"docs/{name}"
        return [v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else None for v in node.values]
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):     # ROOT / "docs" / name, "docs/" + name
        return [*_path_parts(node.left), *(["/"] if isinstance(node.op, ast.Div) else []), *_path_parts(node.right)]
    if isinstance(node, ast.Call) and node.args and not node.keywords:              # os.path.join(ROOT, "docs", name), Path("docs", name)
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
        if name in PATH_CALLS and not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Constant)):     # never ", ".join(...)
            parts = _path_parts(f.value) if name == "joinpath" and isinstance(f, ast.Attribute) else []
            for arg in node.args:
                parts += (["/"] if parts else []) + _path_parts(arg)
            return parts
    return [None]


def _shape(parts: list) -> tuple:
    """Those parts with written-out neighbours joined and a start worked out at run time (ROOT / ...) dropped; () when it can't be a path."""
    out: list = []
    for part in parts:
        if part is not None and out and out[-1] is not None:
            out[-1] += part
        elif part is not None or (out and out[-1] is not None):
            out.append(part)
    if out:
        out[0] = clean(out[0]).lstrip("/")
        out = [re.sub(r"/+", "/", p.replace("\\", "/")) if p else p for p in out if p != ""]
    text = "".join(p for p in out if p)
    return tuple(out) if out and out[0] and "\n" not in text and len(text) <= MAX_NAMED else ()


def names_in(source: str) -> tuple:
    """(every short text a test file holds, every path shape it builds). Raises what ast.parse raises."""
    texts, shapes = set(), set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value and "\n" not in node.value and len(node.value) <= MAX_NAMED:
                texts.add(node.value.replace("\\", "/").strip("/"))
        elif not isinstance(node, (ast.JoinedStr, ast.BinOp, ast.Call)):
            continue
        shape = _shape(_path_parts(node))
        if shape:
            shapes.add(shape)
    return texts, shapes


def tests_name(root: Path, paths: Iterable[str], s: Settings) -> set:
    """Files under "skip" that a test names, so a test that reads one finds it in the cloud too.

    A test names a file when its source writes the path out, from the repo's root or from the test's own folder: as one
    text ("records/a/b.html"), or joined (ROOT / "records" / "b.html", os.path.join, Path, "+"). A part worked out at
    run time (f"records/a/{name}", folder / name) counts only when the whole path is a file here and each such part is a
    text of that same test file. Only test files that are sent themselves are read. Only the named files go, never
    the folder around them, and "skip" is the only rule this beats: a secret, local data or never_upload stays here.
    """
    paths = list(paths)
    may = sorted(p for p in paths if refusal(p, s) == "skip")
    if not may:
        return set()
    known, found = set(may), set()
    plain = all(p.endswith("/") and not re.search(r"[*?\[]", p) for p in s.skip)
    words = [clean(p).rstrip("/").rsplit("/", 1)[-1].lower() for p in s.skip]      # a path into a skipped folder spells the folder's name
    for rel in paths:
        name = rel.rsplit("/", 1)[-1]
        if not rel.endswith(".py") or not (name == "conftest.py" or any(fnmatch.fnmatch(name, p) for p in s.test_files)) or refusal(rel, s):
            continue
        try:
            source = (root / rel).read_text(encoding="utf-8", errors="ignore")
            if plain and not any(w in source.lower() for w in words):
                continue
            texts, shapes = names_in(source)
        except (OSError, SyntaxError, ValueError, RecursionError):      # a file Python can't read names nothing
            continue
        for shape in shapes:
            if None not in shape:
                found |= {p for p in (posixpath.normpath(shape[0]), posixpath.normpath(posixpath.join(posixpath.dirname(rel), shape[0]))) if p in known}
                continue
            whole = re.compile("".join("(.+)" if p is None else re.escape(p) for p in shape))
            at = bisect.bisect_left(may, shape[0])
            while at < len(may) and may[at].startswith(shape[0]):
                hit = whole.fullmatch(may[at])
                if hit and all(g.strip("/") in texts for g in hit.groups()):
                    found.add(may[at])
                at += 1
    return found


def link_target_ok(root: Path, path: Path, s: Settings) -> bool:
    """A link may go only when it leads to a file inside the repo that could go by itself."""
    try:
        target = path.resolve(strict=True)
        rel = target.relative_to(root.resolve()).as_posix()
    except (OSError, ValueError, RuntimeError):
        return False
    return target.is_file() and not refusal(rel, s)


def folder_link(root: Path, rel: str, s: Settings, linked: Iterable[str] = ()) -> str:
    """Why a file reached through a linked folder stays here, or "". Git lists a Windows junction's files as the repo's own."""
    home = os.path.realpath(root)
    full = os.path.join(os.path.realpath(os.path.join(home, os.path.dirname(rel))), os.path.basename(rel))
    if not full.startswith(home.rstrip(os.sep) + os.sep):
        return "a linked folder that leads outside the repo"
    return refusal(os.path.relpath(full, home).replace(os.sep, "/"), s, linked)


def collect(cwd: Path, s: Settings) -> Manifest:
    """Every file that may go to the cloud from the repo (or the small fixture folder) that holds cwd."""
    root, is_git = find_root(cwd)
    modes: dict = {}
    if is_git:
        for line in _git_paths(root, "ls-files", "-s", "-z"):
            info, _, rel = line.partition("\t")
            modes[rel] = 0o755 if info.startswith("100755") else 0o644
        paths = sorted(set(_git_paths(root, "ls-files", "-co", "--exclude-standard", "-z")) - set(_git_paths(root, "ls-files", "-d", "-z")))
    else:
        paths = _plain_paths(root)
    named = tests_name(root, paths, s)
    linked = docs_links(root, set(paths)) | named
    files, left = {}, {}
    for rel in paths:
        why = refusal(rel, s, linked) or folder_link(root, rel, s, linked)
        full = root / rel
        if not why and full.is_symlink() and not link_target_ok(root, full, s):
            why = "a link that leads outside, or to a file that stays here"
        if not why and not full.is_file():
            why = "not a file (a submodule?)"
        if why:
            left[rel] = why
            continue
        runs = os.name != "nt" and bool(full.stat().st_mode & stat.S_IXUSR)
        files[rel] = modes.get(rel, 0o755 if runs else 0o644)
    if not is_git and sum((root / r).stat().st_size for r in files) > MAX_PLAIN_BYTES:
        raise BurstError(f"{root} isn't a git repo and is too big for a fixture: Burst sends a git repo")
    return Manifest(root, is_git, files, left, frozenset(linked & set(files)), frozenset(modes), _crlf_only_here(root) if is_git else frozenset(),
                    frozenset(named & set(files)))


def digests(m: Manifest) -> dict:
    """What each file holds, so a later run can send only what changed. The run bit counts: a script needs it."""
    return {rel: hashlib.sha256(m.content(rel)).hexdigest() + ("x" if mode == 0o755 else "") for rel, mode in m.files.items()}


def key_shaped(m: Manifest) -> list:
    """The files to be sent that hold text shaped like a real key. Names only: the text itself is never printed."""
    hits = []
    for rel in sorted(m.files):
        if (m.root / rel).stat().st_size > 2 * 1024 * 1024:
            continue
        text = m.content(rel).decode("utf-8", "ignore")
        if any(looks_random(k.group(1)) for shape in KEY_SHAPES for k in shape.finditer(text)):
            hits.append(rel)
    return hits


def pack(m: Manifest, files: Iterable[str], s: Settings, extra: Mapping[str, bytes]) -> bytes:
    """A tar.gz of those files plus Burst's own (extra, under .burst/). Every path is checked again here."""
    buf = io.BytesIO()

    def add(tf: tarfile.TarFile, name: str, data: bytes, mode: int) -> None:
        info = tarfile.TarInfo(name)
        info.size, info.mode, info.mtime = len(data), mode, MTIME
        tf.addfile(info, io.BytesIO(data))

    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=3) as tf:
        for rel in sorted(files):
            full = m.root / rel
            why = refusal(rel, s, m.linked) or folder_link(m.root, rel, s, m.linked) or ("unsafe link" if full.is_symlink() and not link_target_ok(m.root, full, s) else "")
            if why:
                raise RuntimeError(f"refusing to send {rel}: {why}")
            add(tf, rel, m.content(rel), m.files.get(rel, 0o644))
        for name, data in sorted(extra.items()):
            add(tf, f"{META_DIR}/{name}", data, 0o644)
    return buf.getvalue()


# ---- is the snapshot still right? -----------------------------------------------------------------------------------

def _sha(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def snapshot_keys(root: Path, s: Settings) -> dict:
    """What the snapshot was built from. "image" changed: build it again. "deps" changed: reinstall on each machine."""
    contents = {}
    for rel in s.install_files:
        path = root / rel
        contents[rel] = path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8", "replace") if path.is_file() else None
    return {"image": _sha([s.image, s.apt, s.setup, s.env]), "deps": _sha([s.install, contents, PYTEST_SPLIT])}
