#!/usr/bin/env python3
"""commission.py: owns a commission's COMMISSION.json (Superintendent-Playbook.md). Python 3.9+, stdlib only.

Every change is one event, run with the values a command printed, never typed from memory. The board page reads the
file (skills/f-board/render_board.py); every sentence it shows comes from a field here, and every status is computed
here, never stored.

  python commission.py <COMMISSION.json> init --slug S --name N --charter PATH --commit SHA --approved DATE --outcome TEXT
                                                [--stall-after 3] [--quiet-after 120]
  python commission.py <file> goal --id N --name NAME --how TEXT --unit UNIT --better higher|lower --start V --target V
  python commission.py <file> amend --commit SHA --approved DATE [--outcome TEXT] [--stall-after N]
                                                               the owner changed the charter: it waits for a new grant
  python commission.py <file> amend --cancel                   back to what the last grant covered
  python commission.py <file> take-out --goal N --why TEXT     the owner leaves a goal for later (`goal --id N` brings it back)
  python commission.py <file> budget extras|testing --limit USD [--check-at 0.5,0.75]      0: nothing may be spent, any spend is a stop
  python commission.py <file> grant [--at ISO]                 the owner's grant was used: state working
  python commission.py <file> heard [--at ISO]                 the Superintendent is alive (the recovery and job closes)
  python commission.py <file> measure --goal N --job J --value V (--merged | --branch) --evidence PATH [--at ISO]
  python commission.py <file> waits-on --goal N --job J --text TEXT          a goal waits on a job (e.g. a decision)
  python commission.py <file> clear-waits-on --goal N --job J
  python commission.py <file> add-job --job J --serves 1,2 --why TEXT
  python commission.py <file> split --job J --into a,b --why TEXT
  python commission.py <file> merged --job J --sha SHA [--at ISO]  the Superintendent merged J: its branch results count
  python commission.py <file> spend extras|testing --spent USD --reserved USD
  python commission.py <file> wait held --job J --pr N [--url U] --deferral TEXT ... --answer-in TEXT [--compact TEXT]
  python commission.py <file> wait call --topic T --text TEXT --recommendation TEXT --answer-in TEXT --meanwhile TEXT [--goal N]
  python commission.py <file> wait stop --text TEXT
  python commission.py <file> clear --id ID                    an item the owner answered
  python commission.py <file> drift --job J --text TEXT
  python commission.py <file> reset [--recovered]              a compaction, and whether the recovery ran
  python commission.py <file> restart                          a planned restart
  python commission.py <file> audit --unguarded N              the guard audit at a job close (0 = clean)
  python commission.py <file> words --count N                  the owner's words log's line count
  python commission.py <file> close (--met | --not-met) --walked DATE --next SLUG|TEXT
                                                               what comes after it: the drafted commission, or it in words
  python commission.py <file> status [--now ISO]               computed statuses, for the Superintendent and the page

Exit codes: 0 ok · 2 bad usage or a refused event (the message says why) · 3 a file error.
"""
import argparse
import copy
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

VERSION = 1
BUDGETS = ("extras", "testing")
STATES = ("ready", "working", "finished")


class Refused(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_time(s):
    try:
        # Python before 3.11 reads no trailing "Z", the form git and the hooks print
        t = datetime.fromisoformat(s[:-1] + "+00:00" if isinstance(s, str) and s.endswith("Z") else s)
    except (TypeError, ValueError):
        raise Refused(f"not an ISO time: {s!r}")
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def at_or_now(a):
    """An event's --at, checked and stored in one form, or now."""
    return parse_time(a.at).isoformat() if getattr(a, "at", None) else now_iso()


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise
    except (OSError, ValueError) as e:
        raise OSError(f"can't read {path}: {e}")
    if not isinstance(data, dict):
        raise Refused(f"{path}: not a commission record (a JSON object)")
    if data.get("version") != VERSION:
        raise Refused(f"{path}: version {data.get('version')!r}, this tool writes {VERSION}")
    return data


def save(path, data):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".commission-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        for k in range(40):  # Windows refuses the swap while another process has the file open
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if k == 39:
                    raise
                time.sleep(0.05)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class Locked:
    """One writer at a time: the Superintendent's commands and the hooks' reset events can run at once."""

    def __init__(self, path):
        self.lock = os.path.abspath(path) + ".lock"

    def __enter__(self):
        until = time.time() + 10
        while True:
            try:
                os.mkdir(self.lock)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.lock) > 5:   # a writer holds it for milliseconds
                        os.rmdir(self.lock)
                        continue
                except OSError:
                    pass
                if time.time() > until:
                    raise OSError(f"{self.lock} is held by another writer")
                time.sleep(0.02)

    def __exit__(self, *exc):
        try:
            os.rmdir(self.lock)
        except OSError:
            pass


