#!/usr/bin/env python3
"""Project Board tool: validate BOARD.json, apply one lifecycle event, render board.html.

Stdlib only. Every event validates the data, applies the change to a copy, validates
the result, renders the page IN MEMORY, then writes both files through temp files
and atomic replaces: a failed event leaves BOARD.json untouched. Every event bumps
`version` once. Never hand-edit board.html; hand-edit BOARD.json only for text (titles,
summaries), then run `render`.

  render_board.py BOARD.json init --title "..." --head "<outcome>" [--test "..."] --job <id> --job-title "..." [--iteration]
                                                        start a board for a project not cut by /f-schedule
                                                        (--iteration: a board of small jobs added as they are found)
  render_board.py BOARD.json init ... --audit <run record path> --ticket <path> --footprint "src/x/" --est <n>
                                                        an audit board (/f-audit): an iteration board whose jobs are
                                                        the findings the owner kept; project.audit names the run record
  render_board.py BOARD.json [render] [--standalone]   validate + write board.html (--standalone rewrites a tracked page: to open it, use show)
  render_board.py BOARD.json show                       open the board in the browser and write nothing in the repo
                                                        (a fragment opens from a standalone copy in the temp folder,
                                                        a snapshot; FOREMAN_BOARD_NO_OPEN=1 prints the path instead)
  The board opens in the browser on its first page and at a topping out (FOREMAN_BOARD_NO_OPEN=1: never).
  render_board.py BOARD.json check                      validate only
  render_board.py BOARD.json next [--after-close <job>] eligible jobs (now, or after closing <job>)
  render_board.py BOARD.json start   <job> --run J7 [--builder standard|strong] [--difficulty 1-5]
                                     (--builder is a label from the repo profile's Builders row, never a model
                                     name; a restart after a HALT on the other label records the swap)
  render_board.py BOARD.json rate    <job> --difficulty 1-5
                                     (the planned rating of an open build job, from its ticket's Difficulty line:
                                     for a board cut before ratings reached it, a split child, or a re-cut)
  render_board.py BOARD.json close   <job> --pr "#22" --merge <sha> (--next <job> | --no-next --reason "...")
                                     [--run J7] [--note "..."] [--standfirst "..."]
                                     [--work-orders n] [--report <dev report path>] [--difficulty held|off|not-valid]
                                     (a job whose builder was swapped closes not-valid, whatever is passed)
  render_board.py BOARD.json halt    <job> --reason "..." --to open|decision [--decision "..."]
  render_board.py BOARD.json decided <job> --note "the owner's decision, quoted"
  render_board.py BOARD.json ask     <job> --decision "..." [--from <job>]
                                     (an open build job whose ticket a change of plan may have made stale: it
                                     waits on the owner, and can't start, until 'decided' or 'covered';
                                     --from: the job whose change of plan raised it)
  render_board.py BOARD.json add     <job> --title "..." [--needs a,b] [--decision "..."] [--summary "..."]
                                     [--merged --pr "#5" --merge <sha> --run J5]   (backfill a job already merged)
  render_board.py BOARD.json split   <job> --into "a=Title A,b=Title B" [--chain] [--active a] [--rewire "05=a,06=a+b"]
                                     (a suffix or the full child id; --chain: each child needs the one before it;
                                     --rewire: which child(ren) each dependent of the parent needs, by what it uses;
                                     a dependent not named needs every child, or the last one with --chain)
  render_board.py BOARD.json covered <job> --by <job> --quote "<the owner's words>"   (an open job made redundant: it leaves the board)
  render_board.py BOARD.json promote <job> --ticket <path> --footprint a/,b/ --est n [--difficulty-planned 1-5]
                                     [--title ...] [--summary ...]
                                     (a placeholder becomes a build job, at a re-cut point)
  render_board.py BOARD.json footprint-check <job> --missed "a.py,b.md" --unused "tests/x/"
                                     (a merged job's real diff against its footprint, at /f-signoff Step 3.2b)
  render_board.py BOARD.json check --land <job>         may this job land now? refuses while a gate is open
  render_board.py BOARD.json width [--lanes 2]          the cut's width: waves, longest chain, a two-lane
                                                        estimate and its ceiling, pairs now, warnings
  render_board.py BOARD.json accuracy                   footprints against the landed diffs, summed
  render_board.py BOARD.json preflight <job>[,<job>...] [--unattended] [--machine a,b] [--env .env[,other]]
                                     can each job run here and now? owner, machine and logins against its requires;
                                     prints RUN or SKIP per job, exit 4 if any is skipped (read-only; never prints a value)
  add and promote take the v2 fields: --ticket, --footprint, --barriers, --consumes, --gates, --requires
  (comma lists), --uses "03=what it uses; 04=..." (or a JSON object), --est n; add also --placeholder.
  split takes --est "a=3,b=4" and --ticket "a=path,b=path"; on a v2 board --est and --ticket for every
  child and --rewire for every dependent are required.
  render_board.py BOARD.json set-next <job>
  render_board.py BOARD.json commission --path <COMMISSION.json, relative to BOARD.json> | --clear
                                     (a commission holds this board: the page shows it; --clear when it ends)
  render_board.py BOARD.json serves  <job> --goals 1,2 | none   (the commission's goals a job moves)
  render_board.py BOARD.json pr      <job> --pr "#22"     (its pull request is open: the page says so until the close)
  render_board.py BOARD.json later   <job> --why "..."    (the owner put it off: it isn't offered as next; later <job> --clear takes that back)
  render_board.py BOARD.json summary <job> --text "..."   (what the job builds, in plain words; check warns on a summary of plan references only)
  render_board.py BOARD.json topout --report <path to the topping out report> [--quote "<the owner's words>"] [--head yes|partly|no]
  render_board.py BOARD.json report                    a topped-out board: print the mechanical part of the topping out
                                                        report (jobs, PRs, merges, carried over, owed) as Markdown
                                     the board's head is reached: freeze the board (no event runs after it);
                                     jobs not merged or resolved are carried over to the next head. Without
                                     --quote only when every job is merged or resolved; with any job unfinished,
                                     the owner's own words (--quote), never a goal's. No eligible next job alone
                                     is not a topping out

Jobs have a `kind`: `build` (default: delivered by a run and a PR) or `decision`
(delivered by the owner's decision). Stored states:
  build:    open | in-progress | merged | decision (halted for an owner question)
  decision: decision | resolved
  placeholder: open (an area not yet detailed: never ready, never started; `promote` makes it a build job)
`open` jobs are shown as ready (every need satisfied) or blocked; a need is satisfied
when its job is `merged` or `resolved`. At most one job is in progress at a time.
A `gate` is an order-only rule: the job may not land (close) before its gate is merged or resolved.
With one lane, an open build gate also holds the job back from starting (it shows as blocked); a gate
on a decision does so only while that decision can't yet be decided. A board with project.schedule 2
(cut by /f-schedule v2) also requires `uses` for every need, and ticket, footprint and est_work_orders
on every open build job. A board with project.audit (an audit board, made by `init --audit`) requires
ticket, footprint and est_work_orders on every open build job too; its merged jobs are not counted
toward the next audit (skills/f-audit/audit-due.mjs).

Exit codes: 0 ok · 1 the data is invalid (BOARD ERROR) · 2 bad usage or an impossible
event (USAGE ERROR) · 3 crash · 4 the event was recorded but the page wasn't written.
Write order: BOARD.json is authoritative and is written first (atomic replace); board.html is
derived from it and written second. Exit 1-3: BOARD.json unchanged. Exit 4: BOARD.json holds
the new version, the page is stale; fix the cause and run `render` (never replay the event).
"""
import base64
import copy
import datetime
import html
import json
import os
import posixpath
import re
import sys
from pathlib import Path

KINDS = ("build", "decision", "placeholder")
STORED = {"build": ("open", "in-progress", "merged", "decision"), "decision": ("decision", "resolved"),
          "placeholder": ("open",)}
LANE_NAMES = ("A", "B")
LANE_MODE = False   # set by validate(): the board has project.lanes (two jobs at once, METHOD.md §13)
REQUIRES = ("screen", "browser", "owner", "windows", "macos", "linux", "docker", "postgres", "gpu")
LIST_FIELDS = ("gates", "footprint", "barriers", "consumes", "requires")
# login:<NAME> in requires: the job needs a login, key or password, named by the environment variable that holds it
# (never the value). A login is checked by preflight, not against a machine's capabilities.
LOGIN = re.compile(r"^login:([A-Za-z_][A-Za-z0-9_]{0,63})$")
SECRET_LIKE = re.compile(r"^(sk|pk|rk)[-_]|^(ghp|gho|ghs|ghu|github_pat)_|^xox[abprs]-|^AKIA|^AIza|^eyJ", re.I)
TAG_ICON = {"screen": "🖥️", "browser": "🌐", "owner": "👤", "windows": "💻", "macos": "💻", "linux": "💻",
            "docker": "🐳", "postgres": "🐘", "gpu": "⚡"}
ATTENTION = ("owner", "screen", "browser")   # with every login: what the owner sets up or attends before a job runs
SHOWN = ("merged", "resolved", "in-progress", "ready", "blocked", "decision")
LABEL = {"merged": "merged", "resolved": "decided", "in-progress": "in progress", "ready": "ready to build",
         "blocked": "blocked", "decision": "needs a decision"}
DONE = ("merged", "resolved")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,15}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BUILDERS = ("standard", "strong")   # labels only: the repo profile's Builders row maps them to a delivery (RULES.md)
CHECKS = ("held", "off", "not-valid")   # the dev report's Difficulty check (METHOD.md §2 step 3a)
CHECK_LABEL = {"held": "held", "off": "off", "not-valid": "not valid"}
RATINGS = ("1", "2", "3", "4", "5")


def band(n):
    """A rating read as a rough band (METHOD.md §2 step 3a): a before-the-job estimate is coarse."""
    return "low" if n <= 2 else "mid" if n == 3 else "high"


def difficulty_text(b):
    """The planned rating (cut by /f-schedule), the rating at the opener, and the check at the close."""
    p, r, chk = b.get("difficulty_planned"), b.get("difficulty"), b.get("difficulty_check")
    if r and p and p != r:
        head = f"planned {p} → rated {r} ({band(r)})"
    elif r:
        head = f"rated {r} ({band(r)})"
    elif p:
        head = f"planned {p} ({band(p)})"
    else:
        head = ""
    return " · ".join(x for x in (head, chk and f"check {CHECK_LABEL[chk]}") if x)
WARNINGS = []


class SpineError(Exception):
    def __init__(self, errors):
        self.errors = errors


class Usage(Exception):
    pass


# ---------------------------------------------------------------- model

def kind(b):
    return b.get("kind", "build")


REF = re.compile(r"\b(?:plan|task|tasks|carries|carry|vp|t|d)[-\s]?\d*\b|[;,.:()+&/]|\band\b", re.I)


def refs_only(summary):
    """True when a summary holds nothing but plan references, e.g. 'Plan task T2; carries VP-6.'"""
    if not summary or not summary.strip():
        return False
    return len(REF.sub(" ", summary).split()) < 2


def stored(b):
    s = b.get("state")
    if s in ("ready", "blocked") and kind(b) == "build":
        WARNINGS.append(f"job {b.get('id')}: legacy stored state {s!r} read as 'open' (ready/blocked are derived)")
        return "open"
    return s


def v2(board):
    return (board.get("project") or {}).get("schedule") == 2


def audit_board(board):
    return bool((board.get("project") or {}).get("audit"))


AUDIT_RECORD = re.compile(r"(^|[\\/])AUDIT-[^\\/]+\.md$")


def lanes_on(board):
    return bool((board.get("project") or {}).get("lanes"))


def next_ids(board):
    """The job(s) marked next: one id, or in lane mode one per lane."""
    n = board.get("next")
    if isinstance(n, dict):
        return {v for v in n.values() if v}
    return {n} if n else set()


def machine_req(b):
    """What a job needs of the machine it runs on (its requires, without the logins)."""
    return {r for r in b.get("requires", []) if isinstance(r, str) and not r.startswith("login:")}


def logins(b):
    return [r[6:] for r in b.get("requires", []) if isinstance(r, str) and r.startswith("login:")]


def secret_like(name):
    """A login entry that looks like a value (a key, a token), not a variable's name."""
    return bool(SECRET_LIKE.search(name)) or (len(name) >= 20 and any(c.islower() for c in name)
                                               and any(c.isupper() for c in name) and any(c.isdigit() for c in name))


def attention(r):
    return r in ATTENTION or r.startswith("login:")


def tag_text(r):
    if r.startswith("login:"):
        return "🔑 " + r[6:]
    if r.startswith("reach:"):
        return "📡 " + r[6:]
    return TAG_ICON.get(r, "•") + " " + r


def tag_html(rs):
    return "".join(f'<span class="tag{" att" if attention(r) else ""}">{esc(tag_text(r))}</span>' for r in rs)


def rib_icons(b):
    """The icons drawn beside a rib's number: one per kind of need, for a job not done yet."""
    out = []
    for r in b.get("requires", []):
        i = tag_text(r).split(" ")[0]
        if i not in out:
            out.append(i)
    return "".join(out)


def lane_caps(board, lane):
    caps = ((board.get("project") or {}).get("lane_caps") or {}).get(lane)
    return None if caps is None else set(caps)


def lane_holds(board, lane):
    """The jobs a lane holds: its job in progress and its reservation."""
    return [b for b in board["jobs"] if b.get("lane") == lane and stored(b) == "in-progress"
            or (b.get("reserved") or {}).get("lane") == lane]


def other_lane(lane):
    return "B" if lane == "A" else "A"


def retire(board, run, why):
    """Lane mode: a J-number that may never be used again (one-lane boards keep their old shape)."""
    if run and lanes_on(board):
        board.setdefault("retired_runs", [])
        if run not in board["retired_runs"]:
            board["retired_runs"].append(run)
        board.setdefault("log", []).append(f"v{board['version'] + 1}: {run} retired: {why}")


def runs_used(board):
    used = set(board.get("retired_runs", []))
    for b in board["jobs"]:
        if b.get("run"):
            used.add(b["run"])
        if (b.get("reserved") or {}).get("run"):
            used.add(b["reserved"]["run"])
        for n in b.get("notes", []):
            m = re.match(r"HALTED in (\S+):", n)
            if m:
                used.add(m.group(1))
    return used


def lane_refusal(board, b, lane, overlap_ok=False):
    """Why lane may not take job b (start or reserve), or None."""
    other = other_lane(lane)
    res = b.get("reserved") or {}
    if res and res.get("lane") != lane:
        return f"job {b['id']} is reserved by Lane {res['lane']}"
    caps = lane_caps(board, lane)
    if caps is not None and not machine_req(b) <= caps:
        return f"Lane {lane}'s machine lacks {sorted(machine_req(b) - caps)} that job {b['id']} requires"
    if not overlap_ok:
        noise = ((board["project"].get("cut") or {}).get("noise", []))
        for x in lane_holds(board, other):
            if x["id"] == b["id"]:
                return f"job {b['id']} is held by Lane {other}"
            why = clash(b, x, noise)
            if why:
                return f"job {b['id']} overlaps Lane {other}'s job {x['id']} ({why}); --overlap-ok --quote \"<the owner's words>\" is the only way past"
    return None


def open_gates(b, by_id):
    """The job's gates not yet merged or resolved."""
    return [g for g in b.get("gates", []) if g in by_id and stored(by_id[g]) not in DONE]


def gate_blocks(g, by_id):
    """An open gate holds a job back from starting when one lane can't clear it first: a build job (or a
    placeholder) still to be built, or a decision that can't be decided yet (its own needs unfinished)."""
    x = by_id[g]
    if LANE_MODE and kind(x) != "decision":
        return False
    if kind(x) == "decision":
        return not all(stored(by_id[n]) in DONE for n in x.get("needs", []) + x.get("gates", []) if n in by_id)
    return True


def shown_state(b, by_id):
    s = stored(b)
    if s != "open":
        return s
    if kind(b) == "placeholder" or b.get("later"):
        return "blocked"
    if not all(stored(by_id[n]) in DONE for n in b.get("needs", [])):
        return "blocked"
    return "blocked" if any(gate_blocks(g, by_id) for g in open_gates(b, by_id)) else "ready"


def eligible(board):
    by_id = {b["id"]: b for b in board["jobs"]}
    return [b for b in board["jobs"] if shown_state(b, by_id) == "ready"]


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def swapped(b):
    """The builder changed during the job (only possible at a restart after a HALT)."""
    bl = b.get("builders") if isinstance(b.get("builders"), list) else []
    return any(x != y for x, y in zip(bl, bl[1:]))


def builder_text(b):
    bl = b.get("builders") or []
    return " → ".join(x for i, x in enumerate(bl) if i == 0 or bl[i - 1] != x)


def day_span(b):
    try:
        a, z = datetime.date.fromisoformat(b["started"]), datetime.date.fromisoformat(b["closed"])
    except (KeyError, TypeError, ValueError):
        return None
    n = (z - a).days + 1
    return f"{n} day{'s' if n != 1 else ''}"