def goal_by_id(data, gid):
    for g in data["goals"]:
        if g["id"] == gid:
            return g
    raise Refused(f"no goal {gid}; the charter's goals are {[g['id'] for g in data['goals']]}")


def num(s, what):
    try:
        v = float(s)
    except (TypeError, ValueError):
        raise Refused(f"{what} must be a number, got {s!r}")
    if not math.isfinite(v):
        raise Refused(f"{what} must be a finite number, got {s!r}")
    return v


def clean_num(v):
    return int(v) if float(v).is_integer() else v


# ---------- computed statuses (the page and the Superintendent read these; nothing here is stored) ----------

def toward(goal, a, b):
    """True when b is closer to the target than a, in the goal's direction."""
    return b > a if goal["better"] == "higher" else b < a


def at_target(goal, v):
    return v >= goal["target"] if goal["better"] == "higher" else v <= goal["target"]


def fraction(goal, v):
    span = goal["target"] - goal["start"]
    if span == 0:
        return 1.0
    return max(0.0, min(1.0, (v - goal["start"]) / span))


def goal_status(data, goal):
    """One goal's status, from its measurements. A value counts only once its job is merged; a branch value is
    shown as pending. Rules (Superintendent-Playbook.md and REHEARSAL.md): at target > held for you > not started /
    on a branch > no change (stalled at the charter's number) > moving or fell, against the value before."""
    # A merged value counts from when it became true: a branch value from its job's merge, a value measured after the
    # merge from its own time. Each job keeps only its latest value, in the latest place (a regression measured on an
    # earlier job after a later one merged is the goal's now). Branch values stay as recorded.
    merged_at = {m["job"]: parse_time(m["at"]) for m in data["merged"]}
    when = lambda h: (parse_time(h["merged_at"]) if h.get("merged_at")
                      else max(parse_time(h["at"]), merged_at.get(h["job"], parse_time(h["at"]))))
    latest = {}
    for h in sorted((h for h in goal["history"] if h["merged"]), key=when):
        latest.pop(h["job"], None)
        latest[h["job"]] = h
    merged = list(latest.values())
    branch = [h for h in goal["history"] if not h["merged"]]
    held_jobs = {w.get("job") for w in data["waiting"] if w["kind"] == "held"}
    now = merged[-1]["value"] if merged else None
    out = {"id": goal["id"], "name": goal["name"], "how": goal["how"], "unit": goal["unit"],
           "better": goal["better"], "start": goal["start"], "target": goal["target"], "now": now,
           "fraction": fraction(goal, now) if now is not None else 0.0, "pending": None, "pending_job": None,
           "pending_value": None, "last_job": merged[-1]["job"] if merged else None, "unchanged": 0,
           "waits_on": goal["waits_on"]}
    if branch:
        out.update(pending=fraction(goal, branch[-1]["value"]), pending_job=branch[-1]["job"],
                   pending_value=branch[-1]["value"])
    if now is not None:
        trailing = 0
        for h in reversed(merged):
            if h["value"] != now:
                break
            trailing += 1
        out["unchanged"] = trailing if (trailing == len(merged) and now == goal["start"]) else trailing - 1
    if now is not None and at_target(goal, now):
        status = "at target"
    elif branch and branch[-1]["job"] in held_jobs:
        status = "held for you"
    elif now is None:
        status = "on a branch" if branch else "not started"
    elif out["unchanged"] >= 1:
        n = out["unchanged"]
        status = "stalled" if n >= data["stall_after"] else f"no change ×{n}"
    else:
        before = merged[-2]["value"] if len(merged) >= 2 else goal["start"]
        status = "moving" if toward(goal, before, now) else "fell"
    out["status"] = status
    return out


def state_of(data, now=None):
    if data.get("closed"):
        return "finished"
    if any(w["kind"] == "stop" for w in data["waiting"]):
        return "stopped"
    if data["waiting"] or data.get("amend"):
        return "waiting for you"
    if data["state"] == "ready":
        return "not started"
    return "at work"


def quiet(data, now):
    last = data.get("last_heard")
    if not last or data.get("closed"):
        return False
    minutes = (parse_time(now) - parse_time(last)).total_seconds() / 60
    return minutes > data["quiet_after"]


def budget_line(b):
    used = b["spent"] + b["reserved"]
    return {"limit": b["limit"], "none": bool(b.get("none")), "spent": b["spent"], "reserved": b["reserved"],
            "percent": int(100 * used / b["limit"] + 0.5) if b["limit"] else 0,   # half up, not to even
            "spent_share": b["spent"] / b["limit"] if b["limit"] else 0,
            "reserved_share": b["reserved"] / b["limit"] if b["limit"] else 0,
            "next_check": next((c for c in b["check_at"] if used / b["limit"] < c), None) if b["limit"] else None}


def summary(data, now=None):
    now = now or now_iso()
    goals = [goal_status(data, g) for g in data["goals"]]
    counts = {}
    for g in goals:
        counts[g["status"]] = counts.get(g["status"], 0) + 1
    return {"state": state_of(data), "quiet": quiet(data, now), "goals": goals, "counts": counts,
            "at_target": counts.get("at target", 0), "budgets": {k: budget_line(v) for k, v in data["budgets"].items()},
            "waiting": data["waiting"], "jobs": data["jobs"], "merged": data["merged"], "health": data["health"],
            "taken_out": [{k: g[k] for k in ("id", "name", "why", "out")} for g in data.get("taken_out", [])],
            "closed": data.get("closed"),
            "amend": {k: v for k, v in data["amend"].items() if k != "before"} if data.get("amend") else None}


# ---------- events ----------

def ev_init(path, a):
    if os.path.exists(path):
        raise Refused(f"{path} exists: a commission is started once")
    if a.stall_after < 1 or a.quiet_after < 1:
        raise Refused("--stall-after and --quiet-after must be at least 1")
    data = {"version": VERSION, "slug": a.slug, "name": a.name,
            "charter": {"path": a.charter, "commit": a.commit, "approved": a.approved},
            "outcome": a.outcome, "state": "ready", "granted": None, "last_heard": None,
            "quiet_after": a.quiet_after, "stall_after": a.stall_after, "goals": [],
            "budgets": {b: {"limit": 0, "spent": 0, "reserved": 0, "check_at": [0.5, 0.75]} for b in BUDGETS},
            "jobs": [], "merged": [], "waiting": [], "next_wait": 1,
            "health": {"drift": [], "resets": 0, "recovered": 0, "restarts": 0, "unguarded": 0, "owner_words": 0},
            "closed": None}
    save(path, data)
    return f"started {a.slug}"


def ev_goal(data, a):
    old = next((g for g in data["goals"] if g["id"] == a.id), None)
    away = next((g for g in data.get("taken_out", []) if g["id"] == a.id), None)
    if data["state"] != "ready" and not data.get("amend"):
        raise Refused("goals are fixed once the grant is used; a change is a new charter commit: `amend --commit <sha>`, then the new grant")
    if old and not data.get("amend"):
        raise Refused(f"goal {a.id} exists; goals are fixed by the charter")
    if a.better not in ("higher", "lower"):
        raise Refused("--better is higher or lower")
    start, target = num(a.start, "--start"), num(a.target, "--target")
    if start == target:
        raise Refused("start and target are the same: nothing to measure")
    if toward({"better": a.better}, target, start):
        raise Refused(f"target {a.target} is not on the {a.better} side of start {a.start}")
    if away and not old:   # one that was taken out comes back
        data["taken_out"].remove(away)
        old = {k: v for k, v in away.items() if k not in ("why", "out")}
        data["goals"] = sorted([*data["goals"], old], key=lambda g: g["id"])
    if old:   # an amended goal keeps its measurements
        old.update(name=a.name, how=a.how, unit=a.unit, better=a.better, start=clean_num(start), target=clean_num(target))
        return f"goal {a.id} amended: {a.name}"
    data["goals"].append({"id": a.id, "name": a.name, "how": a.how, "unit": a.unit, "better": a.better,
                          "start": clean_num(start), "target": clean_num(target), "waits_on": [], "history": []})
    return f"goal {a.id}: {a.name}"