def validate(board):
    global LANE_MODE
    e = []
    if not isinstance(board, dict):
        raise SpineError(["BOARD.json is not an object"])
    LANE_MODE = isinstance(board.get("project"), dict) and bool(board["project"].get("lanes"))
    if type(board.get("schema")) is not int or board.get("schema") != 1:
        e.append(f"schema must be 1, got {board.get('schema')!r}")
    project = board.get("project")
    if not isinstance(project, dict):
        e.append("project must be an object")
        project = {}
    if not is_str(project.get("title")):
        e.append("project.title is empty")
    head = project.get("head")
    if not isinstance(head, dict) or not is_str(head.get("outcome")):
        e.append("project.head.outcome is empty")
    if isinstance(head, dict) and head.get("test") is not None and not isinstance(head.get("test"), str):
        e.append("project.head.test must be a string when present")
    for f in ("owed", "alerts", "facts"):
        v = project.get(f, [])
        if not isinstance(v, list) or not all(isinstance(n, str) for n in v):
            e.append(f"project.{f} must be a list of strings")
    les = project.get("lesson")
    if les is not None and not (isinstance(les, dict) and is_str(les.get("title")) and isinstance(les.get("rule", ""), str)):
        e.append("project.lesson must be an object with a title (and an optional rule)")
    owed = project.get("owed", [])
    if not isinstance(owed, list) or not all(isinstance(n, str) for n in owed):
        e.append("project.owed must be a list of strings")
    for f in ("eyebrow", "standfirst", "project_file"):
        if f in project and project[f] is not None and not isinstance(project[f], str):
            e.append(f"project.{f} must be a string")
    if "commission" in project and not is_str(project["commission"]):
        e.append("project.commission must be the path of the commission's COMMISSION.json, relative to BOARD.json")
    if project.get("mode") not in (None, "iteration"):
        e.append(f"project.mode must be 'iteration' when present, got {project.get('mode')!r}")
    if project.get("schedule") not in (None, 2) or type(project.get("schedule", 2)) is not int:
        e.append(f"project.schedule must be 2 when present (a board cut by /f-schedule v2), got {project.get('schedule')!r}")
    if "audit" in project and not (is_str(project["audit"]) and AUDIT_RECORD.search(project["audit"].strip())):
        e.append(f"project.audit must be the path of the audit's run record (foreman/audits/AUDIT-<date>.md), got {project.get('audit')!r}")
    ln = project.get("lanes")
    if ln is not None and ln != list(LANE_NAMES):
        e.append(f"project.lanes must be exactly [\"A\", \"B\"] (two lanes, never more), got {ln!r}")
    lc = project.get("lane_caps")
    if ln and not (isinstance(lc, dict) and set(lc) == set(LANE_NAMES)):
        e.append("a board with lanes needs project.lane_caps for both A and B (what each lane's machine has, "
                 "from the repo profile's Lanes row; an empty list means nothing special)")
    rr = board.get("retired_runs", [])
    if not isinstance(rr, list) or not all(is_str(x) for x in rr):
        e.append("retired_runs must be a list of J-numbers")
    if lc is not None:
        if not (isinstance(lc, dict) and set(lc) <= set(LANE_NAMES) and all(
                isinstance(v, list) and all(isinstance(x, str) and (x in REQUIRES or re.match(r"^reach:\S+$", x)) for x in v)
                for v in lc.values())):
            e.append(f"project.lane_caps must map A and B to lists from {', '.join(REQUIRES)}, reach:<name>")
    cut = project.get("cut")
    if cut is not None or project.get("schedule") == 2:
        if not isinstance(cut, dict):
            e.append("project.cut must be {noise: [files], hot: [files], reproof: 0-9, max_work_orders: n} on a v2 board "
                     "(/f-schedule copies it from the repo profile)")
        else:
            for f in ("noise", "hot"):
                if not isinstance(cut.get(f, []), list) or not all(is_str(x) for x in cut.get(f, [])):
                    e.append(f"project.cut.{f} must be a list of file paths")
            rp, mx = cut.get("reproof"), cut.get("max_work_orders")
            if type(rp) is not int or not 0 <= rp <= 9:
                e.append(f"project.cut.reproof must be a whole number of work orders, 0 to 9, got {rp!r}")
            if type(mx) is not int or mx < 1:
                e.append(f"project.cut.max_work_orders must be a positive whole number, got {mx!r}")
    top = board.get("topped_out")
    if top is not None:
        if not (isinstance(top, dict) and isinstance(top.get("date"), str) and DATE.match(top["date"])
                and type(top.get("version")) is int and is_str(top.get("report"))
                and isinstance(top.get("carried", []), list) and all(isinstance(x, str) for x in top.get("carried", []))):
            e.append("topped_out must be {date: YYYY-MM-DD, version: int, report: path, carried: [job ids]}")
        else:
            ids_now = {b.get("id") for b in board.get("jobs", []) if isinstance(b, dict)}
            missing = [x for x in top.get("carried", []) if x not in ids_now]
            if missing:
                e.append(f"topped_out.carried names jobs that aren't on the board: {missing}")
            if top.get("head_reached") not in (None, "yes", "partly", "no"):
                e.append("topped_out.head_reached must be yes, partly or no")
            if any(isinstance(b, dict) and b.get("state") == "in-progress" for b in board.get("jobs", [])):
                e.append("a topped-out board can't have a job in progress")
    pub = board.get("publish", {})
    if not isinstance(pub, dict):
        e.append("publish must be an object (use {} if not yet published)")
        pub = {}
    lh = pub.get("local_html", "board.html")
    if not isinstance(lh, str) or Path(lh).name != lh or not lh.endswith(".html"):
        e.append(f"publish.local_html must be a bare file name ending .html, got {lh!r}")
    if pub.get("url") is not None and not isinstance(pub.get("url"), str):
        e.append("publish.url must be a string or null")
    v = board.get("version")
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        e.append(f"version must be a positive integer, got {v!r}")
    up = board.get("updated")
    if not isinstance(up, str) or not DATE.match(up):
        e.append(f"updated must be a YYYY-MM-DD date, got {up!r}")
    else:
        try:
            datetime.date.fromisoformat(up)
        except ValueError:
            e.append(f"updated {up!r} is not a real date")
    nxt = board.get("next")
    if LANE_MODE:
        if not (nxt is None or isinstance(nxt, dict) and set(nxt) <= set(LANE_NAMES)
                and all(v is None or isinstance(v, str) for v in nxt.values())):
            e.append(f"in lane mode next is {{\"A\": job or null, \"B\": job or null}}, got {nxt!r}")
        nxt = None
    elif nxt is not None and not isinstance(nxt, str):
        e.append(f"next must be a job id or null, got {nxt!r}")
        nxt = None
    jobs = board.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        e.append("jobs must be a non-empty list")
        raise SpineError(e)
    ids = []
    for i, b in enumerate(jobs):
        if not isinstance(b, dict):
            e.append(f"job #{i} is not an object")
            continue
        bid = b.get("id")
        if not isinstance(bid, str) or not ID.match(bid):
            e.append(f"job #{i}: id {bid!r} must be 1-16 letters/digits/._-")
            continue
        ids.append(bid)
        k = kind(b)
        if k not in KINDS:
            e.append(f"job {bid}: kind {k!r} not one of {KINDS}")
            continue
        if not is_str(b.get("title")):
            e.append(f"job {bid}: title is empty")
        st = stored(b)
        if st not in STORED[k]:
            e.append(f"job {bid}: state {b.get('state')!r} not valid for kind {k} {STORED[k]}")
        needs = b.get("needs", [])
        if not isinstance(needs, list) or not all(isinstance(n, str) for n in needs):
            e.append(f"job {bid}: needs must be a list of job ids")
        notes = b.get("notes", [])
        if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
            e.append(f"job {bid}: notes must be a list of strings")
        if "serves" in b and not (isinstance(b["serves"], list) and all(type(g) is int for g in b["serves"])):
            e.append(f"job {bid}: serves must be a list of the commission's goal numbers")
        figs = b.get("figures", [])
        if not isinstance(figs, list) or len(figs) > 6 or not all(
                isinstance(x, dict) and is_str(x.get("n")) and is_str(x.get("label")) and x.get("tone", "") in ("", "good", "warn") for x in figs):
            e.append(f"job {bid}: figures must be a list of at most 6 {{n, label, tone: good|warn|''}}")
        if "lesson" in b and b["lesson"] is not None and not isinstance(b["lesson"], str):
            e.append(f"job {bid}: lesson must be a string")
        twigs = b.get("twigs", [])
        if not isinstance(twigs, list) or not all(isinstance(n, str) for n in twigs) or len(twigs) > 3:
            e.append(f"job {bid}: twigs must be a list of at most 3 strings")
        for f in ("summary", "ticket", "key", "run", "pr", "merge", "decision", "resolution"):
            if f in b and b[f] is not None and not isinstance(b[f], str):
                e.append(f"job {bid}: {f} must be a string")
        if st == "merged":
            if not is_str(b.get("pr")):
                e.append(f"job {bid}: merged but no pr recorded")
            if not isinstance(b.get("merge"), str) or not SHA.match(b["merge"]):
                e.append(f"job {bid}: merged but merge {b.get('merge')!r} is not a 7-40 char hex sha")
            if not is_str(b.get("run")):
                e.append(f"job {bid}: merged but no run recorded")
        if st == "decision" and not is_str(b.get("decision")):
            e.append(f"job {bid}: state 'decision' but no 'decision' text (what must be decided, by whom)")
        if st == "resolved" and not is_str(b.get("resolution")):
            e.append(f"job {bid}: resolved but no 'resolution' (the owner's decision, quoted)")
        if st == "in-progress" and not is_str(b.get("run")):
            e.append(f"job {bid}: in-progress but no run recorded")
        for f in LIST_FIELDS:
            v = b.get(f, [])
            if not isinstance(v, list) or not all(is_str(x) for x in v):
                e.append(f"job {bid}: {f} must be a list of non-empty strings")
        for x in b.get("footprint", []) if isinstance(b.get("footprint", []), list) else []:
            if isinstance(x, str) and (x.strip().startswith("/") or re.match(r"^[A-Za-z]:", x.strip())
                                       or norm_path(x).split("/")[0] in ("..", "")):
                e.append(f"job {bid}: footprint {x!r} must be a folder or file inside the repo (no '..', not absolute, not the root)")
        for r in (b.get("requires", []) if isinstance(b.get("requires", []), list) else []):
            if isinstance(r, str) and r.startswith("login:"):
                m = LOGIN.match(r)
                if not m:
                    e.append(f"job {bid}: a login in requires must be login:<NAME>, the environment variable that holds it "
                             f"(letters, digits and _, at most 64), never the value itself")
                elif secret_like(m.group(1)):
                    e.append(f"job {bid}: a login in requires looks like a key or token, not a variable's name: "
                             f"remove it from BOARD.json now, name the variable that holds it, and rotate the key if it was ever pushed")
        for r in (b.get("requires", []) if isinstance(b.get("requires", []), list) and project.get("schedule") == 2 else []):
            if isinstance(r, str) and r not in REQUIRES and not re.match(r"^reach:\S+$", r) and not r.startswith("login:"):
                e.append(f"job {bid}: requires {r!r} is not one of {', '.join(REQUIRES)}, reach:<name> or login:<NAME>")
        uses = b.get("uses", {})
        if not isinstance(uses, dict) or not all(isinstance(k, str) and is_str(v) for k, v in uses.items()):
            e.append(f"job {bid}: uses must map a needed job id to what this job uses from it")
        est = b.get("est_work_orders")
        if est is not None and (type(est) is not int or est < 1):
            e.append(f"job {bid}: est_work_orders must be a positive whole number, got {est!r}")
        if "lane" in b and (not LANE_MODE or b["lane"] not in LANE_NAMES or st != "in-progress"):
            e.append(f"job {bid}: lane {b['lane']!r} is only for a job in progress on a board with lanes (A or B)")
        res = b.get("reserved")
        if res is not None and not (LANE_MODE and isinstance(res, dict) and res.get("lane") in LANE_NAMES
                                    and is_str(res.get("run")) and st == "open" and kind(b) == "build"):
            e.append(f"job {bid}: reserved must be {{lane: A|B, run: J<n>}} on an open build job, in lane mode")
        bl = b.get("builders")
        if bl is not None and not (isinstance(bl, list) and bl and all(x in BUILDERS for x in bl)):
            e.append(f"job {bid}: builders must be a non-empty list of {', '.join(BUILDERS)} (labels, never a model name)")
        dif = b.get("difficulty")
        if dif is not None and (type(dif) is not int or not 1 <= dif <= 5):
            e.append(f"job {bid}: difficulty must be a whole number 1 to 5, got {dif!r}")
        pdif = b.get("difficulty_planned")
        if pdif is not None and (type(pdif) is not int or not 1 <= pdif <= 5):
            e.append(f"job {bid}: difficulty_planned must be a whole number 1 to 5, got {pdif!r}")
        chk = b.get("difficulty_check")
        if chk is not None and chk not in CHECKS:
            e.append(f"job {bid}: difficulty_check must be one of {', '.join(CHECKS)}, got {chk!r}")
        elif chk is not None and swapped(b) and chk != "not-valid":
            e.append(f"job {bid}: its builder was swapped, so difficulty_check must be not-valid")
        wo = b.get("work_orders")
        if wo is not None and (type(wo) is not int or wo < 1):
            e.append(f"job {bid}: work_orders must be a positive whole number, got {wo!r}")
        for f in ("started", "closed"):
            if f in b and not (isinstance(b[f], str) and DATE.match(b[f])):
                e.append(f"job {bid}: {f} must be a YYYY-MM-DD date, got {b[f]!r}")
        if isinstance(b.get("started"), str) and isinstance(b.get("closed"), str) and b["closed"] < b["started"]:
            e.append(f"job {bid}: closed {b['closed']} is before started {b['started']}")
        if "report" in b and not is_str(b["report"]):
            e.append(f"job {bid}: report must be the dev report's path")
        fc = b.get("footprint_check")
        if fc is not None and not (isinstance(fc, dict) and all(
                isinstance(fc.get(k, []), list) and all(isinstance(x, str) for x in fc.get(k, [])) for k in ("missed", "unused"))):
            e.append(f"job {bid}: footprint_check must be {{missed: [files], unused: [folders]}}")
    if len(ids) != len(set(ids)):
        e.append("duplicate job ids")
    if e:
        raise SpineError(e)
    known = set(ids)
    for b in jobs:
        fc = b.get("footprint_check")
        if isinstance(fc, dict):
            decl = {norm_dir(x) for x in b.get("footprint", [])}
            un = [norm_dir(x) for x in fc.get("unused", [])]
            if len(un) != len(set(un)) or not set(un) <= decl:
                e.append(f"job {b['id']}: footprint_check.unused must name each unused folder of its footprint once")
        for f in ("needs", "gates"):
            for n in b.get(f, []):
                if n not in known:
                    e.append(f"job {b['id']}: {f} unknown job {n!r}")
                if n == b["id"]:
                    e.append(f"job {b['id']}: {f} itself")
        for n in (b.get("uses", {}) if v2(board) else {}):
            if n not in b.get("needs", []):
                e.append(f"job {b['id']}: uses names {n!r}, which it doesn't need (uses explains a need)")
    if v2(board):
        for b in jobs:
            missing = [n for n in b.get("needs", []) if n not in b.get("uses", {})]
            if missing:
                e.append(f"job {b['id']}: needs {missing} without uses (a v2 board: say what it uses from each, "
                         f"or drop the need, or make it a gate)")
            if kind(b) == "build" and stored(b) in ("open", "in-progress"):
                for f in ("ticket", "footprint", "est_work_orders"):
                    if not b.get(f):
                        e.append(f"job {b['id']}: an open build job on a v2 board needs {f}")
    if audit_board(board) and not v2(board):
        for b in jobs:
            if kind(b) == "build" and stored(b) in ("open", "in-progress"):
                for f in ("ticket", "footprint", "est_work_orders"):
                    if not b.get(f):
                        e.append(f"job {b['id']}: an open build job on an audit board needs {f} "
                                 f"(the finding's ticket, its module area and an estimate)")
    sup = board.get("superseded", [])
    if not isinstance(sup, list):
        e.append("superseded must be a list")
    else:
        for k, x in enumerate(sup):
            if not (isinstance(x, dict) and isinstance(x.get("id"), str) and isinstance(x.get("by"), list)
                    and all(isinstance(y, str) for y in x["by"])):
                e.append(f"superseded[{k}] must be an object with an id and a list 'by' of job ids")
            else:
                gone = known | {y.get("id") for y in sup if isinstance(y, dict)}
                for y in x["by"]:
                    if y not in gone:
                        e.append(f"superseded[{k}] ({x['id']}): by names unknown job {y!r}")
    log = board.get("log", [])
    if not isinstance(log, list) or not all(isinstance(x, str) for x in log):
        e.append("log must be a list of strings")
    pub = board.get("publish", {})
    if isinstance(pub, dict) and "standalone" in pub and not isinstance(pub["standalone"], bool):
        e.append("publish.standalone must be true or false")
    if e:
        raise SpineError(e)
    graph = {b["id"]: b.get("needs", []) + [g for g in b.get("gates", []) if g not in b.get("needs", [])] for b in jobs}
    mark = {}

    def visit(n, path):
        if mark.get(n) == 1:
            e.append("dependency cycle (needs and gates): " + " -> ".join(path + [n]))
            return
        if mark.get(n) == 2:
            return
        mark[n] = 1
        for m in graph[n]:
            visit(m, path + [n])
        mark[n] = 2

    for n in graph:
        visit(n, [])
    by_id = {b["id"]: b for b in jobs}
    for b in jobs:
        if stored(b) in ("in-progress", "merged", "resolved"):
            for n in b.get("needs", []):
                if stored(by_id[n]) not in DONE:
                    e.append(f"job {b['id']}: is {b['state']} but its need {n} is not merged/resolved")
        if stored(b) in DONE and open_gates(b, by_id):
            e.append(f"job {b['id']}: is {b['state']} but its gate {open_gates(b, by_id)} is not merged/resolved")
    in_j = [b["id"] for b in jobs if stored(b) == "in-progress"]
    if LANE_MODE:
        for lane in LANE_NAMES:
            mine = [b["id"] for b in jobs if stored(b) == "in-progress" and b.get("lane") == lane]
            if len(mine) > 1:
                e.append(f"more than one job in progress on Lane {lane}: {mine} (one per lane)")
            held = [b["id"] for b in jobs if (b.get("reserved") or {}).get("lane") == lane]
            if len(held) > 1:
                e.append(f"Lane {lane} reserves more than one job: {held}")
            want = held[0] if held else (mine[0] if mine else None)
            if (board.get("next") or {}).get(lane) != want:
                e.append(f"next for Lane {lane} must be {want!r} (its reservation, else its job in progress), "
                         f"got {(board.get('next') or {}).get(lane)!r}")
        for b in jobs:
            if stored(b) == "in-progress" and b.get("lane") not in LANE_NAMES:
                e.append(f"job {b['id']}: in progress on a board with lanes but no lane recorded")
        runs = [b["run"] for b in jobs if b.get("run")] + [b["reserved"]["run"] for b in jobs if isinstance(b.get("reserved"), dict) and b["reserved"].get("run")]
        dup = sorted({r for r in runs if runs.count(r) > 1})
        if dup:
            e.append(f"run numbers used twice: {dup} (each J-number once, across lanes)")
    elif len(in_j) > 1:
        e.append(f"more than one job in progress: {in_j} (one at a time)")
    if nxt is not None:
        if nxt not in known:
            e.append(f"next {nxt!r} is not a job")
        else:
            s = shown_state(by_id[nxt], by_id)
            if s not in ("ready", "in-progress"):
                cands = sorted(b["id"] for b in eligible(board))
                e.append(f"next {nxt!r} is {s}; it must be ready or in-progress. eligible: {cands or 'none'}")
    if in_j and not LANE_MODE and nxt != in_j[0]:
        e.append(f"job {in_j[0]} is in progress but next is {nxt!r}; next must be the job being built")
    if e:
        raise SpineError(e)
    sf = (board.get("project") or {}).get("standfirst") or ""
    for m in re.finditer(r"next\W{0,12}job\s+([A-Za-z0-9._-]+)", sf, re.I):
        said = m.group(1).rstrip(".")
        if said in by_id and stored(by_id[said]) == "merged":
            WARNINGS.append(f"the standfirst still names job {said} as next, but it is merged; update it with --standfirst")
    caps = (board.get("project") or {}).get("lane_caps")
    if LANE_MODE and caps:
        for b in board["jobs"]:
            req = machine_req(b)
            if stored(b) not in DONE and req and not any(req <= set(caps.get(l, [])) for l in LANE_NAMES):
                WARNINGS.append(f"job {b['id']} is unrunnable: no lane's machine has {sorted(req)}; add the capability or reshape the job")
    if not v2(board) and not board.get("topped_out"):
        bare = sorted(b["id"] for b in board["jobs"] if stored(b) not in DONE
                      and any(n not in b.get("uses", {}) for n in b.get("needs", [])))
        if bare:
            WARNINGS.append(f"jobs {bare} need others without saying what they use from them (uses); "
                            f"a board cut by /f-schedule v2 requires it")
    for b in board["jobs"]:
        if stored(b) in DONE:
            continue
        if not refs_only(b.get("summary")):
            continue
        WARNINGS.append(f"job {b['id']}: the summary is only plan references ({b['summary']!r}); "
                        f"say in plain words what the job builds: summary {b['id']} --text \"...\"")


# ---------------------------------------------------------------- argument parsing

def parse(args, allowed_values, allowed_flags=()):
    """Return (positional, values, flags). Unknown options are usage errors."""
    pos, vals, flags = [], {}, set()
    i = 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            if a in allowed_flags:
                flags.add(a)
                i += 1
                continue
            if a not in allowed_values:
                raise Usage(f"unknown option {a}")
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                raise Usage(f"{a} needs a value")
            vals[a] = args[i + 1]
            i += 2
        else:
            pos.append(a)
            i += 1
    return pos, vals, flags


def one_job(pos, cmd):
    if len(pos) != 1:
        raise Usage(f"{cmd} takes exactly one job id, got {pos}")
    return pos[0]


def need(vals, name):
    if name not in vals:
        raise Usage(f"{name} is required")
    return vals[name]


# ---------------------------------------------------------------- events

def job(board, bid):
    for b in board["jobs"]:
        if b["id"] == bid:
            return b
    raise Usage(f"no job {bid!r}")


def bump(board, standfirst=None):
    board["version"] += 1
    board["updated"] = datetime.date.today().isoformat()
    if standfirst:
        board["project"]["standfirst"] = standfirst


def after_close(board, bid):
    s = copy.deepcopy(board)
    b = job(s, bid)
    b["state"] = "merged"
    return [x["id"] for x in eligible(s)]


def ev_start(board, args):
    pos, vals, flags = parse(args, ("--run", "--standfirst", "--lane", "--quote", "--builder", "--difficulty"), ("--overlap-ok",))
    bid = one_job(pos, "start")
    b = job(board, bid)
    builder = vals.get("--builder")
    if builder is not None and builder not in BUILDERS:
        raise Usage(f"--builder is a label, {' or '.join(BUILDERS)}, from the repo profile's Builders row "
                    f"(never a model or vendor name: RULES.md), got {builder!r}")
    dif = vals.get("--difficulty")
    if dif is not None and dif not in RATINGS:
        raise Usage(f"--difficulty is the ticket's rating, 1 to 5 (METHOD.md §2 step 3a), got {dif!r}")
    by_id = {x["id"]: x for x in board["jobs"]}
    lane = vals.get("--lane")
    if lanes_on(board):
        if lane not in LANE_NAMES:
            raise Usage("this board has lanes: start needs --lane A or --lane B")
        busy = [x["id"] for x in board["jobs"] if stored(x) == "in-progress" and x.get("lane") == lane]
        if busy:
            raise Usage(f"Lane {lane} already has job {busy[0]} in progress; close or halt it first (one per lane)")
        if "--overlap-ok" in flags and not vals.get("--quote"):
            raise Usage("--overlap-ok needs the owner's own words: --quote \"...\"")
        why = lane_refusal(board, b, lane, "--overlap-ok" in flags)
        if why:
            raise Usage(why)
        res = b.get("reserved") or {}
        run = need(vals, "--run")
        if res and res.get("run") != run:
            raise Usage(f"job {bid} is reserved with {res['run']}; start it with --run {res['run']}")
        if not res and run in runs_used(board):
            raise Usage(f"run {run} is already used on this board; J-numbers are never reused")
        other_res = [x for x in board["jobs"] if (x.get("reserved") or {}).get("lane") == lane and x["id"] != bid]
        if other_res:
            raise Usage(f"Lane {lane} reserved job {other_res[0]['id']}; start that one (or drop the reservation with unreserve)")
    elif lane:
        raise Usage("--lane is for a board with lanes (project.lanes)")
    else:
        busy = [x["id"] for x in board["jobs"] if stored(x) == "in-progress"]
        if busy:
            raise Usage(f"job {busy[0]} is already in progress; close or halt it first (one at a time)")
    if kind(b) == "placeholder":
        raise Usage(f"job {bid} is a placeholder; promote it to a build job with its ticket first (promote {bid} --ticket ... --footprint ... --est n)")
    if kind(b) != "build":
        raise Usage(f"job {bid} is a decision job; it is resolved with 'decided', not built")
    held = [g for g in open_gates(b, by_id) if gate_blocks(g, by_id)]
    if held and all(stored(by_id[n]) in DONE for n in b.get("needs", [])):
        raise Usage(f"job {bid} is held by its gate {held}: one lane can't build it and clear the gate first "
                    f"(a gate on a decision lets it start once that decision can be decided)")
    if shown_state(b, by_id) != "ready":
        raise Usage(f"job {bid} is {shown_state(b, by_id)}; only a ready job can start")
    b["state"], b["run"] = "in-progress", need(vals, "--run")
    if builder:
        prev = b.get("builders") or []
        if prev and prev[-1] != builder:
            b.setdefault("notes", []).append(f"builder swapped {prev[-1]} → {builder} at {b['run']}, after a HALT: "
                                             f"the difficulty check closes as not valid")
        b["builders"] = prev + [builder]
    if dif:
        b["difficulty"] = int(dif)
    b.setdefault("started", datetime.date.today().isoformat())
    if lanes_on(board):
        b["lane"] = lane
        b.pop("reserved", None)
        if "--overlap-ok" in flags:
            b.setdefault("notes", []).append(f"started beside the other lane's overlapping job, on the owner's word: {vals['--quote']}")
        board["next"] = dict(board.get("next") or {}, **{lane: bid})
    else:
        board["next"] = bid
    bump(board, vals.get("--standfirst"))


def ev_close(board, args):
    pos, vals, flags = parse(args, ("--pr", "--merge", "--run", "--next", "--reason", "--note", "--standfirst",
                                    "--work-orders", "--report", "--difficulty"), ("--no-next",))
    bid = one_job(pos, "close")
    b = job(board, bid)
    if stored(b) != "in-progress":
        raise Usage(f"job {bid} is {b['state']}; close expects the job in progress")
    extra = close_extras(b, vals)
    j = vals.get("--run")
    if j is not None and j != b.get("run"):
        raise Usage(f"--run {j} does not match the recorded run {b.get('run')}")
    merge = need(vals, "--merge")
    if not SHA.match(merge):
        raise Usage(f"--merge {merge!r} is not a 7-40 char hex sha")
    gates = open_gates(b, {x["id"]: x for x in board["jobs"]})
    if gates:
        raise Usage(f"job {bid} has an open gate {gates}: it may not land before them "
                    f"(check --land {bid} before asking for the merge)")
    cands = after_close(board, bid)
    nxt = vals.get("--next")
    if nxt and "--no-next" in flags:
        raise Usage("use --next or --no-next, not both")
    if lanes_on(board):
        lane = b.get("lane")
        mine = [x["id"] for x in board["jobs"] if (x.get("reserved") or {}).get("lane") == lane]
        if nxt and nxt not in mine:
            raise Usage(f"in lane mode --next is the job Lane {lane} reserved ({mine[0] if mine else 'none'}: reserve it first, before the next-ticket decision)")
        if nxt is None and "--no-next" not in flags:
            raise Usage(f"choose this lane's reserved job with --next, or --no-next --reason \"...\"")
        if nxt is None and mine:
            raise Usage(f"Lane {lane} reserved {mine[0]}: close with --next {mine[0]}, or unreserve {mine[0]} --lane {lane} first")
        if "--no-next" in flags and not vals.get("--reason"):
            raise Usage("--no-next needs --reason")
        b.update(state="merged", pr=need(vals, "--pr"), merge=merge, **extra)
        b.pop("lane", None)
        if vals.get("--note"):
            b.setdefault("notes", []).append(vals["--note"])
        board["next"] = dict(board.get("next") or {}, **{lane: nxt})
        if nxt is None:
            board.setdefault("log", []).append(f"v{board['version'] + 1}: Lane {lane}: no next chosen: {vals['--reason']}")
        bump(board, vals.get("--standfirst"))
        return
    if nxt is None:
        if cands and "--no-next" not in flags:
            raise Usage(f"jobs {cands} become eligible; choose one with --next, or --no-next --reason \"...\"")
        if "--no-next" in flags and not vals.get("--reason"):
            raise Usage("--no-next needs --reason")
    elif nxt not in cands:
        raise Usage(f"--next {nxt} is not eligible after this close; eligible: {cands or 'none'}")
    b.update(state="merged", pr=need(vals, "--pr"), merge=merge, **extra)
    if vals.get("--note"):
        b.setdefault("notes", []).append(vals["--note"])
    board["next"] = nxt
    if nxt is None and vals.get("--reason"):
        board.setdefault("log", []).append(f"v{board['version'] + 1}: no next chosen: {vals['--reason']}")
    if not vals.get("--standfirst"):
        WARNINGS.append(f"standfirst unchanged: {board['project'].get('standfirst', '')!r}; pass --standfirst if it no longer says where the project stands")
    bump(board, vals.get("--standfirst"))


def close_extras(b, vals):
    """What the dev report knows at the close: work orders taken, its path, the difficulty check, the date."""
    out = {"closed": datetime.date.today().isoformat()}
    wo = vals.get("--work-orders")
    if wo is not None:
        if not re.match(r"^[1-9]\d{0,2}$", wo):
            raise Usage(f"--work-orders is the number of work orders the job took, got {wo!r}")
        out["work_orders"] = int(wo)
    if vals.get("--report") is not None:
        if not is_str(vals["--report"]):
            raise Usage("--report is the dev report's path")
        out["report"] = vals["--report"]
    chk = vals.get("--difficulty")
    if chk is not None and chk not in CHECKS:
        raise Usage(f"--difficulty is the dev report's check, {', '.join(CHECKS)}, got {chk!r}")
    if swapped(b):
        if chk not in (None, "not-valid"):
            raise Usage(f"the builder was swapped during this job ({builder_text(b)}): the check is not-valid")
        chk = "not-valid"
    if chk:
        out["difficulty_check"] = chk
    return out


def ev_halt(board, args):
    pos, vals, _ = parse(args, ("--reason", "--to", "--decision", "--standfirst"))
    bid = one_job(pos, "halt")
    b = job(board, bid)
    if stored(b) != "in-progress":
        raise Usage(f"job {bid} is {b['state']}; halt expects the job in progress")
    to = need(vals, "--to")
    if to not in ("open", "decision"):
        raise Usage("--to must be open or decision")
    b.setdefault("notes", []).append(f"HALTED in {b.get('run')}: {need(vals, '--reason')}")
    b["state"] = to
    if to == "decision":
        b["decision"] = need(vals, "--decision")
    retire(board, b.get("run"), f"job {bid} halted")
    if lanes_on(board):
        lane = b.pop("lane", None)
        for x in board["jobs"]:
            res = x.get("reserved") or {}
            if res.get("lane") == lane:
                x.pop("reserved")
                retire(board, res.get("run"), f"Lane {lane}'s reservation of {x['id']} dropped when {bid} halted")
                x.setdefault("notes", []).append(f"reservation {res.get('run')} for Lane {lane} dropped: {bid} halted")
        board["next"] = dict(board.get("next") or {}, **{lane: None})
    else:
        board["next"] = None
    bump(board, vals.get("--standfirst"))


def ev_decided(board, args):
    pos, vals, _ = parse(args, ("--note", "--standfirst"))
    bid = one_job(pos, "decided")
    b = job(board, bid)
    if stored(b) != "decision":
        raise Usage(f"job {bid} is {b['state']}, not waiting on a decision")
    note = need(vals, "--note")
    if kind(b) == "decision":
        by_id = {x["id"]: x for x in board["jobs"]}
        unmet = [n for n in b.get("needs", []) if stored(by_id[n]) not in DONE]
        if unmet:
            raise Usage(f"decision job {bid} needs {unmet} first (merged or resolved); deciding without them is a re-plan: change its needs and record why")
        gates = open_gates(b, by_id)
        if gates:
            raise Usage(f"decision job {bid} has an open gate {gates}: it may not be decided before them")
        b["state"], b["resolution"] = "resolved", note
    else:
        b["state"] = "open"
        b.setdefault("notes", []).append(f"Decided: {note}")
        b.pop("decision", None)
    bump(board, vals.get("--standfirst"))