def ev_take_out(data, a):
    """The owner leaves a goal for later, or wants it no more. It isn't measured here any longer, so it doesn't hold the end
    up, and it doesn't count as missed. The next commission can take it up."""
    if data["state"] != "ready" and not data.get("amend"):
        raise Refused("goals are fixed once the grant is used; taking one out is a new charter commit: `amend --commit <sha>`, then the new grant")
    g = goal_by_id(data, a.goal)
    if not a.why.strip():
        raise Refused("--why says why it is taken out, in the owner's words")
    data["goals"].remove(g)
    data.setdefault("taken_out", []).append({**g, "why": a.why, "out": now_iso()})
    return f"goal {a.goal} taken out: {g['name']}"


def ev_budget(data, a):
    if data["state"] != "ready" and not data.get("amend"):
        raise Refused("budgets are fixed once the grant is used; raising or changing one is a new charter commit: `amend --commit <sha>`, then the new grant")
    limit = num(a.limit, "--limit")
    if limit < 0:
        raise Refused("a budget's limit is 0 or more")
    used = data["budgets"][a.which]["spent"] + data["budgets"][a.which]["reserved"]
    if limit < used:
        raise Refused(f"{a.which}: {used} is already spent or booked, more than {limit}")
    checks = sorted(num(c, "--check-at") for c in a.check_at.split(",")) if a.check_at else [0.5, 0.75]
    if any(not 0 < c < 1 for c in checks):
        raise Refused("--check-at values are fractions between 0 and 1")
    b = data["budgets"][a.which]
    b["limit"], b["check_at"] = clean_num(limit), checks
    b.pop("none", None)
    if not limit:      # the owner wants nothing spent; without this mark a 0 is a budget nobody has set yet
        b["none"] = True
        return f"budget {a.which}: none, so any spend is a stop"
    return f"budget {a.which}: {limit}"


def ev_grant(data, a):
    if not data["goals"]:
        raise Refused("no goals yet: the charter's goals come first")
    if any(data["budgets"][b]["limit"] <= 0 and not data["budgets"][b].get("none") for b in BUDGETS):
        raise Refused("both budgets need a limit before the grant is used (0 when the owner wants nothing spent)")
    t = at_or_now(a)
    if data.get("amend"):     # the owner's new grant line, naming the amended charter's commit
        am = data.pop("amend")
        data["charter"].setdefault("history", []).append({"commit": am["from"], "until": t})
        data["state"], data["last_heard"] = "working", t
        return f"granted again at {data['charter']['commit']}"
    if data["state"] != "ready":
        raise Refused("the grant is already recorded; a change of charter goes through `amend --commit <sha>` first")
    data["state"], data["granted"], data["last_heard"] = "working", t, t
    return "granted"


def same_commit(x, y):
    x, y = str(x or "").lower(), str(y or "").lower()
    return bool(x and y) and (x.startswith(y) or y.startswith(x))