def csv(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def parse_uses(s):
    """--uses as a JSON object {"03": "what it uses"}, or "03=what it uses; 04=..." (no ';' inside a reason)."""
    s = (s or "").strip()
    if not s:
        return {}
    if s.startswith("{"):
        try:
            u = json.loads(s)
        except json.JSONDecodeError as ex:
            raise Usage(f"--uses is not valid JSON: {ex}")
        if not isinstance(u, dict):
            raise Usage("--uses must be a JSON object of job id to what it uses")
        return {str(k): str(v) for k, v in u.items()}
    out = {}
    for item in [x for x in s.split(";") if x.strip()]:
        if "=" not in item:
            raise Usage(f"--uses items are job=what it uses, got {item!r}")
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip()
    return out


V2_OPTS = ("--ticket", "--footprint", "--barriers", "--consumes", "--uses", "--gates", "--requires", "--est",
           "--difficulty-planned")


def apply_v2_opts(nb, vals):
    """The v2 fields from add/promote options onto a job."""
    if vals.get("--ticket"):
        nb["ticket"] = vals["--ticket"]
    for f, o in (("footprint", "--footprint"), ("barriers", "--barriers"), ("consumes", "--consumes"),
                 ("gates", "--gates"), ("requires", "--requires")):
        if o in vals:
            nb[f] = csv(vals[o])
    if "--uses" in vals:
        nb["uses"] = parse_uses(vals["--uses"])
    if "--est" in vals:
        try:
            nb["est_work_orders"] = int(vals["--est"])
        except ValueError:
            raise Usage(f"--est must be a whole number of work orders, got {vals['--est']!r}")
    if "--difficulty-planned" in vals:
        if vals["--difficulty-planned"] not in RATINGS:
            raise Usage(f"--difficulty-planned is the ticket's rating, 1 to 5 (METHOD.md §2 step 3a), "
                        f"got {vals['--difficulty-planned']!r}")
        nb["difficulty_planned"] = int(vals["--difficulty-planned"])


def ev_add(board, args):
    pos, vals, flags = parse(args, ("--title", "--needs", "--decision", "--summary", "--standfirst", "--pr", "--merge", "--run") + V2_OPTS,
                             ("--merged", "--placeholder"))
    bid = one_job(pos, "add")
    if not ID.match(bid):
        raise Usage(f"job id {bid!r} must be 1-16 letters/digits/._-")
    if any(b["id"] == bid for b in board["jobs"]):
        raise Usage(f"job {bid} already exists")
    if any(x.get("id") == bid for x in board.get("superseded", [])):
        raise Usage(f"job id {bid} belonged to a split job; ids are never reused")
    needs = csv(vals.get("--needs"))
    dec = vals.get("--decision")
    if dec and "--placeholder" in flags:
        raise Usage("a job is a decision or a placeholder, not both")
    k = "decision" if dec else ("placeholder" if "--placeholder" in flags else "build")
    nb = {"id": bid, "title": need(vals, "--title"), "kind": k,
          "state": "decision" if dec else "open", "needs": needs, "notes": []}
    if dec:
        nb["decision"] = dec
    if vals.get("--summary"):
        nb["summary"] = vals["--summary"]
    apply_v2_opts(nb, vals)
    backfill = [o for o in ("--pr", "--merge", "--run") if o in vals]
    if "--merged" in flags:
        # backfill: a job merged before the board existed (its PR, merge commit and run, from the records)
        if k != "build":
            raise Usage("--merged is for a build job; a decided job is added with --decision, then 'decided'")
        merge = need(vals, "--merge")
        if not SHA.match(merge):
            raise Usage(f"--merge {merge!r} is not a 7-40 char hex sha")
        nb.update(state="merged", pr=need(vals, "--pr"), merge=merge, run=need(vals, "--run"))
    elif backfill:
        raise Usage(f"{', '.join(backfill)} only with --merged (backfilling a merged job)")
    board["jobs"].append(nb)
    bump(board, vals.get("--standfirst"))


def child_id(bid, suf):
    """A child id from a bare suffix ("a") or the full id ("02a"); never the parent's id twice ("0202a")."""
    suf = suf.strip()
    cid = suf if suf.startswith(bid) and len(suf) > len(bid) else bid + suf
    if cid.startswith(bid + bid):
        raise Usage(f"child id {cid!r} repeats the parent id {bid!r}: give a bare suffix (a) or the full id ({bid}a)")
    return cid


def ev_split(board, args):
    pos, vals, flags = parse(args, ("--into", "--active", "--standfirst", "--rewire", "--est", "--ticket"), ("--chain",))
    bid = one_job(pos, "split")
    b = job(board, bid)
    st = stored(b)
    if kind(b) != "build" or st not in ("open", "in-progress"):
        raise Usage(f"only an open or in-progress build job can be split; {bid} is {kind(b)}/{st}")
    if b.get("reserved"):
        raise Usage(f"job {bid} is reserved by Lane {b['reserved']['lane']}: unreserve it first (its J-number is retired)")
    if st == "open" and b.get("run"):
        retire(board, b["run"], f"job {bid} was split")
    parts = []
    for item in need(vals, "--into").split(","):
        if "=" not in item:
            raise Usage(f"--into items are suffix=Title, got {item!r}")
        suf, title = item.split("=", 1)
        cid = child_id(bid, suf)
        if not ID.match(cid) or any(x["id"] == cid for x in board["jobs"]):
            raise Usage(f"child id {cid!r} is invalid or exists")
        parts.append((cid, title.strip()))
    if len(parts) < 2:
        raise Usage("--into needs at least two children")
    active = vals.get("--active")
    if active:
        active = child_id(bid, active)[len(bid):]
    if st == "in-progress":
        if not active or bid + active not in [p[0] for p in parts]:
            raise Usage("splitting the job in progress needs --active <suffix> naming the child the run continues on")
    elif active:
        raise Usage("--active only applies when splitting the job in progress")
    idx = board["jobs"].index(b)
    child_ids = [p[0] for p in parts]

    def per_child(opt):
        """'a=3,b=4' (a suffix or the full child id) into {child id: value}."""
        out = {}
        for item in csv(vals.get(opt)):
            if "=" not in item:
                raise Usage(f"{opt} items are child=value, got {item!r}")
            c, v = (s.strip() for s in item.split("=", 1))
            cid = child_id(bid, c)
            if cid not in child_ids:
                raise Usage(f"{opt} names {c!r}, not one of the children {child_ids}")
            out[cid] = v
        return out

    ests, tickets = per_child("--est"), per_child("--ticket")
    if v2(board):
        missing = [c for c in child_ids if c not in ests]
        if missing:
            raise Usage(f"on a v2 board each child needs its estimate: --est \"{','.join(c + '=<n>' for c in child_ids)}\" (missing {missing})")
    if v2(board):
        missing = [c for c in child_ids if c not in tickets]
        if missing:
            raise Usage(f"on a v2 board each child needs its own ticket: --ticket \"{','.join(c + '=<path>' for c in child_ids)}\" (missing {missing})")
    children = []
    for k, (cid, title) in enumerate(parts):
        needs = list(b.get("needs", []))
        uses = {n: t for n, t in b.get("uses", {}).items() if n in needs}
        if "--chain" in flags and k > 0:
            needs = [parts[k - 1][0]]
            uses = {parts[k - 1][0]: f"{parts[k - 1][0]}: split from {bid}"}
        c = {"id": cid, "title": title, "kind": "build", "state": "open", "needs": needs,
             "notes": [f"split from {bid}"]}
        if uses:
            c["uses"] = uses
        for f in ("footprint", "barriers", "gates", "requires", "consumes"):
            if b.get(f):
                c[f] = list(b[f])
        if b.get("ticket") or cid in tickets:
            c["ticket"] = tickets.get(cid, b.get("ticket"))
            if cid not in tickets:
                WARNINGS.append(f"child {cid} keeps the parent's ticket {b.get('ticket')}; write its own and move its VPs across")
        if cid in ests:
            try:
                c["est_work_orders"] = int(ests[cid])
            except ValueError:
                raise Usage(f"--est {cid}={ests[cid]!r} is not a whole number")
        if st == "in-progress" and cid == bid + active:
            c["state"], c["run"] = "in-progress", b["run"]
            if b.get("lane"):
                c["lane"] = b["lane"]
        children.append(c)
    tail = [children[-1]["id"]] if "--chain" in flags else [c["id"] for c in children]
    dependents = {x["id"] for x in board["jobs"] if bid in x.get("needs", [])}
    gated = {x["id"] for x in board["jobs"] if bid in x.get("gates", [])}
    nameable = dependents | gated
    rewire = {}
    for item in [s for s in vals.get("--rewire", "").split(",") if s.strip()]:
        if "=" not in item:
            raise Usage(f"--rewire items are dependent=child[+child], got {item!r}")
        dep, kids = (s.strip() for s in item.split("=", 1))
        if dep not in nameable:
            raise Usage(f"--rewire names {dep!r}, which doesn't need {bid} or land after it; dependents: {sorted(nameable) or 'none'}")
        ids = [child_id(bid, k) for k in kids.split("+") if k.strip()]
        if not ids or any(i not in [p[0] for p in parts] for i in ids):
            raise Usage(f"--rewire {dep}={kids}: each must be one of the children {[p[0] for p in parts]}")
        rewire[dep] = ids
    if v2(board):
        unnamed = sorted(dependents - set(rewire))
        if unnamed:
            raise Usage(f"on a v2 board name the child each dependent uses: --rewire \"{','.join(d + '=<child>' for d in unnamed)}\"")
    for x in board["jobs"]:
        if x["id"] in dependents:
            to = rewire.get(x["id"], tail)
            x["needs"] = [n for n in x["needs"] if n != bid] + [t for t in to if t not in x["needs"]]
            if bid in x.get("uses", {}):
                why = x["uses"].pop(bid)
                for t in to:
                    x["uses"].setdefault(t, why)
            if x["id"] in rewire:
                x.setdefault("notes", []).append(f"needs {', '.join(to)} after {bid} was split (what it uses)")
        if x["id"] in gated:
            to = rewire.get(x["id"], child_ids)
            x["gates"] = [g for g in x["gates"] if g != bid] + [c for c in to if c not in x["gates"]]
    board["jobs"][idx:idx + 1] = children
    board.setdefault("superseded", []).append({"id": bid, "title": b["title"], "by": [c["id"] for c in children],
                                               "at_version": board["version"] + 1})
    if isinstance(board.get("next"), dict):
        board["next"] = {k: (bid + active if active else None) if v == bid else v for k, v in board["next"].items()}
    elif board.get("next") == bid:
        board["next"] = bid + active if active else None
    bump(board, vals.get("--standfirst"))


def ev_covered(board, args):
    """An open build job made redundant by another job: it leaves the board, on the owner's quoted word."""
    pos, vals, _ = parse(args, ("--by", "--quote", "--standfirst"))
    bid = one_job(pos, "covered")
    b = job(board, bid)
    if kind(b) not in ("build", "placeholder") or stored(b) not in ("open", "decision"):
        raise Usage(f"only an open build job or a placeholder can be marked covered; {bid} is {kind(b)}/{stored(b)}")
    if b.get("reserved"):
        raise Usage(f"job {bid} is reserved by Lane {b['reserved']['lane']}: unreserve it first")
    retire(board, b.get("run"), f"job {bid} was covered")
    by = need(vals, "--by")
    if by == bid:
        raise Usage("a job can't be covered by itself")
    job(board, by)
    quote = need(vals, "--quote")
    for x in board["jobs"]:
        if bid in x.get("needs", []):
            x["needs"] = [n for n in x["needs"] if n != bid] + ([by] if by not in x["needs"] and by != x["id"] else [])
        if bid in x.get("uses", {}):
            why = x["uses"].pop(bid)
            if by in x["needs"] and by not in x["uses"]:
                x["uses"][by] = f"covered by {by}: {why}"
        if bid in x.get("gates", []):
            x["gates"] = [g for g in x["gates"] if g != bid] + ([by] if by not in x["gates"] and by != x["id"] else [])
    board["jobs"].remove(b)
    board.setdefault("superseded", []).append({"id": bid, "title": b["title"], "by": [by],
                                               "at_version": board["version"] + 1, "reason": f"covered by {by}: {quote}"})
    if isinstance(board.get("next"), dict):
        board["next"] = {k: (None if v == bid else v) for k, v in board["next"].items()}
    elif board.get("next") == bid:
        board["next"] = None
    bump(board, vals.get("--standfirst"))


def ev_topout(board, args):
    """The board's head is reached: freeze it. Jobs not merged or resolved are carried over to the next head."""
    pos, vals, _ = parse(args, ("--report", "--quote", "--head", "--standfirst"))
    if pos:
        raise Usage(f"unexpected arguments {pos}")
    report = need(vals, "--report")
    by_id = {b["id"]: b for b in board["jobs"]}
    busy = [b["id"] for b in board["jobs"] if stored(b) == "in-progress"]
    if busy:
        raise Usage(f"job {busy[0]} is in progress; close it first if it merged (close {busy[0]} --pr ... --merge <sha>, with --no-next --reason \"topping out\" when jobs are still ready), or halt it if it did not")
    carried = [b["id"] for b in board["jobs"] if stored(b) not in DONE]
    if carried and not vals.get("--quote"):
        raise Usage(f"jobs {carried} are not merged or resolved (ready, blocked or waiting on a decision); topping out with them carried over is the owner's call: pass the owner's own words with --quote (never a goal's)")
    merged = sum(1 for b in board["jobs"] if stored(b) in DONE)
    today = datetime.date.today().isoformat()
    head = vals.get("--head", "yes" if not carried else None)
    if head not in ("yes", "partly", "no"):
        raise Usage("--head must be yes, partly or no (whether the head's test passes); it is required when jobs are carried over")
    for b in board["jobs"]:
        b.pop("reserved", None)
    board["topped_out"] = {"date": today, "version": board["version"] + 1, "report": report, "carried": carried, "head_reached": head}
    if vals.get("--quote"):
        board["topped_out"]["owner"] = vals["--quote"]
    board["next"] = {"A": None, "B": None} if lanes_on(board) else None
    jobs_done = f"{merged} job{'' if merged == 1 else 's'} done"
    board.setdefault("log", []).append(f"v{board['version'] + 1}: topped out ({jobs_done}, {len(carried)} carried over: {', '.join(carried) or 'none'}); report {report}")
    bump(board, vals.get("--standfirst") or f"Topped out on {today}: {jobs_done}, {len(carried)} carried over to the next head.")


def ev_summary(board, args):
    pos, vals, _ = parse(args, ("--text",))
    b = job(board, one_job(pos, "summary"))
    text = need(vals, "--text").strip()
    if not text:
        raise Usage("--text must say what the job builds")
    b["summary"] = text
    bump(board, None)


def ev_pr(board, args):
    pos, vals, _ = parse(args, ("--pr",))
    b = job(board, one_job(pos, "pr"))
    if kind(b) != "build" or stored(b) != "in-progress":
        raise Usage(f"pr is for a build job in progress; {b['id']} is {kind(b)}/{stored(b)}")
    pr = need(vals, "--pr").strip()
    if not re.search(r"\d", pr):
        raise Usage(f"--pr is the pull request's number (\"#22\"), got {pr!r}")
    b["pr"] = pr
    bump(board, None)


def ev_later(board, args):
    """An open job the owner put off. It stays on the board, isn't offered as next, and the page doesn't call it stuck."""
    pos, vals, flags = parse(args, ("--why",), ("--clear",))
    b = job(board, one_job(pos, "later"))
    if "--clear" in flags:
        if "--why" in vals:
            raise Usage("later takes --why or --clear, not both")
        if not b.pop("later", None):
            raise Usage(f"job {b['id']} isn't put off")
    else:
        if stored(b) != "open":
            raise Usage(f"later is for an open job; {b['id']} is {stored(b)}")
        if b.get("reserved"):
            raise Usage(f"job {b['id']} is reserved by Lane {b['reserved']['lane']}: unreserve it first")
        if b["id"] in next_ids(board):
            raise Usage(f"job {b['id']} is the next job: choose another with set-next first")
        why = need(vals, "--why").strip()
        if not why:
            raise Usage("--why says until when, or the owner's words")
        b["later"] = why
    bump(board, None)


def ev_promote(board, args):
    """A placeholder becomes a build job, with its ticket, footprint and estimate (at a re-cut point)."""
    pos, vals, _ = parse(args, ("--title", "--summary", "--standfirst") + V2_OPTS)
    bid = one_job(pos, "promote")
    b = job(board, bid)
    if kind(b) != "placeholder":
        raise Usage(f"job {bid} is a {kind(b)} job; only a placeholder is promoted")
    for o in ("--ticket", "--footprint", "--est"):
        need(vals, o)
    b["kind"] = "build"
    if vals.get("--title"):
        b["title"] = vals["--title"]
    if vals.get("--summary"):
        b["summary"] = vals["--summary"]
    apply_v2_opts(b, vals)
    b.setdefault("notes", []).append(f"promoted from a placeholder at v{board['version'] + 1}")
    bump(board, vals.get("--standfirst"))


def ev_footprint_check(board, args):
    """At /f-signoff Step 3.2b: the landed diff against the declared footprint (files missed, folders unused)."""
    pos, vals, _ = parse(args, ("--missed", "--unused"))
    bid = one_job(pos, "footprint-check")
    b = job(board, bid)
    if stored(b) not in ("in-progress", "merged"):   # /f-signoff runs it after the merge, before the board's close
        raise Usage(f"job {bid} is {b['state']}; the footprint check records a landed job's real diff")
    b["footprint_check"] = {"missed": sorted({norm_path(x) for x in csv(vals.get("--missed"))}),
                            "unused": sorted({norm_dir(x) for x in csv(vals.get("--unused"))})}
    bump(board, None)


def ev_reserve(board, args):
    """Lane mode, the end game: take the lane's next job and its J-number before anything carries them."""
    pos, vals, _ = parse(args, ("--run", "--lane", "--standfirst"))
    bid = one_job(pos, "reserve")
    if not lanes_on(board):
        raise Usage("reserve is for a board with lanes (project.lanes); with one lane, close --next chooses")
    lane = vals.get("--lane")
    if lane not in LANE_NAMES:
        raise Usage("reserve needs --lane A or --lane B")
    b = job(board, bid)
    if kind(b) != "build" or stored(b) != "open":
        raise Usage(f"only an open build job can be reserved; {bid} is {kind(b)}/{stored(b)}")
    if b.get("reserved"):
        raise Usage(f"job {bid} is already reserved by Lane {b['reserved']['lane']}")
    if [x for x in board["jobs"] if (x.get("reserved") or {}).get("lane") == lane]:
        raise Usage(f"Lane {lane} already holds a reservation; one per lane")
    run = need(vals, "--run")
    if run in runs_used(board):
        raise Usage(f"run {run} is already used on this board; J-numbers are never reused")
    mine = [x["id"] for x in board["jobs"] if stored(x) == "in-progress" and x.get("lane") == lane]
    ok = [x["id"] for x in eligible(board)] + (after_close(board, mine[0]) if mine else [])
    if bid not in ok:
        raise Usage(f"job {bid} is not eligible for Lane {lane} (now or after its job in progress closes); eligible: {sorted(set(ok)) or 'none'}")
    why = lane_refusal(board, b, lane)
    if why:
        raise Usage(why)
    b["reserved"] = {"lane": lane, "run": run}
    board["next"] = dict(board.get("next") or {}, **{lane: bid})
    bump(board, vals.get("--standfirst"))


def ev_unreserve(board, args):
    pos, vals, _ = parse(args, ("--reason", "--lane"))
    b = job(board, one_job(pos, "unreserve"))
    res = b.get("reserved")
    if not res:
        raise Usage(f"job {b['id']} is not reserved")
    if vals.get("--lane") != res["lane"]:
        raise Usage(f"job {b['id']} is reserved by Lane {res['lane']}: only that lane drops it (--lane {res['lane']})")
    b.pop("reserved")
    retire(board, res["run"], f"Lane {res['lane']}'s reservation of {b['id']} dropped")
    b.setdefault("notes", []).append(f"reservation {res['run']} for Lane {res['lane']} dropped: {need(vals, '--reason')}")
    mine = [x["id"] for x in board["jobs"] if stored(x) == "in-progress" and x.get("lane") == res["lane"]]
    board["next"] = dict(board.get("next") or {}, **{res["lane"]: mine[0] if mine else None})
    bump(board, None)


def ev_requires(board, args):
    """A need found at scoping (before work order 2): the machine the job needs."""
    pos, vals, _ = parse(args, ("--set",))
    b = job(board, one_job(pos, "requires"))
    if kind(b) != "build" or stored(b) not in ("open", "in-progress"):
        raise Usage(f"requires --set is for an open or in-progress build job; {b['id']} is {kind(b)}/{stored(b)}")
    b["requires"] = csv(need(vals, "--set"))
    res = b.get("reserved") or {}
    if res:
        caps = lane_caps(board, res["lane"])
        if caps is not None and not machine_req(b) <= caps:
            raise Usage(f"job {b['id']} is reserved by Lane {res['lane']}, whose machine lacks {sorted(machine_req(b) - caps)}: "
                        f"unreserve it (--lane {res['lane']}) and let the other lane take it")
    b.setdefault("notes", []).append(f"requires set to {', '.join(b['requires']) or 'any machine'} at v{board['version'] + 1}")
    bump(board, None)


def ev_rate(board, args):
    """The planned rating of an open build job, from its ticket (a board cut before ratings, a split child, a re-cut)."""
    pos, vals, _ = parse(args, ("--difficulty",))
    b = job(board, one_job(pos, "rate"))
    if kind(b) != "build" or stored(b) != "open":
        raise Usage(f"rate is for an open build job (the rating at the opener goes on start --difficulty); "
                    f"{b['id']} is {kind(b)}/{stored(b)}")
    dif = need(vals, "--difficulty")
    if dif not in RATINGS:
        raise Usage(f"--difficulty is the ticket's rating, 1 to 5 (METHOD.md §2 step 3a), got {dif!r}")
    old = b.get("difficulty_planned")
    b["difficulty_planned"] = int(dif)
    b.setdefault("notes", []).append(f"planned difficulty {f'{old} → ' if old else ''}{dif} at v{board['version'] + 1}")
    bump(board, None)


def ev_commission(board, args):
    """Point the board at the commission that holds it (Superintendent-Playbook.md, the first hour), or clear it."""
    pos, vals, flags = parse(args, ("--path",), ("--clear",))
    if pos:
        raise Usage("commission takes no job")
    if "--clear" in flags:
        if "--path" in vals:
            raise Usage("commission takes --path or --clear, not both")
        board["project"].pop("commission", None)
    else:
        path = need(vals, "--path").strip().replace("\\", "/")
        if path.startswith("/") or re.match(r"^[A-Za-z]:", path):
            raise Usage(f"--path is relative to BOARD.json (it is committed with the board), got {path!r}")
        if not path.endswith(".json"):
            raise Usage(f"--path is the commission's COMMISSION.json, relative to BOARD.json, got {path!r}")
        board["project"]["commission"] = path
    bump(board, None)


def ev_serves(board, args):
    """The commission's goals a job moves, shown on its card and its row."""
    pos, vals, _ = parse(args, ("--goals",))
    b = job(board, one_job(pos, "serves"))
    raw = need(vals, "--goals").strip()
    if raw == "none":
        b.pop("serves", None)
    else:
        try:
            ids = [int(x) for x in raw.split(",") if x.strip()]
        except ValueError:
            raise Usage(f"--goals takes goal numbers (1,2) or none, got {raw!r}")
        if not ids or any(i < 1 for i in ids):
            raise Usage(f"--goals takes goal numbers from 1 (1,2) or none, got {raw!r}")
        b["serves"] = sorted(set(ids))
    bump(board, None)


def ev_ask(board, args):
    """An open build job that waits on the owner before it starts: a change of plan elsewhere may have
    made its ticket stale (METHOD.md §10, the ripple check). 'decided' or 'covered' settles it."""
    pos, vals, _ = parse(args, ("--decision", "--from", "--standfirst"))
    b = job(board, one_job(pos, "ask"))
    if kind(b) != "build" or stored(b) != "open":
        raise Usage(f"ask is for an open build job (one in progress halts with --to decision); "
                    f"{b['id']} is {kind(b)}/{stored(b)}")
    if b.get("reserved"):
        raise Usage(f"job {b['id']} is reserved by Lane {b['reserved']['lane']}: unreserve it first")
    src = vals.get("--from")
    if src is not None:
        if src == b["id"]:
            raise Usage("--from is the other job whose change of plan raised the question")
        job(board, src)
    b["state"], b["decision"] = "decision", need(vals, "--decision")
    b.setdefault("notes", []).append(f"asked at v{board['version'] + 1}{f' after job {src} changed the plan' if src else ''}: "
                                     f"{b['decision']}")
    bump(board, vals.get("--standfirst"))


def ev_footprint(board, args):
    """Gate 1 in lane mode: the plan in force widens the job's footprint, by folder."""
    pos, vals, _ = parse(args, ("--set",))
    b = job(board, one_job(pos, "footprint"))
    if kind(b) != "build" or stored(b) not in ("open", "in-progress"):
        raise Usage(f"footprint --set is for an open or in-progress build job; {b['id']} is {kind(b)}/{stored(b)}")
    new = csv(need(vals, "--set"))
    dropped = {norm_dir(x) for x in b.get("footprint", [])} - {norm_dir(x) for x in new}
    if dropped:
        raise Usage(f"footprint --set widens a footprint; it would drop {sorted(dropped)}")
    old = b.get("footprint")
    b["footprint"] = new
    held_by = b.get("lane") or (b.get("reserved") or {}).get("lane")
    if lanes_on(board) and held_by:
        noise = ((board["project"].get("cut") or {}).get("noise", []))
        for x in lane_holds(board, other_lane(held_by)):
            why = clash(b, x, noise)
            if why:
                b["footprint"] = old
                raise Usage(f"the wider footprint reaches into Lane {other_lane(held_by)}'s job {x['id']} ({why}): re-plan, or halt and wait")
    bump(board, None)


def ev_set_next(board, args):
    if lanes_on(board):
        raise Usage("in lane mode each lane's next is its reservation: use reserve")
    pos, vals, _ = parse(args, ("--standfirst",))
    board["next"] = one_job(pos, "set-next")
    bump(board, vals.get("--standfirst"))


EVENTS = {"start": ev_start, "close": ev_close, "halt": ev_halt, "decided": ev_decided,
          "add": ev_add, "split": ev_split, "covered": ev_covered, "set-next": ev_set_next, "summary": ev_summary, "pr": ev_pr, "later": ev_later, "topout": ev_topout,
          "promote": ev_promote, "footprint-check": ev_footprint_check, "reserve": ev_reserve, "unreserve": ev_unreserve,
          "requires": ev_requires, "footprint": ev_footprint, "rate": ev_rate, "ask": ev_ask,
          "commission": ev_commission, "serves": ev_serves}


# ---------------------------------------------------------------- width and accuracy (read-only)

def norm_path(p):
    """A repo-relative path in one canonical form: forward slashes, no './', no trailing slash."""
    q = posixpath.normpath(p.strip().replace("\\", "/"))
    return "" if q == "." else q


def norm_dir(p):
    return norm_path(p).rstrip("/") + "/"


def clash(a, b, noise):
    """Why two jobs may not run side by side, or None. A job with no footprint never pairs."""
    if not a.get("footprint") or not b.get("footprint"):
        return "no footprint declared"
    nz = {norm_dir(x) for x in noise}
    fa = [norm_dir(x) for x in a["footprint"] if norm_dir(x) not in nz]
    fb = [norm_dir(x) for x in b["footprint"] if norm_dir(x) not in nz]
    for x in fa:
        for y in fb:
            if x.startswith(y) or y.startswith(x):
                return (x if len(x) >= len(y) else y).rstrip("/")
    shared = sorted(set(a.get("barriers", [])) & set(b.get("barriers", [])))
    return f"barrier {shared[0]}" if shared else None


def width_report(board, lanes=2):
    by_id = {b["id"]: b for b in board["jobs"]}
    cut = board["project"].get("cut") or {}
    noise, reproof, cap = cut.get("noise", []), cut.get("reproof", 2), cut.get("max_work_orders", 9)
    notes = []
    todo = [b for b in board["jobs"] if stored(b) not in DONE]
    dur, guessed = {}, []
    for b in todo:
        if kind(b) == "decision":
            dur[b["id"]] = 0
        elif b.get("est_work_orders"):
            dur[b["id"]] = b["est_work_orders"]
        else:
            dur[b["id"]] = cap if kind(b) == "placeholder" else 1
            guessed.append(b["id"])
    if guessed:
        notes.append(f"no estimate: {', '.join(guessed)} (placeholders count as the cap, {cap}; build jobs as 1)")
    ids = [b["id"] for b in todo]
    pre = {i: [n for n in by_id[i].get("needs", []) if n in dur] for i in ids}
    gat = {i: [g for g in by_id[i].get("gates", []) if g in dur] for i in ids}
    after = {i: [j for j in ids if i in pre[j]] for i in ids}
    gated_by = {i: [j for j in ids if i in gat[j]] for i in ids}
    memo, ef = {}, {}

    def chain(i):
        """Work from i's start to the end: a needs-successor adds its work; a job gated on i only has to finish
        after i, so it adds what is left of its chain after its own work."""
        if i not in memo:
            memo[i] = dur[i] + max([chain(j) for j in after[i]] + [chain(j) - dur[j] for j in gated_by[i]], default=0)
        return memo[i]

    def finish(i):
        """Earliest finish with unlimited lanes: its needs' finish plus its work, and not before its gates."""
        if i not in ef:
            ef[i] = max([max((finish(n) for n in pre[i]), default=0) + dur[i]] + [finish(g) for g in gat[i]])
        return ef[i]

    total = sum(dur.values())
    longest = max((finish(i) for i in ids), default=0)
    build = [i for i in ids if kind(by_id[i]) != "decision"]
    # waves: depth by needs among the work left
    depth = {}

    def level(i):
        if i not in depth:
            depth[i] = 1 + max((level(n) for n in pre[i]), default=0)
        return depth[i]

    waves = {}
    for i in build:
        waves.setdefault(level(i), []).append(i)
    # one pass of list scheduling on two lanes: longest remaining chain first, ties by id
    done_at, running, t = {}, [], 0          # running: [job id, time its work ends]
    left = set(ids)
    while True:
        settled = True
        while settled:                        # decisions take no lane: decided once their needs and gates are done
            settled = False
            for i in sorted(left):
                if kind(by_id[i]) == "decision" and all(done_at.get(n, t + 1) <= t for n in pre[i] + gat[i]):
                    done_at[i] = t
                    left.discard(i)
                    settled = True
            for r in list(running):   # and any job whose work is done and whose gates have now landed
                if r[1] <= t and all(done_at.get(g, t + 1) <= t for g in gat[r[0]]):
                    done_at[r[0]] = t
                    running.remove(r)
                    settled = True
        started = True
        while started and len(running) < lanes:
            started = False
            busy = [r[0] for r in running]
            ready = sorted((i for i in left if kind(by_id[i]) != "decision"
                            and all(done_at.get(n, t + 1) <= t for n in pre[i])
                            and all(g in done_at or g in busy for g in gat[i])      # never wait on a gate not yet started
                            and not any(clash(by_id[i], by_id[r], noise) for r in busy)),
                           key=lambda i: (-chain(i), i))
            if ready:
                i = ready[0]
                running.append([i, t + dur[i] + (reproof if busy else 0)])  # started beside another job: it may land second
                left.discard(i)
                started = True
        if not running:
            if left:
                notes.append(f"the schedule can't place {sorted(left)} (a gate or a decision nothing clears)")
            break
        # a job lands when its work is done and its gates have landed; it holds its lane until then
        ends = [max([r[1]] + [done_at[g] for g in gat[r[0]] if g in done_at]) if all(g in done_at for g in gat[r[0]]) else None
                for r in running]
        if all(x is None for x in ends):
            notes.append(f"the schedule can't land {sorted(r[0] for r in running)} (gates wait on each other)")
            break
        t = min(x for x in ends if x is not None)
        for r, x in list(zip(running, ends)):
            if x is not None and x <= t:
                done_at[r[0]] = t
                running.remove(r)
    est = max(done_at.values(), default=0)
    estimate = round(total / est, 2) if est else 1.0
    ceiling = round(min(lanes, total / longest), 2) if longest else 1.0
    # pairs that could run now
    now = [b for b in todo if shown_state(b, by_id) in ("ready", "in-progress")]
    pairs, apart = [], []
    for k, a in enumerate(now):
        for c in now[k + 1:]:
            why = clash(a, c, noise)
            (apart if why else pairs).append(f"{a['id']}+{c['id']}" + (f" ({why})" if why else ""))
    warns = []
    for i in build:
        b = by_id[i]
        if not pre[i] and not after[i] and len(build) > 3:
            warns.append(f"{i} waits on nothing and nothing left needs it (fine for a sweep job; otherwise check its edges)")
        if not b.get("needs") and len(b.get("consumes", [])) >= 3:
            warns.append(f"{i} needs nothing but reads {len(b['consumes'])} interfaces")
        e = b.get("est_work_orders")
        if e and e > cap:
            warns.append(f"{i} is estimated at {e} work orders, over the cap of {cap}: split it")
        elif e and e < 3 and kind(b) == "build":
            warns.append(f"{i} is estimated at {e}: consider merging it into a neighbour")
    lines = [f"build jobs {len(build)} · estimated work orders {total} · longest chain {longest} work orders",
             "waves: " + " | ".join(str(len(waves[w])) for w in sorted(waves)) if waves else "waves: none (nothing left to build)",
             f"two lanes: {estimate}x by a longest-chain-first schedule (estimate, re-proof {reproof} per second lander) "
             f"· ceiling {ceiling}x (work over longest chain)",
             "pairs now: " + (", ".join(pairs) or "none") + " · held apart: " + (", ".join(apart) or "none")]
    if estimate < 1.5:
        lines.append("under 1.5x: look at the longest chain for an interface-first re-cut before writing the board; "
                     "a board that is truly sequential is fine with one lane")
    lines.append("warnings: " + ("; ".join(warns) if warns else "none"))
    caps = board["project"].get("lane_caps") if lanes_on(board) else None
    if caps:
        only, none = {}, []
        for i in build:
            req = machine_req(by_id[i])
            can = [l for l in LANE_NAMES if req <= set(caps.get(l, []))]
            if not can:
                none.append(i)
            elif len(can) == 1:
                only.setdefault(can[0], []).append(i)
        parts = [f"{len(v)} of {len(build)} jobs need Lane {k}" for k, v in sorted(only.items())]
        lines.insert(len(lines) - 1,
                     "one lane only: " + ("; ".join(parts) or "none") + " · unrunnable: " + (", ".join(none) or "none"))
    lines += [f"note: {n}" for n in notes]
    return lines


def accuracy_report(board):
    checked = [b for b in board["jobs"] if isinstance(b.get("footprint_check"), dict)]
    if not checked:
        return ["no footprint checks recorded yet (footprint-check <job> --missed ... --unused ... at /f-signoff)"]
    declared = sum(len({norm_dir(x) for x in b.get("footprint", [])}) for b in checked)
    unused = sum(len(b["footprint_check"].get("unused", [])) for b in checked)
    missed = sum(len(b["footprint_check"].get("missed", [])) for b in checked)
    clean = [b["id"] for b in checked if not b["footprint_check"].get("missed")]
    out = [f"jobs checked {len(checked)} · held to their footprint {len(clean)} of {len(checked)}",
           f"declared folders {declared} · used {declared - unused} · over-claimed {unused}",
           f"files outside the footprint {missed}"]
    for b in checked:
        m = b["footprint_check"].get("missed", [])
        if m:
            out.append(f"  {b['id']}: missed {', '.join(m)}")
    return out


# ---------------------------------------------------------------- render

def esc(s):
    return html.escape(str(s), quote=True)


def wrap(text, width=20, lines=2):
    """Words into lines of at most `width` characters. Only a rib's name on the drawing is held to `lines`
    (and then ends in "…"): its full name is on the job's card and in the job list."""
    out, cur = [], ""
    for w in str(text).split():
        while len(w) > width:
            if cur:
                out.append(cur)
                cur = ""
            out.append(w[:width - 1] + "-")
            w = w[width - 1:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: width - 1].rstrip("-").rstrip() + "…"
    return out or [""]


RANK = {"in-progress": 0, "ready": 1, "decision": 2, "blocked": 3, "merged": 4, "resolved": 4}


def fishbone(board, by_id):
    """The drawing as the page first draws it (its script redraws it to fit the screen): the spine runs left to
    right into an arrow; ribs alternate above and below, each with its number and its name in plain sight."""
    jobs, nset = board["jobs"], next_ids(board)
    nxt = min(nset) if nset else None
    SPINE, GAP, X0, RISE, RUN = 300, 150, 170, 190, 120
    n = len(jobs)
    slot = 0 if (nxt or board.get("topped_out")) else 1   # a dashed "next: not chosen" slot when nothing is next (never on a topped-out board)
    end_x = X0 + (n - 1 + slot) * GAP + GAP / 2 + 60
    HW, HH = 112, 84   # the head closes the drawing: the spine's arrow runs into it
    W, H = int(end_x + 22 + HW + 24), 600
    done = sum(1 for b in jobs if shown_state(b, by_id) in DONE)
    p = [f'<svg class="fish" id="fish" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" '
         f'aria-label="Fishbone: {n} jobs toward the head">',
         f'<line class="spine" x1="40" y1="{SPINE}" x2="{end_x:.0f}" y2="{SPINE}"/>',
         f'<path class="spinehead" d="M{end_x - 2:.0f},{SPINE - 11} L{end_x + 14:.0f},{SPINE} L{end_x - 2:.0f},{SPINE + 11} Z"/>',
         f'<g class="head"><title>The head: {esc(board["project"]["head"]["outcome"])}</title>'
         f'<rect class="headbox" x="{end_x + 14:.0f}" y="{SPINE - HH / 2:.0f}" width="{HW}" height="{HH}"/>'
         f'<path class="headhaz" d="M{end_x + 15:.0f},{SPINE - HH / 2 + 5:.0f} H{end_x + 13 + HW:.0f}"/>'
         f'<text class="headt{" sm" if board.get("topped_out") else ""}" x="{end_x + 14 + HW / 2:.0f}" y="{SPINE + 10}" text-anchor="middle">'
         f'{"TOPPED OUT" if board.get("topped_out") else "THE HEAD"}</text>'
         f'<text class="headn" x="{end_x + 14 + HW / 2:.0f}" y="{SPINE + 29}" text-anchor="middle">{done} of {n} done</text></g>']
    for i, b in enumerate(jobs):
        up = i % 2 == 0
        d = -1 if up else 1
        bx = X0 + i * GAP + (0 if up else GAP / 2)
        tx, ty = bx - RUN, SPINE + d * RISE
        st = shown_state(b, by_id)
        cls = st + (" next" if b["id"] in nset else "")
        isnext = b["id"] in nset
        p.append(f'<g class="rib {cls}" data-i="{i}" aria-label="{esc(b["id"])} {esc(b["title"])}, {"next, " if isnext else ""}{esc(LABEL[st])}">'
                 f'<title>{esc(b["id"])} · {esc(b["title"])}</title>')
        p.append(f'<line class="tick" x1="{bx:.0f}" y1="{SPINE - 7}" x2="{bx:.0f}" y2="{SPINE + 7}"/>')
        if isnext:
            p.append(f'<path class="ribcase" d="M{bx:.0f},{SPINE} L{tx:.0f},{ty}"/>')
        p.append(f'<path class="ribl" d="M{bx:.0f},{SPINE} L{tx:.0f},{ty}"/>')
        for k, _ in enumerate(b.get("twigs", [])[:3]):
            f = (k + 1) / 4
            px, py = bx - RUN * f, SPINE + d * RISE * f
            p.append(f'<line class="twl" x1="{px:.0f}" y1="{py:.0f}" x2="{px + 14:.0f}" y2="{py:.0f}"/>')
        cy = ty - 22 if up else ty + 2
        # the number plate: a done job carries a tick, the job in hand says so
        plate = b["id"] + (" · held" if held_now(b, st) else " · now" if st == "in-progress" else " · decide" if st == "decision" else " · next" if isnext else " ✓" if st in DONE else "")
        cw = max(36, 9 * len(plate) + 14)
        p.append(f'<rect class="chip" x="{tx - cw / 2:.0f}" y="{cy}" width="{cw}" height="22"/>')
        p.append(f'<text class="chipt" x="{tx:.0f}" y="{cy + 15.5}" text-anchor="middle">{esc(plate)}</text>')
        if st not in DONE and rib_icons(b):
            # the need icons hang off the plate's spine side, left of the rib's line (as the script draws them)
            p.append(f'<text class="ribtags" x="{tx - 6:.0f}" y="{ty + 18 if up else ty - 3}" text-anchor="end">{esc(rib_icons(b))}</text>')
        names = wrap(b["title"], width=24, lines=2)
        cx = max(tx, 90)
        for k, ln in enumerate(names):
            y = cy - 8 - 16 * (len(names) - 1 - k) if up else cy + 40 + 16 * k
            p.append(f'<text class="ribname" x="{cx:.0f}" y="{y:.0f}" text-anchor="middle">{esc(ln)}</text>')
        p.append("</g>")
    if slot:
        i = n
        up = i % 2 == 0
        bx = X0 + i * GAP + (0 if up else GAP / 2)
        tx, ty = bx - RUN, SPINE + (-1 if up else 1) * RISE
        p.append(f'<path class="nextl" d="M{bx:.0f},{SPINE} L{tx:.0f},{ty}"/>')
        p.append(f'<text class="nextt" x="{tx:.0f}" y="{ty - 6 if up else ty + 16}" text-anchor="middle">next: not chosen</text>')
    p.append("</svg>")
    return "\n".join(p)


def fig_html(x):
    return f'<div class="fig {esc(x.get("tone", ""))}"><b>{esc(x["n"])}</b><span>{esc(x["label"])}</span></div>'


def need_spans(b, by_id):
    """What a job needs, by number and name, each marked done or not."""
    out = []
    for x in b.get("needs") or []:
        if x in by_id:
            ok = shown_state(by_id[x], by_id) in DONE
            out.append(f'<span class="{"ok" if ok else "no"}">{esc(x)} {"✓" if ok else "✗"} {esc(by_id[x]["title"])}</span>')
    return out


def job_detail(i, b, by_id, nxt):
    nxt = nxt if isinstance(nxt, (set, frozenset)) else ({nxt} if nxt else set())
    """One job's card. Every card is in the page, so it reads without script; the script shows one at a time."""
    st = shown_state(b, by_id)
    cells = [(k, esc(v)) for k, v in (("Key", b.get("key")), ("Run", b.get("run"))) if v]
    needs = need_spans(b, by_id)
    if needs:
        cells.append(("Needs", "<br>".join(needs)))
    gates = [f'<span class="{"ok" if g not in open_gates(b, by_id) else "no"}">{esc(g)} '
             f'{"✓" if g not in open_gates(b, by_id) else "✗"} {esc(by_id[g]["title"])}</span>'
             for g in b.get("gates", []) if g in by_id]
    if gates:
        cells.append(("Lands after", "<br>".join(gates)))
    if b.get("footprint"):
        cells.append(("Footprint", "<br>".join(esc(x) for x in b["footprint"] + b.get("barriers", []))))
    if b.get("requires"):
        cells.append(("To run", tag_html(b["requires"])))
    if b.get("builders"):
        cells.append(("Builder", esc(builder_text(b)) + (" (swapped at a HALT)" if swapped(b) else "")))
    if difficulty_text(b):
        cells.append(("Difficulty", esc(difficulty_text(b))))
    if b.get("est_work_orders") or b.get("work_orders"):
        est = f'{b["est_work_orders"]} work orders' if b.get("est_work_orders") else "none"
        took = f' · took {b["work_orders"]}' if b.get("work_orders") else ""
        cells.append(("Estimate", est + took))
    if b.get("started"):
        span = day_span(b)
        cells.append(("Dates", esc(b["started"]) + (f' to {esc(b["closed"])}, {span}' if span else ", started")))
    fc = b.get("footprint_check")
    if isinstance(fc, dict):
        miss, unused = fc.get("missed", []), fc.get("unused", [])
        cells.append(("Footprint check", "<br>".join(
            ([f'missed {len(miss)}: {esc(", ".join(miss))}'] if miss else [])
            + ([f'unused: {esc(", ".join(unused))}'] if unused else [])) or "clean"))
    cells += [(k, esc(v)) for k, v in (("PR", b.get("pr")), ("Merge", b.get("merge"))) if v]
    if _CV and _CV.goals_for(b["id"]):
        cells.append(("Serves", esc(_CV.goals_for(b["id"]))))
    spec = "".join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in cells)
    flags = []
    if st == "decision" and b.get("decision"):
        flags.append(f'<p class="flag dec"><b>To decide:</b> {esc(b["decision"])}</p>')
    if st == "resolved" and b.get("resolution"):
        flags.append(f'<p class="flag ok"><b>Decided:</b> {esc(b["resolution"])}</p>')
    flags += [f'<p class="flag">{esc(x)}</p>' for x in b.get("notes", [])]
    twigs = b.get("twigs", [])
    parts = (f'<div class="lbl">Parts</div><ul class="parts">{"".join(f"<li>{esc(t)}</li>" for t in twigs)}</ul>' if twigs else "")
    lesson = f'<p class="jlesson"><b>Lesson</b> {esc(b["lesson"])}</p>' if b.get("lesson") else ""
    figs = f'<div class="figs">{"".join(fig_html(x) for x in b.get("figures", []))}</div>' if b.get("figures") else ""
    ticket = f'<p class="jk">Ticket: {esc(b["ticket"])}</p>' if b.get("ticket") else ""
    ticket += f'<p class="jk">Dev report: {esc(b["report"])}</p>' if b.get("report") else ""
    side = "".join(flags) or '<p class="flag none">Nothing recorded against this job.</p>'
    return (f'<article class="jobp{"" if flags else " solo"}" id="job-{esc(b["id"])}" data-i="{i}" data-state="{st}"><div class="jobmain">'
            f'<div class="jobhead"><span class="jn">{esc(b["id"])}</span><h3 class="jt">{esc(b["title"])}</h3>'
            f'<span class="pill {st}">{"next · " if b["id"] in nxt and not held_now(b, st) else ""}{(" Lane " + esc(b["lane"]) + " · ") if b.get("lane") else ""}{"held for you" if held_now(b, st) else "put off" if b.get("later") and st == "blocked" else esc(LABEL[st])}</span></div>'
            f'<dl class="spec">{spec}</dl>'
            f'<p class="jbody">{esc(b.get("summary") or "")}</p>{parts}{figs}{lesson}{ticket}</div>'
            f'<div class="jside"><div class="lbl">Notes and flags · {len(flags) or "none"}</div><div class="flags">{side}</div></div>'
            f'</article>')


def job_rows(jobs, by_id, nxt):
    """Every job in board order, as a schedule on one grid: number, name, state plate, what stands in its way
    (or what it shipped), what it needs to run, and its difficulty."""
    nxt = nxt if isinstance(nxt, (set, frozenset)) else ({nxt} if nxt else set())

    def chip(x, why):
        # a job another job waits on: its number, coloured by its own state. Its name is in the label, and on this job's card
        s = shown_state(by_id[x], by_id)
        return (f'<a class="wj {s}" href="#job-{esc(x)}" data-go="{esc(x)}" title="{esc(x)} · {esc(by_id[x]["title"])}, {esc(LABEL[s])}" '
                f'aria-label="{why} {esc(x)} · {esc(by_id[x]["title"])}, {esc(LABEL[s])}">{esc(x)}{" ✓" if s in DONE else ""}</a>')

    def mono(parts):
        return f'<span class="rec">{" · ".join(x for x in parts if x)}</span>'

    out = []
    for b in jobs:
        st = shown_state(b, by_id)
        isn = b["id"] in nxt
        if b.get("later") and st == "blocked":
            detail = f"Put off: {esc(b['later'])}"
        elif st == "blocked" and kind(b) == "placeholder":
            detail = "Placeholder: detailed and promoted at a re-cut"
        elif st == "blocked":
            waits = [x for x in b.get("needs") or [] if x in by_id and shown_state(by_id[x], by_id) not in DONE]
            held = [g for g in open_gates(b, by_id) if gate_blocks(g, by_id) and g not in waits]
            detail = ((f'<span class="wl">Waits on</span>{"".join(chip(x, "Waits on") for x in waits)}' if waits else "")
                      + (f'<span class="wl">Held by gate</span>{"".join(chip(g, "Held by gate") for g in held)}' if held else ""))
        elif st == "decision":
            detail = f'<b>To decide:</b> {esc(b.get("decision") or "")}'
        elif st in DONE:
            detail = mono((b.get("pr") and f'PR {esc(b["pr"])}', b.get("merge") and f'merge {esc(b["merge"])}',
                           b.get("builders") and esc(builder_text(b))))
            if b.get("resolution"):
                detail = (detail if b.get("pr") or b.get("merge") or b.get("builders") else "") + f'<span class="res">{esc(b["resolution"])}</span>'
        elif st == "in-progress":
            detail = mono((b.get("lane") and f'Lane {esc(b["lane"])}', b.get("run") and esc(b["run"]),
                           b.get("builders") and esc(builder_text(b)), b.get("pr") and f'PR {esc(b["pr"])}'))
        else:
            met = [x for x in b.get("needs") or [] if x in by_id]
            detail = (f'<span class="wl">Needs met</span>{"".join(chip(x, "Needs met:") for x in met)}' if met else "Needs nothing first")
        run = f'<span class="tags">{tag_html(b["requires"])}</span>' if st not in DONE and b.get("requires") else ""
        rating = b.get("difficulty") or b.get("difficulty_planned")
        dif = ""
        if st not in DONE and rating:
            pips = "".join('<i class="f"></i>' if k < int(rating) else "<i></i>" for k in range(5))
            dif = (f'<span class="dif" title="{esc(difficulty_text(b))}"><span class="pips" aria-hidden="true">{pips}</span>'
                   f'<b aria-hidden="true">{rating} · {band(rating)}</b><span class="vh">difficulty {rating} · {band(rating)}</span></span>')
        # the state plate speaks the rib plates' language; the full state is spoken for a screen reader
        word = {"merged": "✓ merged", "resolved": "✓ decided", "in-progress": "held" if held_now(b, st) else "now",
                "ready": "next" if isn else "ready", "blocked": "put off" if b.get("later") else "blocked", "decision": "decide"}[st]
        long = "held for you" if held_now(b, st) else f'{"next, " if isn else ""}{LABEL[st]}'
        serves = f'<span class="cm-serves">serves: {esc(_CV.goals_for(b["id"]))}</span>' if _CV and _CV.goals_for(b["id"]) else ""
        out.append(f'<li class="cr {st}{" isnext" if isn else ""}" data-job="{esc(b["id"])}"><span class="ck">{esc(b["id"])}</span>'
                   f'<span class="cn">{esc(b["title"])}{serves}</span>'
                   f'<span class="cs"><span class="pill {st}" title="{esc(long)}">{word}'
                   f'<span class="vh">: {esc(long)}</span></span></span>'
                   f'<span class="cb">{detail}</span><span class="cq">{run}</span><span class="cd">{dif}</span></li>')
    head = ('<div class="clh" aria-hidden="true"><span>No.</span><span>Job</span><span>State</span>'
            '<span>What stands in its way, or what it shipped</span><span>Needs to run</span><span>Difficulty</span></div>')
    return f'{head}<ol class="cl">{"".join(out)}</ol>'