def ev_amend(data, a):
    """The owner changed the charter: the record pins the new commit, and goals and budgets may change until the
    owner's new grant line is recorded (`grant`). Until then the commission waits for the owner, and records no work.
    A second amend before the grant replaces the first (a typo corrected); --cancel puts back the commit, goals,
    budgets, outcome, approval date and stall count the grant covered, whatever was changed under the amend."""
    if data["state"] == "ready":
        raise Refused("nothing is granted yet: change the charter and its record before the grant")
    open_amend = data.get("amend")
    if a.cancel:
        if not open_amend:
            raise Refused("no amend is open")
        before = open_amend.get("before")
        if before:   # nothing else changes goals or budgets while an amend is open (WHILE_AMENDING)
            data["goals"], data["budgets"], data["taken_out"] = before["goals"], before["budgets"], before.get("taken_out", [])
            data["charter"]["approved"], data["stall_after"] = before["approved"], before["stall_after"]
            data["outcome"] = before.get("outcome", data["outcome"])
        data["charter"]["commit"] = open_amend["from"]
        data.pop("amend")
        return f"amend cancelled: the charter is pinned at {open_amend['from']} again, with the goals and budgets it granted"
    if not a.commit or not re.fullmatch(r"[0-9a-fA-F]{7,40}", a.commit):
        raise Refused(f"--commit is the amended charter's commit, 7 to 40 hex characters, got {a.commit!r}")
    base = open_amend["from"] if open_amend else data["charter"]["commit"]
    if same_commit(a.commit, base):
        raise Refused("that is the commit already granted: to undo an open amend, use --cancel")
    before = open_amend["before"] if open_amend and open_amend.get("before") else {
        "goals": copy.deepcopy(data["goals"]), "budgets": copy.deepcopy(data["budgets"]),
        "taken_out": copy.deepcopy(data.get("taken_out", [])),
        "outcome": data["outcome"], "approved": data["charter"].get("approved"), "stall_after": data["stall_after"]}
    data["amend"] = {"commit": a.commit, "from": base, "at": now_iso(), "before": before}
    data["charter"]["commit"] = a.commit
    if a.approved:
        data["charter"]["approved"] = a.approved
    if a.outcome is not None:
        if not a.outcome.strip():
            raise Refused("--outcome is the goal in one sentence")
        data["outcome"] = a.outcome
    if a.stall_after is not None:
        if a.stall_after < 1:
            raise Refused("--stall-after must be at least 1")
        data["stall_after"] = a.stall_after
    return f"charter amended to {a.commit}: waiting for the owner's new grant line"


def ev_heard(data, a):
    data["last_heard"] = at_or_now(a)
    return "heard"


def ev_measure(data, a):
    g = goal_by_id(data, a.goal)
    if data["state"] == "ready":
        raise Refused("measurements start after the grant")
    is_merged = any(m["job"] == a.job for m in data["merged"])
    if a.merged and not is_merged:
        raise Refused(f"job {a.job} is not merged: record it with --branch, then `merged --job {a.job}`")
    if not a.merged and is_merged:
        raise Refused(f"job {a.job} is merged: record its value with --merged")
    g["history"].append({"job": a.job, "value": clean_num(num(a.value, "--value")), "merged": bool(a.merged),
                         "evidence": a.evidence, "at": at_or_now(a)})
    return f"goal {a.goal}: {a.value} ({'merged' if a.merged else 'branch'})"


def ev_waits_on(data, a):
    g = goal_by_id(data, a.goal)
    g["waits_on"] = [w for w in g["waits_on"] if w["job"] != a.job] + [{"job": a.job, "text": a.text}]
    return f"goal {a.goal} waits on {a.job}"


def ev_clear_waits_on(data, a):
    g = goal_by_id(data, a.goal)
    before = len(g["waits_on"])
    g["waits_on"] = [w for w in g["waits_on"] if w["job"] != a.job]
    if len(g["waits_on"]) == before:
        raise Refused(f"goal {a.goal} was not waiting on {a.job}")
    return f"goal {a.goal} no longer waits on {a.job}"


def serves_list(s, data):
    ids = []
    for part in s.split(","):
        try:
            gid = int(part)
        except ValueError:
            raise Refused(f"--serves takes goal numbers, got {part!r}")
        goal_by_id(data, gid)
        ids.append(gid)
    return ids


def ev_add_job(data, a):
    if not a.why.strip():
        raise Refused("an added job says why: the gap it closes")
    data["jobs"].append({"id": a.job, "event": "added", "serves": serves_list(a.serves, data), "why": a.why,
                         "at": now_iso()})
    return f"added {a.job}"