CSS = r"""
:root{color-scheme:light;
 --ground:#ECEEEA;--panel:#F8F9F6;--panel-2:#E2E6E0;--line:#C9CFC7;--line-2:#DADFD8;
 --ink:#15181A;--ink-2:#454C50;--ink-3:#666E72;--hivis:#FBB401;--hivis-ink:#101316;
 --merged:#2F6B3A;--run:#1D4E89;--ready:#454C50;--blocked:#7F8582;--decision:#A5650F;--fail:#B3261E;--rib:#454C50;--focus:#1D4E89}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;
 --ground:#101315;--panel:#171B1E;--panel-2:#1F2427;--line:#2C3337;--line-2:#23292C;
 --ink:#E7EAE5;--ink-2:#B4BBB6;--ink-3:#8A938D;
 --merged:#8FCB7C;--run:#80AFE9;--ready:#C9D0CB;--blocked:#7A837E;--decision:#F0B04A;--fail:#F2877D;--rib:#9AA29D;--focus:#80AFE9}}
:root[data-theme="dark"]{color-scheme:dark;
 --ground:#101315;--panel:#171B1E;--panel-2:#1F2427;--line:#2C3337;--line-2:#23292C;
 --ink:#E7EAE5;--ink-2:#B4BBB6;--ink-3:#8A938D;
 --merged:#8FCB7C;--run:#80AFE9;--ready:#C9D0CB;--blocked:#7A837E;--decision:#F0B04A;--fail:#F2877D;--rib:#9AA29D;--focus:#80AFE9}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--ground);color:var(--ink);font:400 15px/1.55 "Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif;padding-inline:16px;overflow-x:hidden}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.wrap{max-width:1400px;margin:0 auto;display:flex;flex-direction:column;gap:16px;padding-block:12px 40px}
.wrap>*{min-width:0}
.lbl{margin:0;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
/* a block: a 2px ink frame with its name on a plate in the corner */
.box{background:var(--panel);border:2px solid var(--ink);padding:0 18px 16px;display:flex;flex-direction:column;gap:10px}
.box>.lbl,.plate{align-self:flex-start;margin:0 0 2px -18px;padding:6px 10px 5px;background:var(--ink);color:var(--ground);letter-spacing:.14em}
.plate{margin:0;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;text-transform:uppercase}
.plate b,.box>.lbl b{font-weight:600;opacity:.62}
/* header */
.bar{display:flex;flex-direction:column;gap:8px}
.kick{font:500 11px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3);display:flex;align-items:center;flex-wrap:wrap;gap:6px 10px}
.kick>span:first-of-type{flex:1 1 auto;min-width:0}
@media (max-width:1000px){.kick .eyb{order:3}.kick>span:first-of-type{flex-basis:0}}
.eyb{flex:none;max-width:100%;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;color:var(--ink);border:2px dashed var(--decision);padding:4px 8px;overflow-wrap:anywhere}
.theme-toggle{flex:none;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:8px 11px;border:2px solid var(--ink);border-radius:0;background:var(--panel);color:var(--ink);cursor:pointer}
.theme-toggle:hover{background:var(--hivis);color:var(--hivis-ink);border-color:var(--hivis-ink)}
.mark{width:30px;height:30px;flex:none;display:inline-block;vertical-align:middle;filter:drop-shadow(1.5px 0 0 #ECEEEA) drop-shadow(-1.5px 0 0 #ECEEEA) drop-shadow(0 1.5px 0 #ECEEEA) drop-shadow(0 -1.5px 0 #ECEEEA)}
.barrow{display:flex;flex-wrap:wrap;gap:12px 28px;align-items:flex-end;justify-content:space-between}
h1{margin:0;font:800 clamp(30px,3.6vw,48px)/.95 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase;text-wrap:balance}
.hright{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 18px;align-items:end;min-width:min(100%,300px);max-width:100%}
.gauge{display:contents}
.gbar{grid-column:1 / -1;grid-row:2}
.status{justify-content:flex-end}
.gnum{display:flex;align-items:baseline;gap:6px}
.gnum b{font:800 46px/.8 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;font-variant-numeric:tabular-nums}
.gnum span{font:600 11px "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2)}
.gbar{display:flex;gap:2px;height:16px;padding:2px;border:2px solid var(--ink);background:var(--panel)}
.gbar i{flex:1;background:var(--c,var(--line))}
.gbar .merged,.gbar .resolved{--c:var(--merged)}.gbar .in-progress{--c:var(--run)}.gbar .decision{--c:var(--decision)}.gbar .blocked{background:repeating-linear-gradient(-45deg,var(--ink-3) 0 2px,transparent 2px 4px)}.gbar .isnext{--c:var(--hivis)}
.status{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.status span{font:500 12.5px "Public Sans",system-ui,sans-serif;color:var(--ink-2);padding:4px 9px;border:2px solid var(--line);background:var(--panel);white-space:nowrap}
.status b{font:700 13px "Martian Mono",ui-monospace,monospace;color:var(--ink);font-variant-numeric:tabular-nums}
.status .s-in-progress{border-color:var(--run)}.status .s-decision{border-color:var(--hivis-ink);background:var(--hivis);color:var(--hivis-ink)}.status .s-decision b{color:var(--hivis-ink)}
/* 1 · the head: a site sign, never cut */
.headsign{position:relative;background:var(--hivis);color:var(--hivis-ink);border:2px solid var(--hivis-ink);padding:24px 20px 16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:8px 36px;align-items:start}
.headsign>.lbl,.headsign>.ht{grid-column:1 / -1}
.headsign::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;background:repeating-linear-gradient(-45deg,var(--hivis-ink) 0 8px,var(--hivis) 8px 16px);border-bottom:2px solid var(--hivis-ink)}
.headsign .lbl{color:var(--hivis-ink)}
.ht{margin:0 0 4px;font:800 clamp(24px,2.9vw,40px)/1.04 "Big Shoulders Display","Arial Narrow",sans-serif;text-wrap:balance}
.hj,.hr{margin:0;font-size:14.5px;max-width:80ch}
.hj b,.hr b{font:700 10.5px "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;margin-right:8px;padding:2px 6px;background:var(--hivis-ink);color:var(--hivis)}
/* 2 · needs you: what is loud is yours to act on; what is owed is a quiet ledger under it */
.needs{display:flex;flex-direction:column;gap:6px;margin:0;padding:0;list-style:none}
.need{display:flex;gap:12px;align-items:baseline;padding:8px 12px;border:2px solid var(--line);background:var(--ground);font-size:14px;color:var(--ink-2)}
.need>b{flex:none;font:700 10.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;padding:2px 7px;background:var(--ink);color:var(--ground)}
.need.alert,.need.dec{background:var(--hivis);color:var(--hivis-ink);border:2px solid var(--hivis-ink);font-size:15px}
.need.alert>b,.need.dec>b{background:var(--hivis-ink);color:var(--hivis)}
.need.dec,.need.setup{cursor:pointer}
.need.dec:hover{box-shadow:4px 4px 0 var(--ink)}.need.dec{transition:transform .12s,box-shadow .12s}.need.dec:hover{transform:translate(-2px,-2px)}
.need .nt{font-weight:700;color:inherit}
.need.setup{border-color:var(--ink);border-left:8px solid var(--decision);color:var(--ink)}
.need.setup:hover{background:var(--panel-2)}
.need.owed{padding:5px 12px;font-size:13.5px;border-width:0 0 0 2px;background:none;margin-top:0}
.need.owed>b{background:none;color:var(--ink-3);padding:0;min-width:3.6em}
.need.owed+.need.owed{margin-top:-2px}
.tag{display:inline-block;font:600 11px/1.6 "Martian Mono",ui-monospace,monospace;padding:0 6px;margin:1px 4px 1px 0;border:1px solid var(--line);background:var(--panel-2);color:var(--ink-2);white-space:nowrap}
.tag.att{border-color:var(--decision);color:var(--ink)}
.tags{display:inline}
.tag.dif{margin-left:4px}
.ribtags{font-size:12px}
.calm{margin:0;color:var(--ink-3);font-size:14px}
/* 3 · now: the one job in hand, as loud as the head */
.nowrow{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;padding:10px 14px 10px 12px;border:2px solid var(--ink);border-left:10px solid var(--run);background:var(--ground);box-shadow:4px 4px 0 var(--ink);margin:2px 4px 6px 0}
.nowrow[role="button"]{cursor:pointer;transition:transform .12s,box-shadow .12s}
.nowrow[role="button"]:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--ink)}
.nowrow .ck{font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;background:var(--ink);color:var(--ground);padding:4px 10px 1px}
.nowrow .nt{font:800 26px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;overflow-wrap:anywhere;min-width:0}
.nowrow .nm{font:600 11.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--run);border:2px solid var(--run);padding:4px 8px;margin-left:auto;overflow-wrap:anywhere;min-width:0}
/* the job's progress bar: drawn by the page from progress.js beside it (a page opened from disk only); hidden until it loads */
.prog{flex:1 1 100%;min-width:0;margin-top:4px;padding-top:8px;border-top:2px solid var(--line)}
.prog[hidden]{display:none}
.pghead{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}
.pghead b{font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;font-variant-numeric:tabular-nums}
.pghead span{font:600 11px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2)}
.pgbar{display:flex;gap:2px;height:14px;padding:2px;margin:6px 0;border:2px solid var(--ink);background:var(--panel)}
.pgbar i{min-width:2px;background:var(--line)}
.pgbar .pg-done{background:var(--merged)}.pgbar .pg-stale{background:var(--decision)}.pgbar .pg-failed{background:var(--fail)}
.pgbar .pg-unchecked{background:repeating-linear-gradient(-45deg,var(--ink-3) 0 2px,transparent 2px 4px)}
.pgnote{margin:0;font:500 12px/1.5 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.pgflag{margin:4px 0 0;padding:3px 8px;font-size:13px;border-left:6px solid var(--decision);background:var(--panel-2);color:var(--ink);overflow-wrap:anywhere}
.pgflag.pg-failed{border-left-color:var(--fail)}
.nowrow.next{border-left-color:var(--hivis)}
.nowrow.next .ck{background:var(--hivis);color:var(--hivis-ink)}
.nowrow.next .nm{color:var(--ink);border-color:var(--ink)}
.stand{margin:0;color:var(--ink-2);font-size:14px;max-width:100ch}
/* 4 · the fishbone */
.fishwrap{background:var(--panel);border:2px solid var(--ink);display:flex;flex-direction:column}
.fishbar{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;border-bottom:2px solid var(--ink);padding-right:12px}
.leg{display:flex;flex-wrap:wrap;gap:4px 16px;font:500 11.5px "Martian Mono",ui-monospace,monospace;color:var(--ink-2);padding:6px 0 6px 12px;flex:1 1 auto}
.leg span{white-space:nowrap}
.leg b{font-weight:600;color:var(--ink);margin-left:5px}
.leg i{display:inline-block;width:22px;height:0;border-top:3px solid var(--c,var(--rib));vertical-align:middle;margin-right:6px}
.leg .l-done i{--c:var(--merged)}.leg .l-run i{--c:var(--run);border-top-width:4px}.leg .l-ready i{border-top-style:dashed}.leg .l-blocked i{--c:var(--blocked);border-top-style:dotted}.leg .l-decision i{--c:var(--decision);border-top-style:dashed}.leg .l-next i{--c:var(--hivis);border-top-width:5px}
.fsel{font:600 12px "Martian Mono",ui-monospace,monospace;color:var(--ink);padding:4px 0 4px 12px;overflow-wrap:anywhere;min-width:0}
.fsel::before{content:"Open: ";color:var(--ink-3)}
.slide{display:none;margin:0;padding:5px 12px;border-bottom:1px solid var(--line);font:500 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.scroll{height:430px;overflow-x:auto;overflow-y:hidden;background-image:radial-gradient(var(--line) 1px,transparent 1.3px);background-size:22px 22px;background-position:11px 11px}
svg.fish{display:block;width:100%;height:100%}
.spine{stroke:var(--line);stroke-width:7;stroke-linecap:butt}
.spine.built{stroke:var(--ink);stroke-width:7}
.builtdot{fill:var(--ground);stroke:var(--ink);stroke-width:3}
.spinehead{fill:var(--ink)}
.headbox{fill:var(--hivis);stroke:var(--hivis-ink);stroke-width:2}
.headhaz{stroke:var(--hivis-ink);stroke-width:7;stroke-dasharray:7 7;fill:none}
.headt.sm{font-size:19px}
.headt{font:800 24px "Big Shoulders Display","Arial Narrow",Impact,sans-serif;fill:var(--hivis-ink);letter-spacing:.04em}
.headn{font:600 11px "Martian Mono",ui-monospace,monospace;fill:var(--hivis-ink);letter-spacing:.04em}
.tick{stroke:var(--ink);stroke-width:2}
.ribl{stroke:var(--rib);stroke-width:2.4;fill:none;transition:stroke-width .15s}
.ribcase{stroke:var(--hivis-ink);stroke-width:8;fill:none;stroke-linecap:butt}
.rib.merged .ribl,.rib.resolved .ribl{stroke:var(--merged);stroke-width:3}
.rib.in-progress .ribl{stroke:var(--run);stroke-width:5}
.rib.ready .ribl{stroke-dasharray:8 5;stroke-width:2.6}
.rib.blocked .ribl{stroke:var(--blocked);stroke-dasharray:2 6;stroke-width:2.6}
.rib.decision .ribl{stroke:var(--decision);stroke-dasharray:10 5;stroke-width:3}
.rib.next .ribl{stroke:var(--hivis);stroke-width:5;stroke-dasharray:none}
.twl{stroke:var(--ink-3);stroke-width:1.6}
.chipsh{fill:var(--ink);opacity:0}
.chip{fill:var(--panel);stroke:var(--rib);stroke-width:1.6}.chipt{font:600 11.5px "Martian Mono",ui-monospace,monospace;fill:var(--ink);letter-spacing:.03em}
.rib.merged .chip,.rib.resolved .chip{stroke:var(--merged);stroke-width:2}.rib.merged .chipt,.rib.resolved .chipt{fill:var(--merged)}
.rib.in-progress .chip{fill:var(--run);stroke:var(--run)}.rib.in-progress .chipt{fill:var(--ground)}
.rib.decision .chip{fill:var(--decision);stroke:var(--decision)}.rib.decision .chipt{fill:var(--ground)}
.rib.blocked .chip{stroke:var(--blocked);stroke-dasharray:3 2}.rib.blocked .chipt{fill:var(--ink-2)}
.rib.next .chip{fill:var(--hivis);stroke:var(--hivis-ink);stroke-width:2}.rib.next .chipt{fill:var(--hivis-ink)}
.ribname{font:600 13px "Public Sans",system-ui,sans-serif;fill:var(--ink-2);paint-order:stroke;stroke:var(--panel);stroke-width:4px;stroke-linejoin:round;pointer-events:none}
.rib.blocked .ribname{fill:var(--ink-3)}
.rib.next .ribname,.rib.in-progress .ribname,.rib.decision .ribname{fill:var(--ink);font-weight:700}
.rib{cursor:pointer}.rib:focus{outline:none}
.rib:hover .ribl{stroke-width:5}
.rib.on .chipsh{opacity:1}
.rib.on .ribname{fill:var(--ink);font-weight:700}
.rib:focus-visible .chip{stroke:var(--focus);stroke-width:4}
.nextl{stroke:var(--hivis);stroke-width:3;stroke-dasharray:8 6;fill:none}
.nextt{font:700 13px "Public Sans",system-ui,sans-serif;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:6px;stroke-linejoin:round}
.chips{display:grid;grid-template-columns:repeat(auto-fit,minmax(30px,1fr));gap:3px;padding:8px 12px 10px;border-top:2px solid var(--ink)}
.jc{font:600 11.5px/1 "Martian Mono",ui-monospace,monospace;padding:9px 0 7px;border:0;border-bottom:5px solid var(--c,var(--line));background:var(--panel-2);color:var(--ink-2);cursor:pointer;text-align:center;min-width:0}
.jc:hover{color:var(--ink);background:var(--line)}
.jc.in-progress{--c:var(--run)}.jc.decision{--c:var(--decision)}.jc.blocked{--c:var(--blocked);border-bottom-style:dotted}.jc.ready{--c:var(--ink-2);border-bottom-style:dashed}.jc.merged,.jc.resolved{--c:var(--merged)}.jc.isnext{--c:var(--hivis)}
.jc[aria-pressed="true"]{background:var(--ink);color:var(--ground)}
.glance{--t:var(--ink-3);background:var(--panel);border:2px solid var(--ink);border-left:12px solid var(--t);padding:18px 22px 16px;display:flex;flex-direction:column;gap:6px}
.glance.ok{--t:var(--merged)}.glance.wait{--t:var(--hivis)}.glance.bad{--t:var(--fail)}
.gv{margin:0;display:flex;align-items:center;gap:14px;font:800 clamp(34px,4.4vw,56px)/1 "Big Shoulders Display","Arial Narrow",sans-serif}
.gv i{flex:none;width:18px;height:18px;border-radius:50%;background:var(--t)}
.gs{margin:0;font-size:19px;line-height:1.45;color:var(--ink-2)}.gs b{color:var(--ink)}
.small{margin:0;font-size:13.5px;color:var(--ink-3)}
.plain{margin:10px 0 2px;font-size:17px;line-height:1.5;color:var(--ink);max-width:70ch}
.fold{background:var(--panel);border:2px solid var(--line)}
.fold>summary{cursor:pointer;padding:13px 16px;font:600 15px/1.4 "Public Sans",system-ui,sans-serif;color:var(--ink)}
.fold>summary b{font-weight:400;color:var(--ink-3)}.fold>summary:hover{background:var(--panel-2)}
.fold[open]>summary{border-bottom:2px solid var(--line)}
.fold>.cards{border:0}.foldin{padding:14px 16px;display:flex;flex-direction:column;gap:12px}
.foldin .ht{font:500 16px/1.55 "Public Sans",system-ui,sans-serif;max-width:80ch;text-wrap:wrap}
/* 5 · the job card: a work docket */
.cards{background:var(--panel);border:2px solid var(--ink);display:flex;flex-direction:column}
.jnav{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 12px 0 0;border-bottom:2px solid var(--ink)}
.jnav .jbtns{display:flex;align-items:center;gap:8px;padding:6px 0}
.jnav button{font:600 12px "Martian Mono",ui-monospace,monospace;padding:8px 11px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);cursor:pointer}
.jnav button:hover:not(:disabled){background:var(--hivis);color:var(--hivis-ink);border-color:var(--hivis-ink)}
.jnav button:disabled{opacity:.35;cursor:default}
.jpos{font:600 12px "Martian Mono",ui-monospace,monospace;color:var(--ink-2);font-variant-numeric:tabular-nums;min-width:5.5em;text-align:center}
.jobp{--sc:var(--line);position:relative;display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);padding:26px 18px 18px}
.jobp+.jobp{border-top:2px solid var(--ink)}
.jobp[data-state="merged"],.jobp[data-state="resolved"]{--sc:var(--merged)}.jobp[data-state="in-progress"]{--sc:var(--run)}
.jobp[data-state="decision"]{--sc:var(--decision)}.jobp[data-state="blocked"]{--sc:var(--blocked)}.jobp[data-state="ready"]{--sc:var(--ink-3)}
.jobp::before{content:"";position:absolute;left:0;right:0;top:0;height:6px;background:var(--sc)}
.jobp::after{content:"";position:absolute;left:0;right:0;top:11px;height:7px;background:radial-gradient(circle,var(--ground) 2.4px,var(--line) 2.9px,transparent 3.4px) 4px 0/18px 7px repeat-x}
.jobmain{padding:4px 24px 4px 0;display:flex;flex-direction:column;gap:10px;border-right:2px dashed var(--line)}
.jobmain::before{content:"Work docket";font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.18em;text-transform:uppercase;color:var(--ink-3)}
.jobhead{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.jn{font:800 32px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;background:var(--ink);color:var(--ground);padding:4px 10px 1px}
.jt{margin:0;font:800 32px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;overflow-wrap:anywhere;text-wrap:balance}
.jk{margin:0;font:500 12px "Martian Mono",ui-monospace,monospace;color:var(--ink-3);overflow-wrap:anywhere}
.spec{margin:0;display:flex;flex-wrap:wrap;border:1px solid var(--line);background:var(--line);gap:1px}
.spec:empty{display:none}
.spec>div{background:var(--panel);padding:6px 12px 7px;display:flex;flex-direction:column;gap:2px;flex:1 1 auto}
.spec dt{font:600 9.5px "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.spec dd{margin:0;font:600 13px/1.5 "Martian Mono",ui-monospace,monospace;color:var(--ink);overflow-wrap:anywhere}
.spec .ok{color:var(--merged)}.spec .no{color:var(--decision)}
.jbody{margin:0;font-size:15.5px;color:var(--ink-2);max-width:72ch;overflow-wrap:anywhere}
.parts{margin:0;padding-left:20px;color:var(--ink-2);font-size:14px;display:flex;flex-direction:column;gap:4px}
.jside{padding:4px 0 4px 22px;display:flex;flex-direction:column;gap:10px}
.jobp.solo{grid-template-columns:minmax(0,1fr)}
.jobp.solo .jobmain{border-right:0;padding-right:0}
.jobp.solo .jside{flex-direction:row;flex-wrap:wrap;align-items:baseline;gap:4px 14px;padding:12px 0 0;margin-top:14px;border-top:2px dashed var(--line)}
.jobp.solo .flag{padding:0;border:0}
.flags{display:flex;flex-direction:column;gap:14px}
.flag{margin:0;font-size:13.5px;color:var(--ink-2);padding:2px 0 2px 14px;border-left:3px solid var(--line);overflow-wrap:anywhere}
.flag.ok{border-left-color:var(--merged)}.flag.none{color:var(--ink-3)}
.flag.dec{background:var(--hivis);color:var(--hivis-ink);border:2px solid var(--hivis-ink);padding:10px 12px;font-size:14.5px}
.flag.dec b,.flag.ok b{font:700 11px "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;margin-right:4px}
.figs{display:flex;flex-wrap:wrap;gap:8px}
.fig{background:var(--ground);border:2px solid var(--line);padding:10px 14px;display:flex;flex-direction:column;gap:4px;flex:0 1 190px;min-width:130px}
.fig b{font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;font-variant-numeric:tabular-nums}
.fig.good b{color:var(--merged)}.fig.warn b{color:var(--decision)}
.fig span{font-size:12.5px;color:var(--ink-2);line-height:1.35}
.jlesson{margin:0;padding:10px 12px;background:var(--ink);color:var(--ground);font-size:14px;border-left:6px solid var(--hivis)}
.jlesson b{font:600 10.5px "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--hivis);margin-right:6px}
.pill{justify-self:end;align-self:center;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--c,var(--ink-2));border:2px solid var(--c,var(--ink-2));padding:5px 7px;white-space:nowrap}
.pill.merged,.pill.resolved{--c:var(--merged)}.pill.in-progress{--c:var(--run)}.pill.blocked{--c:var(--blocked);border-style:dashed}.pill.decision{--c:var(--decision)}
.jobhead .pill{font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.14em;border:3px double var(--c,var(--ink-2));padding:5px 9px 3px;transform:rotate(-4deg);opacity:.92}
/* 6 · the job list: a schedule on one grid, so every column reads straight down */
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.list{--cols:44px minmax(0,1.15fr) 112px minmax(0,1.5fr) minmax(0,1.35fr) 112px;display:flex;flex-direction:column;background:var(--panel);border:2px solid var(--ink)}
.list>.plate{align-self:flex-start}
.clh,.cr{display:grid;grid-template-columns:var(--cols);column-gap:16px;padding:0 14px 0 8px;border-left:6px solid var(--c,transparent)}
.clh{align-items:end;padding-block:8px 6px;border-top:2px solid var(--ink);font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.cl{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:1px;background:var(--line);border-top:2px solid var(--ink)}
.cr{background:var(--panel);align-items:start;row-gap:6px;padding-block:9px}
.cr>span{min-width:0;padding-top:2px}
.cr[role="button"]{cursor:pointer}.cr[role="button"]:hover{background:var(--ground)}
.cr.on{background:var(--ground);box-shadow:inset 0 0 0 2px var(--ink)}
.cr.merged,.cr.resolved{--c:var(--merged)}.cr.in-progress{--c:var(--run)}.cr.blocked{--c:var(--blocked)}.cr.decision{--c:var(--decision)}.cr.ready{--c:var(--ink-2)}
.cr.isnext{--c:var(--hivis);background:color-mix(in srgb,var(--hivis) 12%,var(--panel))}
.cr .ck{font:600 12.5px/1.5 "Martian Mono",ui-monospace,monospace;justify-self:start;padding:1px 6px;border:1.5px solid var(--ink-3);background:var(--panel);color:var(--ink)}
.cn{font-size:14.5px;font-weight:700;overflow-wrap:anywhere}
.cr.blocked .cn{color:var(--ink-2)}
.cr .cs{padding-top:0}
.cr .pill{display:block;text-align:center;justify-self:stretch;padding:6px 6px 5px;background:var(--panel)}
.cr .pill.merged,.cr .pill.resolved{background:color-mix(in srgb,var(--merged) 12%,var(--panel))}
.cr .pill.in-progress{background:var(--run);color:var(--ground);border-color:var(--run)}
.cr .pill.decision,.cr.isnext .pill{background:var(--hivis);color:var(--hivis-ink);border:2px solid var(--hivis-ink)}
.cr .pill.ready{border-style:dashed}
.cb{font-size:13.5px;line-height:1.5;color:var(--ink-2);overflow-wrap:anywhere;display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px}
.cb>b{color:var(--ink)}
.cr.decision .cb,.cr.resolved .cb{display:block}
.rec{font:500 12px/1.6 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.res{display:block}
.wl{font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);margin-right:2px}
.wj+.wl{margin-left:8px}
.wj{font:600 11.5px/1.5 "Martian Mono",ui-monospace,monospace;padding:0 6px;border:2px solid var(--c2,var(--ink-3));color:var(--ink);background:var(--panel);text-decoration:none;white-space:nowrap}
.wj.in-progress{--c2:var(--run)}.wj.decision{--c2:var(--decision)}.wj.blocked{--c2:var(--blocked);border-style:dashed}.wj.ready{border-style:dashed}.wj.merged,.wj.resolved{--c2:var(--merged)}
.wj:hover{background:var(--ink);color:var(--ground);border-color:var(--ink);border-style:solid}
.cq{display:flex;flex-wrap:wrap;gap:4px}
.cq .tags{display:contents}
.cr .tag,.cr .tag.att{margin:0;border:1px solid var(--ink-3);background:var(--ground);color:var(--ink);font-size:11px;line-height:1.7}
.cr.isnext .tag{background:var(--panel)}
.dif{display:inline-flex;align-items:center;gap:7px;font:500 11.5px/1.7 "Martian Mono",ui-monospace,monospace;color:var(--ink-2);white-space:nowrap}
.dif b{font-weight:500}
.pips{display:inline-flex;gap:2px}
.pips i{width:6px;height:12px;border:1.5px solid var(--ink-3)}
.pips i.f{background:var(--ink-2);border-color:var(--ink-2)}
@media (min-width:901px){.cr .cb{grid-column:4}.cr .cq{grid-column:5}.cr .cd{grid-column:6}.cr .cq:empty{display:none}.cr .cb:has(+ .cq:empty){grid-column:4 / 6}}
/* footer */
.foot{font:500 11px/1.7 "Martian Mono",ui-monospace,monospace;color:var(--ink-3);border-top:2px solid var(--ink);padding-top:12px;overflow-wrap:anywhere;display:flex;flex-direction:column;gap:6px}
.foot p,.foot ul{margin:0}.foot ul{padding-left:18px}
@media (max-width:900px){
 .scroll{height:380px}
 .jobp{grid-template-columns:minmax(0,1fr)}.jobmain{border-right:0;border-bottom:2px dashed var(--line);padding:0 0 16px}.jside{padding:16px 0 0}
 .jobp.solo .jobmain{border-bottom:0;padding-bottom:0}
 .clh{display:none}
 .cr{grid-template-columns:auto minmax(0,1fr) auto;column-gap:10px;padding-block:11px 12px}.cr .cs{grid-column:3;grid-row:1}.cr .pill{padding-inline:9px}
 .cr .cb,.cr .cq,.cr .cd{grid-column:1 / -1}.cr .cq:empty,.cr .cd:empty,.cr .cb:empty{display:none}
 .cr .cq::before,.cr .cd::before{font:600 9.5px/1.9 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);margin-right:4px}
 .cr .cd::before{margin-right:8px}.cr .cq::before{content:"To run"}.cr .cd::before{content:"Difficulty"}
 .need{flex-direction:column;gap:4px}.need.owed{flex-direction:row;gap:10px}
 .nowrow .nm{margin-left:0}
}
.fishwrap.slides .slide{display:block}
@media (max-width:560px){
 .box{padding:0 12px 14px}.box>.lbl{margin-left:-12px}
 .jobp{padding:26px 12px 16px}.jt,.jn{font-size:26px}.nowrow .nt{font-size:22px}.nowrow .ck{font-size:26px}
 .headsign{padding:22px 14px 14px}
 .hright{width:100%}
 .fsel{flex-basis:100%;padding:0 0 6px 12px}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.need.dec:hover,.nowrow[role="button"]:hover{transform:none}}
"""

JS = r"""
(function(){
const D = JSON.parse(document.getElementById("board-data").textContent);
const jobs = D.jobs, n = jobs.length, LABEL = D.label;
const $ = id => document.getElementById(id);
const chips = [...document.querySelectorAll(".jc")], cards = [...document.querySelectorAll(".jobp")];
const NS = "http://www.w3.org/2000/svg", box = document.querySelector(".fishwrap .scroll"), svg = $("fish");
const still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
function el(t, a, x){ const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (x != null) e.textContent = x; return e; }
// widths are measured in the page's own fonts, so a number plate, its need icons and a name each get the room they take
const pen = document.createElement("canvas").getContext("2d");
function px(font, s){ pen.font = font; return pen.measureText(s).width; }
const F_CHIP = '600 11.5px "Martian Mono", ui-monospace, monospace', F_NAME = '700 13px "Public Sans", system-ui, sans-serif',
      F_TAG = '12px "Public Sans", system-ui, sans-serif';
const chipW = s => Math.max(30, px(F_CHIP, s) + 0.345 * s.length + 14), nameW = s => px(F_NAME, s);
// a rib's name in at most three lines of at most `max` pixels; the one place a cut is allowed (the full name is on the card and in the list)
function nameLines(t, max){
  const fit = s => nameW(s) <= max, cut = s => { while (s && !fit(s + "…")) s = s.slice(0, -1); return s.trimEnd() + "…"; };
  const out = []; let c = "";
  String(t || "").split(/\s+/).filter(Boolean).forEach(x => { if (!c || fit(c + " " + x)) c = c ? c + " " + x : x; else { out.push(c); c = x; } });
  if (c) out.push(c);
  return out.slice(0, 3).map((l, k) => (k === 2 && out.length > 3) || !fit(l) ? cut(l) : l);
}
// what a rib's number plate says: done jobs carry a tick (a crowded drawing drops it: the colour says done), the job in hand says so
const NX = D.nexts || (D.next ? [D.next] : []);
const isDone = j => j.state === "merged" || j.state === "resolved";
function plate(j, bare){
  return j.id + (j.state === "in-progress" ? " · now" : j.state === "decision" ? " · decide" : NX.indexOf(j.id) >= 0 ? " · next" : isDone(j) && !bare ? " ✓" : ""); }
// how much each rib shows, roomiest first: a crowded drawing gives up the finished jobs' names first
// (the chosen job's name is in the bar above), then narrows the open jobs' names, then drops the ticks
const LEVELS = [{done:150, open:150}, {done:116, open:116}, {done:0, open:150}, {done:0, open:116}, {done:0, open:92}, {done:0, open:92, bare:true},
                {done:0, open:76, bare:true}];
// what one rib takes on its side of the spine, row by row: its plate; its need icons, which hang off the plate's spine side,
// left of the rib's own line, so they never meet a neighbour's plate; and its name
function foot(j, L){
  if (!j) { const w = nameW("next: not chosen") / 2 + 3; return {cl:w, cr:w, il:0, nl:0, nr:0}; }
  const label = plate(j, L.bare && isDone(j)), cw = chipW(label), tw = j.tags ? px(F_TAG, j.tags) : 0;
  const max = isDone(j) ? L.done : L.open, lines = max ? nameLines(j.title, max) : [];
  const nw = lines.length ? Math.max(...lines.map(nameW)) / 2 + 2 : 0;
  return {label, cw, lines, cl:cw / 2, cr:cw / 2, il:tw ? tw + 6 : 0, nl:nw, nr:nw};
}
const lft = f => Math.max(f.cl, f.nl, f.il), rgt = f => Math.max(f.cr, f.nr), TICK = 12;
// two ribs on the same side: plates, names and icons never touch, and icons clear the line of the rib before them
// (16: that line's lean across the icons' row); two bare plates may sit closer, nothing else is there
function need(a, b){ return Math.max(a.cr + b.cl, a.nr && b.nl ? a.nr + b.nl : 0, b.il ? 16 + b.il : 0) + (a.nr || b.nr || b.il ? 12 : 8); }
// the furthest left each rib's tip can sit: in spine order, a tick apart, its neighbour on the same side `need` away
function earliest(F){ const e = [];
  F.forEach((f, i) => { e[i] = Math.max(6 + lft(f), i > 0 ? e[i - 1] + TICK : -1e9, i > 1 ? e[i - 2] + need(F[i - 2], f) : -1e9); });
  return e; }
let ribs = [], cur = D.start;
const hash = decodeURIComponent((location.hash || "").slice(1)), hi = jobs.findIndex(j => j.id === hash);
if (hi >= 0) cur = hi;
function draw(){
  const slot = (D.next || D.topped) ? 0 : 1, total = n + slot, half = Math.ceil(total / 2) + 0.5;
  const bw = box.clientWidth, H = Math.max(280, box.clientHeight), refocus = ribs.indexOf(document.activeElement);
  // the head closes the drawing: the spine's arrow runs into it
  const HW = 112, HH = 84, SP = H / 2, left = 36, rise = SP - 82, rmax = rise * 0.6;
  const stepAt = W => (W - HW - 44 - left) / half, runAt = W => Math.min(rmax, Math.max(28, stepAt(W) * 0.55));
  const feet = L => { const F = jobs.map(j => foot(j, L)); if (slot) F.push(foot(null, L)); return F; };
  // the right end of a rib's room: the box's edge, and a tick short of the arrow
  const fits = (E, F, W, run) => E.every((x, i) => x + rgt(F[i]) <= W - 6 && x + run <= W - HW - 44 - 16);
  // the roomiest level that fits the box; a narrow screen keeps every name and slides the drawing sideways instead
  const levels = bw < 760 ? LEVELS.slice(0, 2) : LEVELS;
  let W = bw, run = runAt(bw), F = null, E = null;
  for (const L of levels) { const f = feet(L), e = earliest(f); if (fits(e, f, W, run)) { F = f; E = e; break; } }
  if (!F) { // nothing fits: the last level, on a drawing wide enough for it, slid sideways inside its box
    F = feet(levels[levels.length - 1]); E = earliest(F);
    W = Math.ceil(Math.max(bw, ...E.map((x, i) => Math.max(x + rgt(F[i]) + 6, x + rmax + 16 + HW + 44))));
    run = runAt(W); }
  const right = W - HW - 44, x0 = E[0], N = F.length;
  // spread the tightest packing to fill the room: every gap grows by the same factor, so nothing that cleared still touches
  let k = Infinity;
  E.forEach((x, i) => { if (x > x0) k = Math.min(k, (Math.min(W - 6 - rgt(F[i]), right - 16 - run) - x0) / (x - x0)); });
  if (!isFinite(k) || k < 1) k = 1;
  const X = E.map(x => x0 + (x - x0) * k);
  // then ease each rib toward the middle of its two neighbours on the other side, inside what its own neighbours allow,
  // so the ribs keep alternating along the spine instead of meeting it in pairs
  const least = i => Math.max(6 + lft(F[i]), X[i - 1] + TICK, i > 1 ? X[i - 2] + need(F[i - 2], F[i]) : -1e9);
  const most = i => Math.min(W - 6 - rgt(F[i]), right - 16 - run, X[i + 1] - TICK, i < N - 2 ? X[i + 2] - need(F[i], F[i + 2]) : 1e9);
  for (let pass = 0; pass < 40; pass++) for (let i = 1; i < N - 1; i++) X[i] = Math.min(Math.max((X[i - 1] + X[i + 1]) / 2, least(i)), Math.max(least(i), most(i)));
  box.parentElement.classList.toggle("slides", W > bw);
  svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.style.width = W > bw ? W + "px" : "";
  svg.textContent = "";
  svg.appendChild(el("line", {class:"spine", x1:left - 10, y1:SP, x2:right + 4, y2:SP}));
  let built = -1; jobs.forEach((j, i) => { if (isDone(j)) built = i; });
  if (built >= 0) { const bxb = X[built] + run;
    svg.appendChild(el("line", {class:"spine built", x1:left - 10, y1:SP, x2:bxb, y2:SP}));
    svg.appendChild(el("circle", {class:"builtdot", cx:bxb, cy:SP, r:6})); }
  svg.appendChild(el("path", {class:"spinehead", d:"M" + (right + 2) + "," + (SP - 11) + " L" + (right + 18) + "," + SP + " L" + (right + 2) + "," + (SP + 11) + " Z"}));
  const hx = right + 18, hy = SP - HH / 2, hg = el("g", {class:"head"});
  hg.appendChild(el("title", {}, "The head: " + D.head));
  hg.appendChild(el("rect", {class:"headbox", x:hx, y:hy, width:HW, height:HH}));
  hg.appendChild(el("path", {class:"headhaz", d:"M" + (hx + 1) + "," + (hy + 5) + " H" + (hx + HW - 1)}));
  hg.appendChild(el("text", {class:"headt" + (D.topped ? " sm" : ""), x:hx + HW / 2, y:SP + 10, "text-anchor":"middle"}, D.topped ? "TOPPED OUT" : "THE HEAD"));
  hg.appendChild(el("text", {class:"headn", x:hx + HW / 2, y:SP + 29, "text-anchor":"middle"}, D.done + " of " + n + " done"));
  svg.appendChild(hg);
  ribs = [];
  jobs.forEach((j, i) => {
    const up = i % 2 === 0, d = up ? -1 : 1, tx = X[i], bx = tx + run, ty = SP + d * rise, isnext = NX.indexOf(j.id) >= 0, f = F[i];
    const g = el("g", {class:"rib " + j.state + (isnext ? " next" : ""), tabindex:"0", role:"button", "aria-label": j.id + " " + j.title + ", " + (isnext ? "next, " : "") + LABEL[j.state]});
    g.appendChild(el("title", {}, j.id + " · " + j.title));
    g.appendChild(el("line", {class:"tick", x1:bx, y1:SP - 7, x2:bx, y2:SP + 7}));
    const dp = "M" + bx + "," + SP + " L" + tx + "," + ty;
    if (isnext) g.appendChild(el("path", {class:"ribcase", d:dp}));
    g.appendChild(el("path", {class:"ribl", d:dp}));
    (j.twigs || []).forEach((t, k) => { const q = (k + 1) / 4, qx = bx - run * q, qy = SP + d * rise * q;
      g.appendChild(el("line", {class:"twl", x1:qx, y1:qy, x2:qx + 14, y2:qy})); });
    const cw = f.cw, cy = up ? ty - 22 : ty + 2;
    g.appendChild(el("rect", {class:"chipsh", x:tx - cw / 2 + 4, y:cy + 4, width:cw, height:22}));
    g.appendChild(el("rect", {class:"chip", x:tx - cw / 2, y:cy, width:cw, height:22}));
    g.appendChild(el("text", {class:"chipt", x:tx, y:cy + 15.5, "text-anchor":"middle"}, f.label));
    if (j.tags) g.appendChild(el("text", {class:"ribtags", x:tx - 6, y:up ? ty + 18 : ty - 3, "text-anchor":"end"}, j.tags));
    f.lines.forEach((ln, k) => g.appendChild(el("text", {class:"ribname", x:tx, "text-anchor":"middle",
      y: up ? cy - 8 - 16 * (f.lines.length - 1 - k) : cy + 40 + 16 * k}, ln)));
    g.addEventListener("click", () => pick(i, true));
    g.addEventListener("keydown", e => keys(e, i));
    g.dataset.x = tx; svg.appendChild(g); ribs.push(g);
  });
  if (slot) { const up = n % 2 === 0, tx = X[n], bx = tx + run, ty = SP + (up ? -1 : 1) * rise;
    svg.appendChild(el("path", {class:"nextl", d:"M" + bx + "," + SP + " L" + tx + "," + ty}));
    svg.appendChild(el("text", {class:"nextt", x:tx, y:up ? ty - 6 : ty + 16, "text-anchor":"middle"}, "next: not chosen")); }
  if (ribs[cur]) { ribs[cur].classList.add("on"); svg.appendChild(ribs[cur]); }
  if (refocus >= 0 && ribs[refocus]) ribs[refocus].focus({preventScroll:true});
}
// Enter or Space opens a job; on a rib or the number tape, the arrow keys, Home and End step through the jobs
function keys(e, i, tape){
  if (e.key === "Enter" || e.key === " ") { if (!tape) { e.preventDefault(); pick(i, true); } return; }
  const to = e.key === "ArrowRight" ? Math.min(n - 1, i + 1) : e.key === "ArrowLeft" ? Math.max(0, i - 1) : e.key === "Home" ? 0 : e.key === "End" ? n - 1 : -1;
  if (to < 0) return;
  e.preventDefault(); pick(to, false);
  const t = tape ? chips[to] : ribs[to]; if (t) t.focus({preventScroll:true});
}
function pick(i, go){ if (go && $("jobfold")) $("jobfold").open = true;
  cur = i; const j = jobs[i];
  ribs.forEach((g, k) => g.classList.toggle("on", k === i));
  if (ribs[i]) { const f = document.activeElement === ribs[i]; svg.appendChild(ribs[i]); if (f) ribs[i].focus({preventScroll:true});
    if (box.scrollWidth > box.clientWidth) box.scrollLeft = Math.max(0, +ribs[i].dataset.x - box.clientWidth / 2); }
  chips.forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));
  cards.forEach((c, k) => { c.hidden = k !== i; });
  document.querySelectorAll(".cr[data-job]").forEach(r => r.classList.toggle("on", r.dataset.job === j.id));
  $("fsel").textContent = j.id + " · " + j.title;
  $("prev").disabled = i === 0; $("nextb").disabled = i === n - 1; $("jpos").textContent = (i + 1) + " of " + n;
  if (go) {
    if (/^[A-Za-z0-9._~-]+$/.test(j.id)) { try { history.replaceState(null, "", "#" + j.id); } catch (e) {} }
    $("cards").scrollIntoView({block:"nearest", behavior: still ? "auto" : "smooth"});
  }
}
function hook(e, i){ e.setAttribute("role", "button"); e.tabIndex = 0;
  e.addEventListener("click", () => pick(i, true));
  e.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(i, true); } }); }
chips.forEach((b, i) => { b.addEventListener("click", () => pick(i, true)); b.addEventListener("keydown", e => keys(e, i, true)); });
// a "waits on" plate opens the job it names, not the row it sits in
document.querySelectorAll("a.wj").forEach(a => { const i = jobs.findIndex(j => j.id === a.dataset.go);
  a.addEventListener("click", e => { e.stopPropagation(); if (i >= 0) { e.preventDefault(); pick(i, true); } });
  a.addEventListener("keydown", e => e.stopPropagation()); });
document.querySelectorAll("[data-job]").forEach(r => { const i = jobs.findIndex(j => j.id === r.dataset.job); if (i >= 0) hook(r, i); });
$("jnav").hidden = false;
$("prev").addEventListener("click", () => cur > 0 && pick(cur - 1, false));
$("nextb").addEventListener("click", () => cur < n - 1 && pick(cur + 1, false));
draw(); pick(cur, false);
// the widths are measured in the page's fonts: draw again whenever more of them finish loading
if (document.fonts) { const again = () => { draw(); pick(cur, false); }; document.fonts.ready.then(again); document.fonts.addEventListener("loadingdone", again); }
// redrawn when the box changes width (a resize, or fonts and a frame settling), never on a height-only change
let rt, lw = box.clientWidth; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (box.clientWidth === lw) return; lw = box.clientWidth; draw(); pick(cur, false); }, 120); });
})();
"""

# The job's progress bar. skills/f-board/progress.mjs writes progress.js beside board.html (`window.TOPPING_PROGRESS`);
# the page loads it by a script tag, because a file:// page can't fetch JSON. Only a page opened from disk asks for
# it, so the published page requests nothing. No file, or a file for another job: the placeholder stays hidden.
PROGRESS_JS = r"""
(function(){
if (location.protocol !== "file:") return;
function mk(t, c, x){ var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
function two(n){ return ("0" + n).slice(-2); }
function draw(p){
  if (!p || p.bar === false || typeof p.percent !== "number" || !Array.isArray(p.steps)) return;
  document.querySelectorAll(".prog").forEach(function(el){
    if (el.getAttribute("data-run") !== p.job) return;
    var w = {}; (p.bands || []).forEach(function(b){ w[b.name] = b.of ? b.weight / b.of : 0; });
    var d = new Date(p.time), when = p.as_of || "";
    if (!isNaN(d) && d.toDateString() !== new Date().toDateString()) when = d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()) + " " + when;
    var head = mk("div", "pghead");
    head.appendChild(mk("b", "", p.percent + "%"));
    head.appendChild(mk("span", "", (p.label || "share of steps done") + " · as of " + when + (el.getAttribute("data-lane") ? " · this machine's lane only" : "")));
    var bar = mk("div", "pgbar"); bar.setAttribute("aria-hidden", "true");
    p.steps.forEach(function(s){ var i = mk("i", "pg-" + s.state); i.style.flex = String(w[s.band] || 1); bar.appendChild(i); });
    el.appendChild(head); el.appendChild(bar);
    var c = p.counts || {}, t = p.tasks || {}, bits = [];
    if (t.total) bits.push("task " + t.done + " of " + t.total + (p.repairs ? " (+" + p.repairs + (p.repairs === 1 ? " repair)" : " repairs)") : ""));
    bits.push("verified " + (c.verified || 0)); bits.push("recorded " + (c.recorded || 0));
    if (c.unchecked) bits.push("unchecked " + c.unchecked);
    el.appendChild(mk("p", "pgnote", bits.join(" · ")));
    if (p.stopped) el.appendChild(mk("p", "pgflag pg-failed", "stopped · " + p.stopped));
    p.steps.forEach(function(s){ if (s.state === "stale" || s.state === "failed") el.appendChild(mk("p", "pgflag pg-" + s.state, s.state + " · " + s.label + (s.why ? ": " + s.why : ""))); });
    el.hidden = false;
  });
}
var s = document.createElement("script"); s.src = "progress.js";
s.onload = function(){ try { draw(window.TOPPING_PROGRESS); } catch (e) {} };
s.onerror = function(){};
document.head.appendChild(s);
})();
"""


def logo_uri(path):
    """The hard hat as a data: URI (pages stay single-file); '' when the file is missing."""
    try:
        return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode("ascii")
    except OSError:
        return ""


def builder_tally(jobs):
    """One footer line: which builder took how many jobs, and how the difficulty ratings held."""
    by = {}
    for b in jobs:
        if b.get("builders"):
            by[b["builders"][-1]] = by.get(b["builders"][-1], 0) + 1
    sw = sum(1 for b in jobs if swapped(b))
    checks = {}
    for b in jobs:
        if b.get("difficulty_check"):
            checks[b["difficulty_check"]] = checks.get(b["difficulty_check"], 0) + 1
    parts = []
    if by:
        parts.append("Builders: " + ", ".join(f'{k} {by[k]} job{"s" if by[k] != 1 else ""}' for k in BUILDERS if k in by)
                     + (f" ({sw} swapped)" if sw else ""))
    if checks:
        parts.append("difficulty checks: " + ", ".join(f"{CHECK_LABEL[k]} {checks[k]}" for k in CHECKS if k in checks))
    return " · ".join(parts)


_CV = None   # the commission view of the page being rendered (commission_view.View), or None


def commission_for(board_path, board):
    """The commission a board names (project.commission), loaded for the page, or None."""
    if not (board.get("project") or {}).get("commission"):
        return None
    import commission_view
    return commission_view.load(board_path, board)


def check_serves(old, new, cctx):
    """A job's serves names goals the commission has, when the board names one that can be read."""
    try:
        known = {g["id"] for g in cctx["data"]["goals"]}
    except (TypeError, KeyError):
        return   # no commission, or one that can't be read: the page shows it in Needs you
    before = {b["id"]: b.get("serves") for b in old["jobs"]}
    for b in new["jobs"]:
        missing = [i for i in (b.get("serves") or []) if i not in known]
        if missing and b.get("serves") != before.get(b["id"]):
            have = ", ".join(str(i) for i in sorted(known)) or "none yet"
            raise Usage(f"--goals {','.join(str(i) for i in missing)}: the commission has no such goal (its goals: {have})")


def held_now(b, st):
    return bool(_CV) and st == "in-progress" and b["id"] in _CV.held