def ev_split(data, a):
    into = [x.strip() for x in a.into.split(",") if x.strip()]
    if len(into) < 2:
        raise Refused("a split makes at least two jobs")
    data["jobs"].append({"id": a.job, "event": "split", "into": into, "why": a.why, "at": now_iso()})
    return f"split {a.job} into {', '.join(into)}"


def ev_merged(data, a):
    if any(w["kind"] == "held" and w.get("job") == a.job for w in data["waiting"]):
        raise Refused(f"job {a.job} is held for the owner: clear the held item when the owner answers, then merge")
    if any(m["job"] == a.job for m in data["merged"]):
        raise Refused(f"job {a.job} is already recorded as merged")
    t = at_or_now(a)
    data["merged"].append({"job": a.job, "sha": a.sha, "at": t})
    for g in [*data["goals"], *data.get("taken_out", [])]:
        for h in g["history"]:
            if h["job"] == a.job and not h["merged"]:
                h["merged"], h["merged_at"] = True, t      # a branch value counts from the merge
    return f"merged {a.job} at {a.sha}"


def ev_spend(data, a):
    b = data["budgets"][a.which]
    spent, reserved = num(a.spent, "--spent"), num(a.reserved, "--reserved")
    if spent < 0 or reserved < 0:
        raise Refused("spend is never negative")
    if spent + reserved > b["limit"]:
        # which of the two it is depends on whether other work can go on, and only the Superintendent knows that
        raise Refused(f"{a.which}: {clean_num(spent)} + {clean_num(reserved)} would pass the limit {b['limit']}: that is a stop, never a "
                      "record of a spend. Don't do what would cost it. Put the stop on record now, so the board and the owner see it: "
                      "`wait call` when other work can go on meanwhile, `wait stop` when none can")
    b["spent"], b["reserved"] = clean_num(spent), clean_num(reserved)
    return f"{a.which}: {spent} spent, {reserved} reserved of {b['limit']}"


def ev_wait(data, a):
    item = {"id": data["next_wait"], "kind": a.kind, "at": now_iso()}
    if a.kind == "held":
        if not a.job or not a.pr or not a.deferral or not a.answer_in:
            raise Refused("wait held needs --job, --pr, at least one --deferral and --answer-in")
        item.update(job=a.job, pr={"number": a.pr, "url": a.url}, deferrals=a.deferral, answer_in=a.answer_in,
                    compact=a.compact)
    elif a.kind == "call":
        if not (a.topic and a.text and a.recommendation and a.answer_in and a.meanwhile):
            raise Refused("wait call needs --topic, --text, --recommendation, --answer-in and --meanwhile")
        if a.goal is not None:
            goal_by_id(data, a.goal)
        item.update(topic=a.topic, goal=a.goal, text=a.text, recommendation=a.recommendation,
                    answer_in=a.answer_in, meanwhile=a.meanwhile)
    else:
        if not a.text:
            raise Refused("wait stop needs --text")
        item.update(text=a.text)
    data["waiting"].append(item)
    data["next_wait"] += 1
    return f"waiting item {item['id']} ({a.kind})"


def ev_clear(data, a):
    before = len(data["waiting"])
    data["waiting"] = [w for w in data["waiting"] if w["id"] != a.id]
    if len(data["waiting"]) == before:
        raise Refused(f"no waiting item {a.id}")
    return f"cleared {a.id}"


def ev_drift(data, a):
    data["health"]["drift"].append({"job": a.job, "text": a.text, "at": now_iso()})
    return "drift recorded"


def ev_reset(data, a):
    data["health"]["resets"] += 1
    if a.recovered:
        data["health"]["recovered"] += 1
    return "reset recorded"


def ev_restart(data, a):
    data["health"]["restarts"] += 1
    return "restart recorded"


def ev_audit(data, a):
    if a.unguarded < 0:
        raise Refused("--unguarded is a count")
    data["health"]["unguarded"] = a.unguarded
    return "audit recorded"


def ev_words(data, a):
    if a.count < data["health"]["owner_words"]:
        raise Refused("the owner's words log only grows")
    data["health"]["owner_words"] = a.count
    return "words counted"