def render(board, standalone=False, commission=None, now=None):
    """One page that answers, top to bottom: where is this going (the head), what needs the owner, what's
    happening now, how far along (the spine), each job (its card), every job (the list). Nothing is cut short
    except a rib's name on the drawing, whose full name is on its card and in the list."""
    global _CV
    cvm = None
    _CV = None
    if commission is not None:
        import commission_view as cvm
        _CV = cvm.View(commission, board, now)
    jobs, nset = board["jobs"], next_ids(board)
    by_id = {b["id"]: b for b in jobs}
    nxt = min(nset) if nset else None   # the one the page may open on; every next is marked
    count = {s: 0 for s in SHOWN}
    for b in jobs:
        count[shown_state(b, by_id)] += 1
    project = board["project"]
    nb = by_id.get(nxt)
    done = count["merged"] + count["resolved"]
    # the job the page opens on: the one in progress, else the next one, else the latest done
    start = next((i for i, b in enumerate(jobs) if shown_state(b, by_id) == "in-progress"), None)
    if start is None and nxt in by_id:
        start = [b["id"] for b in jobs].index(nxt)
    if start is None:
        start = max((i for i, b in enumerate(jobs) if shown_state(b, by_id) in DONE), default=0)
    segs = "".join(f'<i class="{shown_state(b, by_id)}{" isnext" if b["id"] in nset else ""}" title="{esc(b["id"])} · {esc(LABEL[shown_state(b, by_id)])}"></i>' for b in jobs)
    gauge = (f'<div class="gauge"><div class="gnum"><b>{done}</b><span>/ {len(jobs)} done</span></div>'
             f'<div class="gbar" aria-hidden="true">{segs}</div></div>')
    held_n = sum(1 for b in jobs if held_now(b, shown_state(b, by_id)))
    shown_n = dict(count, **{"in-progress": count["in-progress"] - held_n})
    status = (f'<span class="s-in-progress"><b>{held_n}</b> held for you</span>' if held_n else "") + "".join(
        f'<span class="s-{st}"><b>{shown_n[st]}</b> {word}</span>' for st, word in
        (("in-progress", "in progress"), ("ready", "ready"), ("blocked", "blocked"), ("decision", "to decide")) if shown_n[st])

    # 1 · the head
    head = project["head"]
    cm_on = bool(_CV) and not _CV.error
    head_lbl = "This board's finish line · part of the commission's goal" if cm_on else "The head · what done means"
    hs = [f'<div class="lbl">{head_lbl}</div><p class="ht">{esc(head["outcome"])}</p>']
    if head.get("test"):
        hs.append(f'<p class="hj"><b>Judged by</b>{esc(head["test"])}</p>')
    plesson = project.get("lesson")
    if plesson:
        hs.append(f'<p class="hr"><b>The project\'s rule</b>{esc(plesson["title"])}{(". " + esc(plesson["rule"])) if plesson.get("rule") else ""}</p>')
    head_html = f'<section class="headsign{" cm-slim" if cm_on else ""}" aria-label="The head">{"".join(hs)}</section>'

    # 2 · what needs the owner
    alerts, owed = project.get("alerts") or [], project.get("owed") or []
    asks = [b for b in jobs if shown_state(b, by_id) == "decision"]
    items = ([f'<li class="need alert"><b>Alert</b><span>{esc(a)}</span></li>' for a in alerts]
             + [f'<li class="need dec" data-job="{esc(b["id"])}"><b>Decide · {esc(b["id"])}</b><span><span class="nt">{esc(b["title"])}.</span> {esc(b.get("decision") or "")}'
                f'{cvm.unblocks(_CV, b["id"]) if _CV else ""}</span></li>' for b in asks]
             )
    owed_items = [f'<li class="need owed"><b>Owed</b><span>{esc(o)}</span></li>' for o in owed]
    # a job about to run (in progress, ready, or next) that needs the owner, a screen, a browser or a login set up first
    setup = [b for b in jobs if shown_state(b, by_id) not in DONE and (shown_state(b, by_id) in ("in-progress", "ready") or b["id"] in nset)
             and any(attention(r) for r in b.get("requires", [])) and shown_state(b, by_id) != "in-progress"]   # a job at work has what it needs
    items += [f'<li class="need setup" data-job="{esc(b["id"])}"><b>Set up · {esc(b["id"])}</b><span><span class="nt">{esc(b["title"])}.</span> '
              f'Before it runs: {tag_html([r for r in b["requires"] if attention(r)])}</span></li>' for b in setup]
    cm_rows = cvm.needs_rows(_CV) if _CV else []
    items = cm_rows + items
    n_need = len(alerts) + len(asks) + len(setup) + len(cm_rows)
    needs_id = ' id="needs-you"' if _CV else ""
    needs_html = (f'<section class="box"{needs_id} aria-label="Needs you"><div class="lbl">Needs you <b>· {n_need or "nothing"}</b></div>'
                  + (f'<ul class="needs">{"".join(items)}</ul>' if items else '<p class="calm">Nothing waits on you.</p>') + '</section>')

    # 3 · what's happening now
    run = next((b for b in jobs if shown_state(b, by_id) == "in-progress"), None)

    def prog(b, lane=None):
        # where the page draws the job's progress bar from progress.js; hidden, and it stays so without that file
        if not b.get("run"):
            return ""
        lane_attr = f' data-lane="{esc(lane)}"' if lane else ""
        return f'<div class="prog" data-run="{esc(b["run"])}"{lane_attr} hidden></div>'
    if lanes_on(board) and not board.get("topped_out"):
        rows = []
        for lane in LANE_NAMES:
            cur = next((b for b in jobs if stored(b) == "in-progress" and b.get("lane") == lane), None)
            res = next((b for b in jobs if (b.get("reserved") or {}).get("lane") == lane), None)
            if cur:
                meta = " · ".join(x for x in (cur.get("run"), cur.get("pr") and f'PR {cur["pr"]}') if x)
                rows.append(f'<div class="nowrow" data-job="{esc(cur["id"])}"><span class="ck">{esc(cur["id"])}</span><span class="nt">Lane {lane}: {esc(cur["title"])}</span>'
                            f'<span class="nm">in progress{(" · " + esc(meta)) if meta else ""}</span>{prog(cur, lane)}</div>')
            if res:
                rows.append(f'<div class="nowrow next" data-job="{esc(res["id"])}"><span class="ck">{esc(res["id"])}</span><span class="nt">Lane {lane}: {esc(res["title"])}</span>'
                            f'<span class="nm">reserved · {esc(res["reserved"]["run"])}</span></div>')
            if not cur and not res:
                rows.append(f'<p class="calm">Lane {lane}: no job running, none reserved.</p>')
        now = "".join(rows)
        run = True   # the lane rows say what's next
    elif run:
        meta = " · ".join(x for x in (run.get("run"), run.get("pr") and f'PR {run["pr"]}') if x)
        held = held_now(run, "in-progress")
        now = (f'<div class="nowrow{" cm-wait" if held else ""}" data-job="{esc(run["id"])}"><span class="ck">{esc(run["id"])}</span><span class="nt">{esc(run["title"])}</span>'
               f'<span class="nm">{"held for you" if held else "pull request open, last checks" if run.get("pr") else "being built"}</span>{prog(run)}</div>'
               + (f'<p class="plain">{esc(run["summary"])}</p>' if run.get("summary") else "")
               + (f'<p class="small">{esc(meta)}</p>' if meta else ""))
    elif board.get("topped_out"):
        t = board["topped_out"]
        now = f'<p class="stand">Topped out {esc(t["date"])} · {len(t.get("carried", []))} carried over.</p>'
    else:
        now = '<p class="calm">No job running.</p>'
    if not run and not board.get("topped_out"):
        now += (f'<div class="nowrow next" data-job="{esc(nb["id"])}"><span class="ck">{esc(nb["id"])}</span><span class="nt">{esc(nb["title"])}</span>'
                f'<span class="nm">next · {esc(LABEL[shown_state(nb, by_id)])}</span></div>' if nb else '<p class="stand">Next: not chosen.</p>')
    now_html = f'<section class="box" aria-label="Now"><div class="lbl">Now</div>{now}</section>'
    detail_html, track_html = cvm.detail(_CV) if _CV else ("", "")

    # the first thing read: how it goes, in words
    later = [b for b in jobs if b.get("later") and shown_state(b, by_id) not in DONE]
    blocked = count["blocked"] - sum(1 for b in later if shown_state(b, by_id) == "blocked")
    if cm_on:
        word, tone = cvm.verdict(_CV, n_need)
    elif board.get("topped_out"):
        word, tone = "Finished", "ok"
    elif n_need:
        word, tone = "Waiting for you", "wait"
    else:
        word, tone = ("Going well", "ok") if run else ("Ready for the next job" if nb else "No next job chosen", "calm")
    parts = [f"<b>{done} of {len(jobs)}</b> jobs done"]
    parts += [f"<b>{n}</b> {w}" for n, w in ((held_n, "held for you"), (count["in-progress"] - held_n, "being finished now" if done + len(later) + count["in-progress"] == len(jobs) else "being built now"),
                                             (count["ready"] - sum(1 for b in later if shown_state(b, by_id) == "ready"), "ready to start"),
                                             (blocked, "waiting for other jobs"), (count["decision"], "for you to decide"), (len(later), "put off")) if n]
    heard = _CV.data.get("last_heard") if cm_on else None
    closed = _CV.s["closed"] if cm_on else None
    if closed:
        parts.append(f'walked <b>{esc(closed["walked"])}</b>' + (f' · next <b>{esc(closed["next"])}</b>' if closed.get("next") else ""))
    glance_html = (f'<section class="glance {tone}" aria-label="At a glance"><p class="gv"><i aria-hidden="true"></i><span>{esc(word)}</span></p><p class="gs">{" · ".join(parts)}</p>'
                   + (cvm.heard_html(_CV) if heard else "") + '</section>')

    # 4 · the spine
    chips = "".join(f'<button type="button" class="jc {shown_state(b, by_id)}{" isnext" if b["id"] in nset else ""}" id="jc-{esc(b["id"])}" '
                    f'aria-pressed="{str(i == start).lower()}" aria-label="{esc(b["id"])} {esc(b["title"])}, {"next, " if b["id"] in nset else ""}{esc(LABEL[shown_state(b, by_id)])}">{esc(b["id"])}</button>' for i, b in enumerate(jobs))
    spine_html = (f'<section class="fishwrap" aria-label="The spine">'
                  f'<div class="fishbar"><div class="plate">Fishbone <b>· {len(jobs)} job{"s" if len(jobs) != 1 else ""} to the head</b></div>'
                  f'<div class="leg"><span class="l-done"><i></i>merged / decided<b>{done}</b></span><span class="l-run"><i></i>in progress<b>{count["in-progress"]}</b></span>'
                  f'<span class="l-ready"><i></i>ready<b>{count["ready"]}</b></span><span class="l-blocked"><i></i>{"put off" if later and not blocked else "blocked"}<b>{count["blocked"]}</b></span>'
                  f'<span class="l-decision"><i></i>to decide<b>{count["decision"]}</b></span><span class="l-next"><i></i>next</span></div>'
                  f'<span class="fsel" id="fsel" aria-live="polite">{esc(jobs[start]["id"])} · {esc(jobs[start]["title"])}</span></div>'
                  f'<p class="slide" aria-hidden="true">Slide the drawing sideways: the head is at its right end.</p>'
                  f'<div class="scroll" tabindex="-1">{fishbone(board, by_id)}</div>'
                  f'<div class="chips" style="--n:{len(jobs)}" role="group" aria-label="Jobs in board order">{chips}</div></section>')

    # 5 · the job cards: all in the page; the script shows the selected one
    cards_html = (f'<section class="cards" id="cards" aria-label="Job card" aria-live="polite">'
                  f'<div class="jnav" id="jnav" hidden><div class="plate">Job card</div><div class="jbtns"><button type="button" id="prev">← earlier</button>'
                  f'<span class="jpos" id="jpos">{start + 1} of {len(jobs)}</span><button type="button" id="nextb">later →</button></div></div>'
                  f'{"".join(job_detail(i, b, by_id, nset) for i, b in enumerate(jobs))}</section>')

    # 6 · every job
    list_html = f'<section aria-label="All jobs" class="list"><div class="plate">All jobs <b>· {len(jobs)}</b></div>{job_rows(jobs, by_id, nset)}</section>'

    def fold(title, n, html):
        return f'<details class="fold"><summary>{title}{f" <b>· {n}</b>" if n else ""}</summary><div class="foldin">{html}</div></details>' if html else ""
    job_fold = (f'<details class="fold" id="jobfold"><summary>Job details <b>· choose a job in the drawing</b></summary>{cards_html}</details>')
    folds = (fold("What done means, in full", 0, head_html + (f'<p class="stand">{esc(project["standfirst"])}</p>' if project.get("standfirst") else ""))
             + fold("Owed, and notes for later", len(owed), f'<ul class="needs">{"".join(owed_items)}</ul>' if owed else "")
             + fold("What the Superintendent did", 0, track_html)
             + fold("All jobs", len(jobs), list_html)
             + fold("Standing facts", len(project.get("facts") or []), "".join(f'<p class="stand">{esc(a)}</p>' for a in project.get("facts") or [])))

    # footer
    foot = [f'<p>{"Audit board" if project.get("audit") else "Iteration board" if project.get("mode") == "iteration" else "Project board"} v{esc(board["version"])}'
            f'{(" · " + esc(project["eyebrow"])) if project.get("eyebrow") else ""}{(" · " + esc(project["project_file"])) if project.get("project_file") else ""}</p>']
    sup = board.get("superseded", [])
    if sup:
        foot.append("<p>Split: " + "; ".join(f'{esc(x.get("id"))} {esc(x.get("title", ""))} → {esc(", ".join(x.get("by", [])))} (v{esc(x.get("at_version", "?"))})' for x in sup) + "</p>")
    tally = builder_tally(jobs)
    if tally:
        foot.append(f"<p>{esc(tally)}</p>")
    foot.append(f'<p>Generated from BOARD.json v{esc(board["version"])} by render_board.py. Edit the data, not this page.</p>')
    foot_html = f'<footer class="foot">{"".join(foot)}</footer>'

    data = {"start": start, "label": LABEL, "next": nxt, "nexts": sorted(nset), "topped": bool(board.get("topped_out")),
            "done": done, "head": head["outcome"],
            "jobs": [dict({"id": b["id"], "title": b["title"], "state": shown_state(b, by_id), "twigs": b.get("twigs", [])[:3]},
                          **({"tags": rib_icons(b)} if shown_state(b, by_id) not in DONE and rib_icons(b) else {})) for b in jobs]}
    blob = json.dumps(data, ensure_ascii=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    logo = logo_uri(Path(__file__).with_name("foreman-logo.png"))
    icon = f'<link rel="icon" type="image/png" href="{logo}">' if logo else ""
    mark = f'<img class="mark" src="{logo}" alt="">' if logo else ""
    kick = (f'Topping Out · {"audit board" if project.get("audit") else "iteration board" if project.get("mode") == "iteration" else "project board"}'
            f'{cvm.kick_tag() if _CV and not _CV.error else ""}'
            f'{(" · topped out " + esc(board["topped_out"]["date"])) if board.get("topped_out") else ""} · {esc(board["updated"])}')
    body = f"""<title>{esc(project["title"])}</title>{icon}<script>try{{var t=localStorage.getItem("foreman-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800&family=Big+Shoulders+Stencil+Display:wght@800&family=Martian+Mono:wght@400;500;600&family=Public+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap">
<style>{CSS}{cvm.CSS if _CV else ""}</style>
<div class="wrap">
<header class="bar">
<div class="kick">{mark}<span>{kick}</span><button type="button" class="theme-toggle" data-theme-toggle>Light</button></div>
<div class="barrow"><h1>{esc(project["title"])}</h1><div class="hright">{gauge}</div></div>
</header>
{glance_html}
{needs_html}
{now_html}
{detail_html}{spine_html}
{job_fold}
{folds}
{foot_html}
</div>
<script type="application/json" id="board-data">{blob}</script>
<script>{JS}</script>
<script>if(location.protocol==="file:"){{try{{var k="board-y:"+location.pathname,y=sessionStorage.getItem(k);if(y)scrollTo(0,+y)}}catch(e){{}}setTimeout(function(){{try{{sessionStorage.setItem(k,scrollY)}}catch(e){{}}location.reload()}},60000)}}</script>
<script>{PROGRESS_JS}</script>
<script>(function(){{var r=document.documentElement;function cur(){{var t=r.getAttribute("data-theme");if(t==="light"||t==="dark")return t;return window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";}}document.querySelectorAll("[data-theme-toggle]").forEach(function(b){{function lab(){{var to=cur()==="dark"?"light":"dark";b.textContent=to==="dark"?"Dark":"Light";b.setAttribute("aria-label","Switch to "+to+" mode");b.title="Switch to "+to+" mode";}}lab();b.addEventListener("click",function(){{var n=cur()==="dark"?"light":"dark";r.setAttribute("data-theme",n);try{{localStorage.setItem("foreman-theme",n);}}catch(e){{}}document.querySelectorAll("[data-theme-toggle]").forEach(function(x){{x.dispatchEvent(new Event("relabel"));}});}});b.addEventListener("relabel",lab);}});}})();</script>
"""
    if standalone:
        return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
                + body.replace("</style>", "</style>\n</head><body>", 1) + "</body></html>\n")
    # the fragment says its own encoding, so a server that names none can't garble it
    return '<meta charset="utf-8">' + body


# ---------------------------------------------------------------- io

def show(out, board, asked=False):
    """Open the board in the browser: on its first page and at a topping out, never on routine updates.
    A page that isn't standalone (the artifact fragment) is opened from a standalone copy in the temp folder.
    FOREMAN_BOARD_NO_OPEN=1 turns it off (headless machines); =dry prints what it would open (the tests).
    Never fails the command."""
    mode = os.environ.get("FOREMAN_BOARD_NO_OPEN")
    if mode == "dry":
        print(f"would open {out} in the browser")
        return
    if mode:
        if asked:  # the show command: say so, never a silent exit that reads as "opened"
            print(f"not opened (FOREMAN_BOARD_NO_OPEN is set): {out}")
        return
    try:
        target = out
        if not board.get("publish", {}).get("standalone"):
            import tempfile
            slug = re.sub(r"[^A-Za-z0-9_-]", "-", out.parent.name) or "board"
            target = Path(tempfile.gettempdir()) / f"topping-out-board-{slug}.html"
            with open(target, "w", encoding="utf-8", newline="\n") as fh:  # write_text(newline=) needs Python 3.10
                fh.write(render(board, True, commission_for(out.with_name("BOARD.json"), board)))
        if sys.platform.startswith("win"):
            os.startfile(str(target))
        else:
            import subprocess
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(target)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"opened {target} in the browser")
    except Exception as ex:
        print(f"(could not open the board in a browser: {type(ex).__name__}: {ex}; open {out} yourself)", file=sys.stderr)


def write_atomic(pairs):
    """pairs: [(path, text)]. Write all temps first, then replace in order."""
    temps = []
    try:
        for p, text in pairs:
            tmp = p.with_name(p.name + ".tmp")
            with open(tmp, "w", encoding="utf-8", newline="\n") as fh:  # write_text(newline=) needs Python 3.10
                fh.write(text)
            temps.append((tmp, p))
        for tmp, p in temps:
            os.replace(tmp, p)
    finally:
        for tmp, _ in temps:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass


def init(path, args):
    """Start a board for a project that wasn't cut by /f-schedule: the head and the first job.
    Later jobs come by 'add' (merged ones by 'add --merged'). Refuses to overwrite a board."""
    first_job_opts = ("--ticket", "--footprint", "--est")
    pos, vals, flags = parse(args, ("--title", "--head", "--test", "--job", "--job-title", "--audit") + first_job_opts, ("--iteration",))
    if pos:
        raise Usage(f"unexpected arguments {pos}")
    if path.exists():
        raise Usage(f"{path} already exists; init only starts a new board")
    first = need(vals, "--job")
    if not ID.match(first):
        raise Usage(f"job id {first!r} must be 1-16 letters/digits/._-")
    head = {"outcome": need(vals, "--head")}
    if vals.get("--test"):
        head["test"] = vals["--test"]
    audit = "--audit" in vals
    if audit:
        # an audit board (/f-audit): an iteration board, and its first job is ticketed like every later one
        if not AUDIT_RECORD.search(vals["--audit"].strip()):
            raise Usage(f"--audit is the path of the audit's run record (foreman/audits/AUDIT-<date>.md), got {vals['--audit']!r}")
        missing = [o for o in first_job_opts if not vals.get(o)]
        if missing:
            raise Usage(f"init --audit needs {', '.join(missing)} for its first job: every job on an audit board has a ticket, "
                        f"a footprint and an estimate")
    elif any(o in vals for o in first_job_opts):
        raise Usage("--ticket, --footprint and --est at init are for an audit board (init --audit <run record>); "
                    "on another board, add them with 'add' or /f-schedule")
    job1 = {"id": first, "title": need(vals, "--job-title"), "kind": "build", "state": "open", "needs": [], "notes": []}
    if audit:
        apply_v2_opts(job1, {o: vals[o] for o in first_job_opts})
    board = {"schema": 1,
             "project": dict({"title": need(vals, "--title"), "head": head, "owed": [], "alerts": [], "facts": []},
                             **({"mode": "iteration"} if "--iteration" in flags or audit else {}),
                             **({"audit": vals["--audit"].strip()} if audit else {})),
             "publish": {"local_html": "board.html"}, "version": 1,
             "updated": datetime.date.today().isoformat(), "next": None,
             "jobs": [job1],
             "log": ["v1: board started with init" + (f" (audit board: {vals['--audit'].strip()})" if audit else "")]}
    validate(board)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = path.with_name("board.html")
    write_atomic([(path, json.dumps(board, indent=2, ensure_ascii=False) + "\n")])
    write_atomic([(out, render(board, False))])
    print(f"init: BOARD.json version 1 with job {first}; wrote {out}")
    show(out, board)
    return 0


def env_keys(files):
    """The variable names an env file sets. Only the names are read out; no value is kept or printed."""
    keys = set()
    for f in files:
        try:
            text = Path(f).read_text(encoding="utf-8")
        except OSError:
            raise Usage(f"--env {f}: no such file")
        for ln in text.splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", ln)
            if m and m.group(2).strip().strip("\"'").strip():   # a name with an empty value ("" too) is not set
                keys.add(m.group(1))
    return keys


def preflight(board, path, args):
    """Read-only: can each listed job run here and now? (a night shift's and an autonomous run's pre-flight)"""
    pos, vals, flags = parse(args, ("--machine", "--env"), ("--unattended",))
    ids = [x for p in pos for x in csv(p)]
    if not ids:
        raise Usage("preflight needs one or more job ids")
    machine = set(csv(vals["--machine"])) if "--machine" in vals else None
    if machine is not None:
        bad = [m for m in machine if m not in REQUIRES and not re.match(r"^reach:\S+$", m)]
        if bad:
            raise Usage(f"--machine {bad} is not from {', '.join(REQUIRES)}, reach:<name>")
    files = csv(vals.get("--env"))
    have = env_keys(files) | {k for k, v in os.environ.items() if v}
    skipped = 0
    for i in ids:
        b = job(board, i)
        why, unchecked = [], []
        if "--unattended" in flags and "owner" in machine_req(b):
            why.append("needs the owner present (run it attended)")
        need = sorted(machine_req(b) - {"owner"})
        if machine is None:
            unchecked += need
        elif set(need) - machine:
            why.append(f"this machine lacks {', '.join(sorted(set(need) - machine))}")
        gone = [n for n in logins(b) if n not in have]
        if gone:
            where = "the environment" + (" or " + ", ".join(files) if files else "")
            why.append(f"login{'s' if len(gone) > 1 else ''} {', '.join(gone)} not set in {where}")
        note = f" (not checked: {', '.join(unchecked)}; give --machine)" if unchecked else ""
        if why:
            skipped += 1
            print(f"SKIP {b['id']} {b['title']}: " + "; ".join(why) + note)
        else:
            print(f"RUN {b['id']} {b['title']}" + (": " + ", ".join(tag_text(r) for r in b.get("requires", [])) if b.get("requires") else "") + note)
    return 4 if skipped else 0


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    path = Path(args.pop(0))
    cmd = args.pop(0) if args and not args[0].startswith("--") else "render"
    if cmd == "init":
        return init(path, args)
    if cmd not in ("render", "show", "check", "next", "report", "width", "accuracy", "preflight") and cmd not in EVENTS:
        raise Usage(f"unknown command {cmd!r}; see --help")
    try:
        board = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        raise SpineError([f"BOARD.json is not valid JSON: {ex}"])
    validate(board)
    out = path.with_name(board.get("publish", {}).get("local_html", "board.html"))
    if cmd == "width":
        _, vals, _ = parse(args, ("--lanes",))
        if vals.get("--lanes", "2") != "2":
            raise Usage("--lanes: the design is for exactly two lanes")
        for w in WARNINGS:
            print("WARNING:", w, file=sys.stderr)
        print("\n".join(width_report(board)))
        return 0
    if cmd == "preflight":
        return preflight(board, path, args)
    if cmd == "accuracy":
        parse(args, ())
        print("\n".join(accuracy_report(board)))
        return 0
    if cmd == "check":
        pos, vals, _ = parse(args, ("--land",))
        if pos:
            raise Usage(f"unexpected arguments {pos}")
        if "--land" in vals:
            by_id = {b["id"]: b for b in board["jobs"]}
            b = job(board, vals["--land"])
            gates = open_gates(b, by_id)
            if gates:
                named = ", ".join(g + " (" + by_id[g]["title"] + ")" for g in gates)
                raise Usage(f"job {b['id']} may not land yet: its gate {named} is not merged or resolved")
            print(f"LAND OK: job {b['id']} has no open gate")
            return 0
        for w in WARNINGS:
            print("WARNING:", w, file=sys.stderr)
        top = board.get("topped_out")
        print("BOARD OK:", len(board["jobs"]), "jobs, version", board["version"],
              f"TOPPED OUT {top['date']}, carried over: {', '.join(top.get('carried', [])) or 'none'}" if top else f"next = {board.get('next') or 'not chosen'}")
        return 0
    if cmd == "report":
        parse(args, ())
        top = board.get("topped_out")
        if not top:
            raise Usage("report is for a topped-out board (render_board.py BOARD.json topout first)")
        by_id = {b["id"]: b for b in board["jobs"]}
        done = [b for b in board["jobs"] if stored(b) in DONE]
        out = [f"## What was built (from BOARD.json v{board['version']}, topped out {top['date']})", "",
               "| Job | Title | State | PR | Merge | Run |", "|---|---|---|---|---|---|"]
        for b in done:
            out.append(f"| {b['id']} | {b['title']} | {stored(b)} | {b.get('pr') or ''} | {b.get('merge') or ''} | {b.get('run') or ''} |")
        out += ["", f"{len(done)} job{'' if len(done) == 1 else 's'} done, {len(top.get('carried', []))} carried over. "
                f"Head reached: {top.get('head_reached') or 'not recorded'}.", "", "## Carried over: jobs not built", ""]
        out += [f"- **{c}** {by_id[c]['title']} ({stored(by_id[c])}){': ' + by_id[c]['decision'] if by_id[c].get('decision') else ''}"
                for c in top.get("carried", []) if c in by_id] or ["- none"]
        out += ["", "## Carried over: owed items (word for word from the board)", ""]
        out += [f"- {o}" for o in board["project"].get("owed", [])] or ["- none"]
        print("\n".join(out))
        return 0
    if cmd == "next":
        pos, vals, _ = parse(args, ("--after-close", "--lane"))
        if pos:
            raise Usage(f"unexpected arguments {pos}")
        if "--lane" in vals:
            lane = vals["--lane"]
            if not lanes_on(board) or lane not in LANE_NAMES:
                raise Usage("next --lane A|B is for a board with lanes (project.lanes)")
            if board.get("topped_out"):
                print("topped out: no next job on this board")
                return 0
            ids = after_close(board, vals["--after-close"]) if "--after-close" in vals else [b["id"] for b in eligible(board)]
            by_id = {b["id"]: b for b in board["jobs"]}
            shown = 0
            for i in ids:
                why = lane_refusal(board, by_id[i], lane)
                if why is None:
                    print(i, "-", by_id[i]["title"])
                    shown += 1
            if not shown:
                print(f"no job Lane {lane} can take now (nothing ready that the other lane doesn't hold or overlap, and its machine can run)")
            return 0
        if board.get("topped_out"):
            print(f"topped out on {board['topped_out']['date']}: no next job on this board (the next head gets a new board)")
            return 0
        if "--after-close" in vals:
            ids = after_close(board, vals["--after-close"])
            by_id = {b["id"]: b for b in board["jobs"]}
            el = [by_id[i] for i in ids]
        else:
            el = eligible(board)
        if not el:
            print("no eligible job (nothing ready with all needs merged or decided)")
        for b in el:
            print(b["id"], "-", b["title"])
        return 0
    if cmd == "show":
        parse(args, ())
        if not out.exists():
            raise Usage(f"{out.name} doesn't exist yet: run render first")
        show(out, board, asked=True)  # never writes board.html, so a tracked page stays clean (a night shift's end)
        return 0
    if cmd == "render":
        _, _, flags = parse(args, (), ("--standalone",))
        standalone = "--standalone" in flags or bool(board.get("publish", {}).get("standalone"))
        first = not out.exists()
        write_atomic([(out, render(board, standalone, commission_for(path, board)))])
        print("wrote", out)
        if first:
            show(out, board)  # a new board's first page (e.g. /f-schedule's first render)
        return 0
    if board.get("topped_out"):
        raise Usage(f"this board topped out on {board['topped_out']['date']} (version {board['topped_out']['version']}); it is the project's record now. The next head gets a new board in its own foreman/projects/<new slug>/ (/f-schedule, or init --iteration)")
    new = copy.deepcopy(board)
    EVENTS[cmd](new, args)
    validate(new)
    cctx = commission_for(path, new)
    check_serves(board, new, cctx)
    page = render(new, bool(new.get("publish", {}).get("standalone")), cctx)
    first = not out.exists()
    # BOARD.json is authoritative: commit it first. The page is derived: if writing it
    # fails, the event stands and `render` reconciles the page later (exit 4).
    write_atomic([(path, json.dumps(new, indent=2, ensure_ascii=False) + "\n")])
    try:
        write_atomic([(out, page)])
    except Exception as ex:
        print(f"RENDER PENDING: BOARD.json is at version {new['version']} but {out.name} was not written "
              f"({type(ex).__name__}: {ex}). Fix the cause, then run: render_board.py {path.name}", file=sys.stderr)
        return 4
    for w in WARNINGS:
        print("WARNING:", w, file=sys.stderr)
    print(f"{cmd}: BOARD.json now version {new['version']}; wrote {out}")
    if first or cmd == "topout":
        show(out, new)  # a first page, or a topping out: the frozen board is the project's record
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except SpineError as ex:
        for m in ex.errors:
            print("BOARD ERROR:", m, file=sys.stderr)
        sys.exit(1)
    except Usage as ex:
        print("USAGE ERROR:", ex, file=sys.stderr)
        sys.exit(2)
    except Exception as ex:
        print(f"CRASH: {type(ex).__name__}: {ex}", file=sys.stderr)
        sys.exit(3)