def what_next(data, a):
    """What comes after this commission: one drafted beside it, by its slug, or words."""
    said = (a.next or "").strip()
    how = ("the slug of the commission drafted to come after it (/f-commission, step 6); what you proposed to the owner, in a few "
           "words, when it has no board yet; or, when they want nothing more, \"none: <their words>\"")
    if not said:
        raise Refused(f"it closes with a word on what comes next (Superintendent-Playbook.md, \"The next commission\"): --next takes {how}")
    if re.fullmatch(r"[\w-]+", said):
        if said == data["slug"]:
            raise Refused("--next names this one")
        try:
            one = load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(a.file))), said, "COMMISSION.json"))
        except (OSError, Refused):
            raise Refused(f"--next {said}: there is no commission of that name here. It takes {how}")
        if one.get("closed"):
            raise Refused(f"--next {said}: that one is closed")
    return said


def ev_close(data, a):
    if data.get("amend"):
        raise Refused("an amend waits for the owner's new grant line: record it with grant, or cancel it, first")
    if data["waiting"]:
        raise Refused("items still wait for the owner: a commission closes with nothing waiting")
    data["closed"] = {"met": bool(a.met), "walked": a.walked, "next": what_next(data, a), "at": now_iso()}
    data["state"] = "finished"
    return "closed: goal " + ("met" if a.met else "not met")


def refresh_boards(path):
    """The page of each board that names this commission, made again: the owner reads it, and an answered question or a
    new figure must not stand there as it was. The event is saved by now, so nothing here can undo or fail it."""
    me = Path(path).resolve()
    tool = Path(__file__).resolve().parent.parent / "f-board" / "render_board.py"
    if not tool.exists():
        return
    for f in sorted(me.parent.parent.parent.glob("projects/*/BOARD.json")):
        try:
            board = json.loads(f.read_text(encoding="utf-8"))
            rel = board["project"].get("commission")
            page = f.with_name((board.get("publish") or {}).get("local_html") or "board.html")
            if not rel or (f.parent / rel).resolve() != me or not page.exists() or board["project"].get("lanes"):
                continue
            r = subprocess.run([sys.executable, str(tool), str(f), "render"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=20, env={**os.environ, "FOREMAN_BOARD_NO_OPEN": "1"})
            if r.returncode:
                print(f"commission: recorded, but the page of {f.parent.name} was not made again: {r.stderr.strip()[-300:]}", file=sys.stderr)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
            print(f"commission: recorded, but the page of {f.parent.name} was not made again: {type(e).__name__}", file=sys.stderr)


def build_parser():
    p = argparse.ArgumentParser(prog="commission.py", description="Owns a commission's COMMISSION.json.")
    p.add_argument("file")
    sub = p.add_subparsers(dest="event", required=True)
    s = sub.add_parser("init")
    for f in ("--slug", "--name", "--charter", "--commit", "--approved", "--outcome"):
        s.add_argument(f, required=True)
    s.add_argument("--stall-after", type=int, default=3)
    s.add_argument("--quiet-after", type=int, default=120)
    s = sub.add_parser("goal")
    s.add_argument("--id", type=int, required=True)
    for f in ("--name", "--how", "--unit", "--better", "--start", "--target"):
        s.add_argument(f, required=True)
    s = sub.add_parser("take-out")
    s.add_argument("--goal", type=int, required=True)
    s.add_argument("--why", required=True)
    s = sub.add_parser("budget")
    s.add_argument("which", choices=BUDGETS)
    s.add_argument("--limit", required=True)
    s.add_argument("--check-at")
    for name in ("grant", "heard"):
        s = sub.add_parser(name)
        s.add_argument("--at")
    s = sub.add_parser("amend")
    s.add_argument("--commit")
    s.add_argument("--cancel", action="store_true")
    s.add_argument("--approved")
    s.add_argument("--outcome")
    s.add_argument("--stall-after", type=int)
    s = sub.add_parser("measure")
    s.add_argument("--goal", type=int, required=True)
    s.add_argument("--job", required=True)
    s.add_argument("--value", required=True)
    m = s.add_mutually_exclusive_group(required=True)
    m.add_argument("--merged", action="store_true")
    m.add_argument("--branch", action="store_true")
    s.add_argument("--evidence", required=True)
    s.add_argument("--at")
    for name in ("waits-on", "clear-waits-on"):
        s = sub.add_parser(name)
        s.add_argument("--goal", type=int, required=True)
        s.add_argument("--job", required=True)
        if name == "waits-on":
            s.add_argument("--text", required=True)
    s = sub.add_parser("add-job")
    s.add_argument("--job", required=True)
    s.add_argument("--serves", required=True)
    s.add_argument("--why", required=True)
    s = sub.add_parser("split")
    s.add_argument("--job", required=True)
    s.add_argument("--into", required=True)
    s.add_argument("--why", required=True)
    s = sub.add_parser("merged")
    s.add_argument("--job", required=True)
    s.add_argument("--sha", required=True)
    s.add_argument("--at")
    s = sub.add_parser("spend")
    s.add_argument("which", choices=BUDGETS)
    s.add_argument("--spent", required=True)
    s.add_argument("--reserved", required=True)
    s = sub.add_parser("wait")
    s.add_argument("kind", choices=("held", "call", "stop"))
    for f in ("--job", "--url", "--answer-in", "--compact", "--topic", "--text", "--recommendation", "--meanwhile"):
        s.add_argument(f)
    s.add_argument("--pr", type=int)
    s.add_argument("--goal", type=int)
    s.add_argument("--deferral", action="append")
    s = sub.add_parser("clear")
    s.add_argument("--id", type=int, required=True)
    s = sub.add_parser("drift")
    s.add_argument("--job", required=True)
    s.add_argument("--text", required=True)
    s = sub.add_parser("reset")
    s.add_argument("--recovered", action="store_true")
    sub.add_parser("restart")
    s = sub.add_parser("audit")
    s.add_argument("--unguarded", type=int, required=True)
    s = sub.add_parser("words")
    s.add_argument("--count", type=int, required=True)
    s = sub.add_parser("close")
    m = s.add_mutually_exclusive_group(required=True)
    m.add_argument("--met", action="store_true")
    m.add_argument("--not-met", action="store_true")
    s.add_argument("--walked", required=True)
    s.add_argument("--next")          # required, and the refusal says what it takes
    s = sub.add_parser("status")
    s.add_argument("--now")
    return p


# what may be recorded while an amend waits for the owner's new grant line: the amend's own changes, and the record
# of the session itself. Measurements, merges, spend and board changes wait.
WHILE_AMENDING = {"amend", "goal", "take-out", "budget", "grant", "heard", "wait", "clear", "drift", "reset", "restart", "words", "audit"}

EVENTS = {"goal": ev_goal, "take-out": ev_take_out, "budget": ev_budget, "grant": ev_grant, "amend": ev_amend, "heard": ev_heard, "measure": ev_measure,
          "waits-on": ev_waits_on, "clear-waits-on": ev_clear_waits_on, "add-job": ev_add_job, "split": ev_split,
          "merged": ev_merged, "spend": ev_spend, "wait": ev_wait, "clear": ev_clear, "drift": ev_drift,
          "reset": ev_reset, "restart": ev_restart, "audit": ev_audit, "words": ev_words, "close": ev_close}


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    a = build_parser().parse_args(argv)
    try:
        if a.event == "init":
            print(ev_init(a.file, a))
            return 0
        if a.event == "status":
            print(json.dumps(summary(load(a.file), a.now), indent=2, ensure_ascii=False))
            return 0
        with Locked(a.file):
            data = load(a.file)
            if data.get("closed") and a.event != "heard":
                raise Refused("the commission is closed")
            if data.get("amend") and a.event not in WHILE_AMENDING:
                raise Refused(f"the charter was amended to {data['amend']['commit']}: no work is recorded until the "
                              "owner's new grant line is recorded (grant), or the amend is cancelled (amend --cancel)")
            msg = EVENTS[a.event](data, a)
            save(a.file, data)
        print(msg)
        refresh_boards(a.file)
        return 0
    except Refused as e:
        print(f"commission: refused: {e}", file=sys.stderr)
        return 2
    except (OSError, FileNotFoundError) as e:
        print(f"commission: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
