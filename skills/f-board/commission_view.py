"""commission_view.py: the board page's commission parts (Superintendent-Playbook.md), for render_board.py.

When a board's project names a commission (`"commission": "<path to COMMISSION.json, relative to BOARD.json>"`),
the page gains: a tag in the kick line, the Superintendent banner under the title, the commission's rows at the top
of Needs you, one state for a held job everywhere, the goal each job serves, and the "how each goal is going" box.
Every sentence comes from a field of COMMISSION.json (skills/f-commission/commission.py), and every status is
computed there. Without a commission nothing here runs and the page is unchanged.
"""
import html
import importlib.util
import re
import subprocess
from datetime import datetime
from pathlib import Path


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def _module():
    here = Path(__file__).resolve().parent
    for cand in (here.parent / "f-commission" / "commission.py",):
        if cand.exists():
            spec = importlib.util.spec_from_file_location("commission", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def load(board_path, board):
    """The commission a board names, or None. A named commission that can't be read becomes an error the page
    shows in Needs you, never a silent page without it."""
    rel = (board.get("project") or {}).get("commission")
    if not rel:
        return None
    mod = _module()
    if mod is None:
        return {"error": "the board names a commission, but commission.py is not installed beside the board skill"}
    path = (Path(board_path).parent / rel).resolve()
    try:
        data = mod.load(str(path))
    except FileNotFoundError:
        return {"error": f"the board names a commission whose file is missing: {rel}"}
    except (OSError, ValueError, mod.Refused) as e:
        return {"error": f"the commission file can't be read: {str(e).replace(str(path), rel)}"}
    return {"data": data, "path": path, "rel": rel, "mod": mod}


def charter_check(ctx):
    """unchanged | changed | not checked: <why>. The charter is pinned to the commit the owner's grant names."""
    data, path = ctx["data"], ctx["path"]
    try:
        top = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, timeout=20)
        if top.returncode != 0:
            return "not checked: not in a git repository"
        root = top.stdout.strip()
        commit, charter = data["charter"]["commit"], data["charter"]["path"]
        known = subprocess.run(["git", "-C", root, "cat-file", "-e", f"{commit}:{charter}"], capture_output=True, timeout=20)
        if known.returncode != 0:
            return f"not checked: {charter} is not in commit {commit}"
        diff = subprocess.run(["git", "-C", root, "diff", "--quiet", commit, "--", charter], capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as e:
        return f"not checked: {e}"
    return {0: "unchanged", 1: "changed"}.get(diff.returncode, "not checked: git diff failed")


class View:
    """Everything the page needs, computed once per render."""

    def __init__(self, ctx, board, now=None):
        import os
        now = now or os.environ.get("FOREMAN_BOARD_NOW")   # a fixed "now" for examples and tests
        self.pinned = bool(now)                             # a fixed now: the page's own clock never overrides it
        self.error = ctx.get("error")
        self.held, self.serves, self.goal_names = set(), {}, {}
        if self.error:
            return
        try:   # a hand-edited or damaged file becomes the error row in Needs you, never a crash of the board
            self.data = ctx["data"]
            am = self.data.get("amend")
            if am is not None and not isinstance(am, dict):
                raise TypeError("amend is not an object")
            if am and not isinstance(am.get("commit"), str):
                raise TypeError("the open amend names no commit")
            self.s = ctx["mod"].summary(self.data, now)
            self.check = charter_check(ctx)
            self.held = {w.get("job") for w in self.data["waiting"] if w["kind"] == "held"}
            self.goal_names = {g["id"]: g["name"] for g in self.data["goals"]}
            out = {g["id"]: f'{g["name"]} (taken out)' for g in self.s.get("taken_out", [])}
            for b in board["jobs"]:
                if b.get("serves"):
                    ids = sorted(set(b["serves"]), key=lambda g: (0, g, "") if isinstance(g, int) else (1, 0, str(g)))
                    self.serves[b["id"]] = ("all goals" if set(ids) == set(self.goal_names) and len(ids) > 1
                                            else ", ".join({**out, **self.goal_names}.get(g, f"goal {g} (not in the commission)") for g in ids))
            self.goal_names = {**out, **self.goal_names}
            self.titles = {b["id"]: b["title"] for b in board["jobs"]}
        except Exception as e:  # noqa: BLE001: any shape of damage is shown, not raised
            self.error = f"the commission file can't be read: {type(e).__name__}: {str(e).replace(str(ctx.get('path')), ctx.get('rel', ''))}"
            self.held, self.serves, self.goal_names = set(), {}, {}

    # ---- small helpers ----
    def changed(self):
        return not self.error and self.check == "changed"

    def state(self):
        if self.changed():
            return "stopped"
        return self.s["state"]

    def waiting_count(self):
        return len(self.data["waiting"]) + (1 if self.changed() else 0) + (1 if self.data.get("amend") else 0)

    def goals_for(self, job):
        return self.serves.get(job, "")


def when(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d %b, %H:%M").lstrip("0")
    except (TypeError, ValueError):
        return esc(iso)


def money(v):
    return f"${v:,.2f}" if isinstance(v, float) and not float(v).is_integer() else f"${int(v)}" if float(v).is_integer() else f"${v}"


CHIP = {"at target": "ok", "held for you": "wait", "stalled": "stall", "fell": "stall", "moving": "mov",
        "not started": "todo", "on a branch": "todo"}


def chip_class(status):
    return CHIP.get(status, "same")   # "no change ×n" before the charter's number: ink, no colour


def value_text(g):
    """The big number and the small line under it."""
    lower, unit = g["better"] == "lower", g["unit"]
    def v(x):
        x = int(x) if float(x).is_integer() else x
        return f"{x} {unit}" if lower else f"{x}/{g['target']}"
    if g["now"] is None:
        return v(g["start"]), "at the start"
    if lower:
        return v(g["now"]), f"target {g['target']} {unit}"
    return v(g["now"]), f"from {g['start']}"


def note_text(g, stall_after):
    st, waits = g["status"], " · ".join(esc(w["text"]) for w in g["waits_on"])
    if st == "at target":
        n = f"At target since job {esc(g['last_job'])}"
    elif st in ("held for you", "on a branch"):
        pv = g["pending_value"]
        shown = f"{esc(pv)} {esc(g['unit'])}" if g["better"] == "lower" else f"{esc(pv)}/{esc(g['target'])}"
        n = f"{shown} on job {esc(g['pending_job'])}'s branch: counts once it is merged"
    elif st == "not started":
        n = "Not measured yet"
    elif st == "moving":
        n = f"Last moved by job {esc(g['last_job'])}"
    elif st == "fell":
        n = f"Moved away from the target at job {esc(g['last_job'])}"
    else:
        start = f"{esc(g['start'])} {esc(g['unit'])}" if g["better"] == "lower" else f"{esc(g['start'])}"
        k = g["unchanged"]
        n = f"From {start}; unchanged for {k} measurement{'s' if k != 1 else ''}"
    if g["better"] == "lower":
        n += " (lower is better)"
    return n + (f" · {waits}" if waits else "")


def bar_html(g):
    fill = g["fraction"] if g["now"] is not None else 0.0
    pend = ""
    if g["pending"] is not None and g["pending"] > fill:
        pend = f'<span class="pend" style="left:{100 * fill:.1f}%;width:{100 * (g["pending"] - fill):.1f}%"></span>'
    return f'<div class="cm-bar" aria-hidden="true"><span class="fill" style="width:{100 * fill:.1f}%"></span>{pend}</div>'


def kick_tag():
    return ' · <span class="cm-held">run by a Superintendent</span>'


def banner(view, done, total):
    """The Superintendent banner, directly under the title."""
    if view.error:
        return ""
    s, d = view.s, view.data
    state = view.state()
    if s["closed"]:
        title, pill = "Commission finished", "Goal met" if s["closed"]["met"] else "Goal not met"
    else:
        title, pill = "Superintendent", {"waiting for you": "Waiting for you", "stopped": "Stopped",
                                         "at work": "At work", "not started": "Not started"}[state]
    heard = d.get("last_heard")
    heard_html = (f'<span class="sup-heard warn">not heard from since {when(heard)}</span>' if s["quiet"]
                  else f'<span class="sup-heard">last heard from {when(heard)}</span>' if heard else "")
    if heard and not s["quiet"] and not s["closed"] and not view.pinned:
        # the page is rendered only when something writes the board: a silent Superintendent renders nothing, so the
        # open page checks its own clock on each load
        heard_html = (heard_html.replace('<span class="sup-heard">', f'<span class="sup-heard" data-heard="{esc(heard)}" '
                                         f'data-quiet="{esc(d["quiet_after"])}" data-when="{esc(when(heard))}">', 1)
                      + '<script>(function(){var e=document.querySelector(".sup-heard[data-heard]");if(!e)return;'
                      'var h=Date.parse(e.getAttribute("data-heard")),q=+e.getAttribute("data-quiet");'
                      'if(!h||!q||Date.now()-h<q*60000)return;e.className+=" warn";'
                      'e.textContent="not heard from since "+e.getAttribute("data-when")})()</script>')
    chips = "".join(f'<li><a class="{chip_class(g["status"])}" href="#goal-{esc(g["id"])}"><i></i>{esc(g["name"])}<b>{esc(g["status"])}</b></a></li>'
                    for g in s["goals"])
    used = {k: "none" if b["none"] else f'{b["percent"]}%' for k, b in s["budgets"].items()}
    meta = (f'Jobs <b>{done} of {total}</b> done · Budgets: paid extras <b>{used["extras"]}</b>, testing <b>{used["testing"]}</b>'
            + (f' · walked <b>{esc(s["closed"]["walked"])}</b>' if s["closed"] else "")
            + (f' · next <b>{esc(s["closed"]["next"])}</b>' if s["closed"] and s["closed"].get("next") else "")
            + ' · <a href="#superintendent-detail">How each goal is going</a>')
    acts = []
    if d.get("amend"):
        acts.append('<a href="#needs-you">Your charter changed: give the new grant</a>')
    if view.changed():
        acts.append('<a href="#needs-you">Stopped: your plan changed since you approved it</a>')
    for w in d["waiting"]:
        if w["kind"] == "held":
            k = len(w["deferrals"])
            acts.append(f'<a href="#needs-you">{esc(w["job"])} is held: accept or send back {k} finding{"s" if k != 1 else ""}</a>')
        elif w["kind"] == "call":
            acts.append(f'<a href="#needs-you">{esc(w["topic"])}: your call</a>')
        else:
            acts.append(f'<a href="#needs-you">Stopped: {esc(w["text"])}</a>')
    n = len(acts)
    act = (f'<div class="sup-act"><b>{n} thing{"s" if n != 1 else ""} need{"" if n != 1 else "s"} you</b>{"".join(acts)}</div>' if acts else "")
    return (f'<section class="sup" aria-labelledby="sup-t"><div class="sup-in">'
            f'<div class="sup-head"><h2 class="sup-t" id="sup-t">{title}</h2><span class="sup-state">{pill}</span>{heard_html}</div>'
            f'<p class="sup-what">Runs this board\'s jobs for you: plans each one, directs the builder, checks the work and merges it. You make the calls only you can make.</p>'
            f'<dl class="sup-goal"><dt>Goal</dt><dd>{esc(d["outcome"])}</dd></dl>'
            f'<ul class="sup-goals" aria-label="Goals">{chips}</ul>'
            f'<p class="sup-meta">{meta}</p></div>{act}</section>')


def needs_rows(view):
    """The commission's rows, first in Needs you."""
    if view.error:
        return [f'<li class="need cmn"><b>Commission</b><span>{esc(view.error)}</span></li>']
    rows, d = [], view.data
    if d.get("amend"):
        line = f'/goal commission: {d["charter"]["path"]} @ {d["amend"]["commit"]}, until done or stopped'
        rows.append('<li class="need cmn"><b>Your new grant line</b><span><span class="nt">The charter changed at your word.</span> '
                    f'The Superintendent waits until you paste the new line as its own message:<br><code>{esc(line)}</code><br>'
                    'In the Superintendent bot, answer its question in the chat with <code>go</code> instead.</span></li>')
    if view.changed():
        rows.append('<li class="need cmn"><b>Stopped</b><span><span class="nt">Your plan (the charter) changed since you approved it.</span> '
                    'The Superintendent waits for your new grant, naming the new commit.</span></li>')
    for w in d["waiting"]:
        if w["kind"] == "held":
            job, k = w["job"], len(w["deferrals"])
            goals = view.goals_for(job)
            pr = w["pr"]
            link = (f'<a href="{esc(pr["url"])}">pull request #{esc(pr["number"])}</a>' if re.match(r"https?://", str(pr.get("url") or ""))
                    else f'pull request #{esc(pr["number"])}')
            compact = (f' If you are there anyway, paste this into its session to free its memory:<br><code>{esc(w["compact"])}</code>'
                       if w.get("compact") else "")
            rows.append(f'<li class="need cmn" data-job="{esc(job)}"><b>Held for you · {esc(job)}</b><span>'
                        f'<span class="nt">{esc(view.titles.get(job, "Job " + job))} passed every gate and review, but its merge is held for you.</span> '
                        + (f'It serves the goal {esc(goals)}. ' if goals else "")
                        + f'{k} finding{"s" if k != 1 else ""} would be left for later; accept or send back each one:'
                        f'<ol>{"".join(f"<li>{esc(x)}</li>" for x in w["deferrals"])}</ol>'
                        f'Answer in {esc(w["answer_in"])}; it merges {link} as soon as you do.{compact}</span></li>')
        elif w["kind"] == "call":
            goal = view.goal_names.get(w.get("goal"))
            rows.append(f'<li class="need cmn"><b>Your call · {esc(w["topic"])}</b><span><span class="nt">{esc(w["text"])}</span>'
                        + (f' (goal {esc(goal)})' if goal else "")
                        + f'. Recommendation: {esc(w["recommendation"])}. Answer in {esc(w["answer_in"])}. {esc(w["meanwhile"])}</span></li>')
        else:
            rows.append(f'<li class="need cmn"><b>Stopped</b><span>{esc(w["text"])}</span></li>')
    return rows


def unblocks(view, job):
    """The line a board's own row gains when a goal waits on that job."""
    if view.error:
        return ""
    for g in view.s["goals"]:
        for w in g["waits_on"]:
            if w["job"] == job:
                return f' <span class="cm-unb">Unblocks the goal {esc(g["name"])}: {esc(w["text"])}</span>'
    return ""


def detail(view):
    """How each goal is going."""
    if view.error:
        return ""
    s, d = view.s, view.data
    rows = []
    for g in s["goals"]:
        big, small = value_text(g)
        rows.append(f'<li id="goal-{esc(g["id"])}" class="{chip_class(g["status"])}"><span class="cm-id">{esc(g["id"])}</span>'
                    f'<span class="cm-nm">{esc(g["name"])}<small>{esc(g["how"])}</small></span>'
                    f'<span class="cm-track">{bar_html(g)}<span class="cm-note">{note_text(g, d["stall_after"])}</span></span>'
                    f'<span class="cm-num">{esc(big)}<small>{esc(small)}</small></span><span class="cm-st">{esc(g["status"])}</span></li>')
    pin = {"unchanged": '<span class="cm-pin ok">Your plan: unchanged since you approved it</span>',
           "changed": '<span class="cm-pin bad">Your plan changed since you approved it</span>'}.get(
        view.check, f'<span class="cm-pin">Your plan: {esc(view.check)}</span>')
    buds = []
    for key, name in (("extras", "Paid extras"), ("testing", "Testing")):
        b = s["budgets"][key]
        if b["none"]:
            buds.append(f'<div class="cm-bud"><span class="k">{name}</span><span class="pct">none</span><span class="n">Nothing may be spent here: it stops and asks you first</span></div>')
            continue
        nxt = f' · checks with you at {round(100 * b["next_check"])}%' if b["next_check"] is not None else ""
        buds.append(f'<div class="cm-bud"><span class="k">{name}</span><span class="pct">{b["percent"]}%</span>'
                    f'<div class="cm-bb" aria-hidden="true"><span class="used" style="width:{100 * b["spent_share"]:.1f}%"></span>'
                    f'<span class="booked" style="width:{100 * b["reserved_share"]:.1f}%"></span></div>'
                    f'<span class="n">{money(b["spent"])} spent + {money(b["reserved"])} reserved, of {money(b["limit"])}{nxt}</span></div>')
    since = []
    if d["merged"]:
        since.append(f'<li>Merged by the Superintendent: <b>{esc(", ".join(m["job"] for m in d["merged"]))}</b></li>')
    for g in s.get("taken_out", []):
        since.append(f'<li>Taken out: <b>{esc(g["name"])}</b>: {esc(g["why"])}</li>')
    held = [w["job"] for w in d["waiting"] if w["kind"] == "held"]
    if held:
        since.append(f'<li>Held for you: <b>{esc(", ".join(held))}</b></li>')
    for j in d["jobs"]:
        if j["event"] == "added":
            names = ", ".join(view.goal_names.get(g, str(g)) for g in j["serves"])
            since.append(f'<li>Added: <b>{esc(j["id"])} {esc(view.titles.get(j["id"], ""))}</b>, for {esc(names)}: {esc(j["why"])}</li>')
        else:
            since.append(f'<li>Split: <b>{esc(j["id"])}</b> into {esc(", ".join(j["into"]))}: {esc(j["why"])}</li>')
    if not since:
        since.append("<li>Nothing merged yet</li>")
    h = d["health"]
    drift = h["drift"]
    health = [(f'<li class="warn">Memory slips caught <b>{len(drift)}</b>: job {esc(drift[-1]["job"])}, {esc(drift[-1]["text"])}</li>'
               if drift else '<li>Memory slips caught <b>0</b></li>'),
              f'<li>Context resets <b>{esc(h["resets"])}</b>, recovered <b>{esc(h["recovered"])}</b> · fresh restarts <b>{esc(h["restarts"])}</b></li>',
              f'<li>Builder instructions checked: <b>{"all" if not h["unguarded"] else esc(h["unguarded"]) + " sent unchecked"}</b> · '
              f'your messages kept: <b>{esc(h["owner_words"])}</b></li>']
    return (f'<section class="box cm" id="superintendent-detail" aria-labelledby="cm-t"><h2 class="lbl" id="cm-t">Superintendent <b>· how each goal is going</b></h2>'
            f'<div class="cm-top"><p class="cm-since">Commission <b>{esc(d["name"])}</b>, since {esc((d.get("granted") or "")[:10]) or "not granted yet"}. '
            f'Each bar runs from where the goal started to its target; hatched counts once merged.</p>{pin}</div>'
            f'<ul class="cm-sc">{"".join(rows)}</ul>'
            f'<div class="cm-grid"><div class="cm-panel"><h3 class="cm-h">Budgets</h3>{"".join(buds)}</div>'
            f'<div class="cm-panel"><h3 class="cm-h">Since you said go</h3><ul class="cm-list">{"".join(since)}</ul></div>'
            f'<div class="cm-panel"><h3 class="cm-h">Keeping on track</h3><ul class="cm-list">{"".join(health)}</ul></div></div></section>')


CSS = r"""
/* the commission (commission_view.py) */
.kick .cm-held{border:1.5px solid currentColor;padding:0 6px;color:var(--ink-2)}
.sup{--sup-fg:#E7EAE5;--sup-dim:#B9C0BB;--sup-line:#3A4246;--s-ok:#8FCB7C;--s-mov:#80AFE9;--s-wait:#FBB401;--s-stall:#F2877D;--s-todo:#9AA29D;--s-same:#E7EAE5;background:var(--hivis-ink);color:var(--sup-fg);border:2px solid var(--sup-line);display:flex;flex-direction:column}
.sup-in{padding:16px 22px 14px;display:flex;flex-direction:column;gap:10px}
.sup-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
.sup-t{margin:0;font:800 clamp(26px,2.6vw,34px)/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--sup-fg);letter-spacing:.01em}
.sup-state{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;border:1.5px solid var(--sup-dim);color:var(--sup-fg);padding:5px 8px 4px}
.sup:has(.sup-act) .sup-state{background:var(--hivis);color:var(--hivis-ink);border-color:var(--hivis)}
.sup-heard{margin-left:auto;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--sup-dim)}
.sup-heard.warn{color:var(--hivis-ink);background:var(--hivis);padding:2px 7px}
.sup-what{margin:-4px 0 0;font-size:14px;color:var(--sup-dim)}
.sup-goal{margin:2px 0 0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;align-items:baseline;max-width:980px}
.sup-goal dt{font:600 11px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--sup-dim)}
.sup-goal dd{margin:0;font-size:18px;line-height:1.4;color:var(--sup-fg);font-weight:500;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.sup-goals{list-style:none;margin:2px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.sup-goals a{display:flex;align-items:center;gap:8px;text-decoration:none;color:var(--sup-fg);border:1.5px solid var(--sup-line);padding:6px 10px;font-size:14px;line-height:1.2}
.sup-goals a:hover{border-color:var(--sup-fg)}
.sup-goals i{flex:none;width:10px;height:10px;background:var(--c)}
.sup-goals b{font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--c)}
.sup-goals .ok{--c:var(--s-ok)}.sup-goals .wait{--c:var(--s-wait)}.sup-goals .stall{--c:var(--s-stall)}.sup-goals .todo{--c:var(--s-todo)}.sup-goals .mov{--c:var(--s-mov)}.sup-goals .same{--c:var(--s-same)}
.sup-meta{margin:0;font:500 12.5px/1.5 "Martian Mono",ui-monospace,monospace;color:var(--sup-dim)}
.sup-meta b{color:var(--sup-fg);font-weight:600}
.sup-meta a{color:var(--sup-fg);text-underline-offset:3px}
.sup-act{border-top:1.5px solid var(--sup-line);color:var(--sup-fg);display:flex;flex-wrap:wrap;align-items:center;gap:6px 22px;padding:10px 22px}
.sup-act>b{font:700 12.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--hivis)}
.sup-act a{color:var(--sup-fg);font-weight:600;font-size:14.5px;text-underline-offset:3px}
.sup-act a::after{content:" \2192"}
.sup a:focus-visible{outline:3px solid var(--sup-fg);outline-offset:3px}
@media (max-width:900px){.sup-heard{margin-left:0;flex-basis:100%}.sup-goal{grid-template-columns:1fr}.sup-goal dd{font-size:16.5px;-webkit-line-clamp:3}.sup-act{flex-direction:column;align-items:flex-start;order:-1;padding:10px 18px;border-top:0;border-bottom:1.5px solid var(--sup-line)}.sup-in{padding:14px 18px 14px}}
.headsign.cm-slim{padding:18px 20px 12px;background:var(--panel);color:var(--ink);border-color:var(--line)}
.headsign.cm-slim .lbl{color:var(--ink-2)}
.headsign.cm-slim .hj b,.headsign.cm-slim .hr b{background:var(--ink);color:var(--ground)}
.headsign.cm-slim .ht{font-size:clamp(20px,2.1vw,27px)}
.headsign.cm-slim .hj,.headsign.cm-slim .hr{font-size:13.5px}
.need.cmn,.need.alert,.need.dec{background:var(--panel);color:var(--ink);border:2px solid var(--line);border-left:8px solid var(--hivis);font-size:15px}
.need.cmn>b,.need.alert>b,.need.dec>b{background:var(--hivis);color:var(--hivis-ink)}
.need.cmn a{color:var(--ink);text-decoration:underline;text-underline-offset:2px;font-weight:600}
.need.cmn code{font:600 12.5px/1.6 "Martian Mono",ui-monospace,monospace;background:var(--ink);color:var(--ground);padding:1px 6px;overflow-wrap:anywhere}
.need.cmn ol{margin:4px 0 6px 1.2em;padding:0}
.cm-unb{display:block;font:600 12px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.02em;margin-top:2px}
.nowrow.cm-wait{border-left-color:var(--hivis)}
.cm-serves{display:block;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.02em;color:var(--ink-2);margin-top:2px}
.cm{gap:12px}
.cm-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 16px}
.cm-since{margin:0;font-size:14px;color:var(--ink-2)}
.cm-since b{color:var(--ink)}
.cm-pin{font:600 11.5px/1.5 "Martian Mono",ui-monospace,monospace;color:var(--ink);border:2px solid var(--c,var(--line));padding:3px 9px}
.cm-pin.ok{--c:var(--merged)}.cm-pin.ok::before{content:"\2713  "}.cm-pin.bad{--c:var(--fail)}.cm-pin.bad::before{content:"!  "}
.cm-sc{list-style:none;margin:0;padding:0;border:2px solid var(--line);background:var(--ground)}
.cm-sc li{display:grid;grid-template-columns:28px minmax(0,1.25fr) minmax(170px,1fr) 104px 148px;gap:4px 20px;align-items:center;padding:13px 16px}
.cm-sc li+li{border-top:1px solid var(--line)}
.cm-id{font:700 12px/24px "Martian Mono",ui-monospace,monospace;background:var(--ink);color:var(--ground);text-align:center;width:26px}
.cm-nm{font-weight:700;color:var(--ink);font-size:15px;line-height:1.3}
.cm-nm small{display:block;font-weight:400;color:var(--ink-2);font-size:13px;margin-top:2px}
.cm-track{display:flex;flex-direction:column;gap:7px;min-width:0}
.cm-bar{position:relative;height:8px;background:var(--panel-2);outline:1px solid var(--line)}
.cm-bar .fill{position:absolute;top:0;bottom:0;left:0;background:var(--c)}
.cm-bar .pend{position:absolute;top:0;bottom:0;background:repeating-linear-gradient(-45deg,var(--ink-2) 0 2px,transparent 2px 6px)}
.cm-note{font-size:12.5px;line-height:1.35;color:var(--ink-2)}
.cm-num{font:700 19px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink);text-align:right;white-space:nowrap}
.cm-num small{display:block;font:500 11.5px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-2);margin-top:5px}
.cm-st{justify-self:start;font:600 10.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);border:2px solid var(--c);padding:1px 7px;white-space:nowrap}
.cm-st::before{content:"";display:inline-block;width:8px;height:8px;margin-right:7px;background:var(--c);vertical-align:0}
.cm .ok{--c:var(--merged)}.cm .mov{--c:var(--run)}.cm .wait{--c:var(--hivis)}.cm .stall{--c:var(--fail)}.cm .todo{--c:var(--blocked)}.cm .same{--c:var(--ink-2)}
.cm li.wait .cm-st{background:var(--hivis);color:var(--hivis-ink);border-color:var(--hivis-ink)}.cm li.wait .cm-st::before{background:var(--hivis-ink)}
.cm-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.cm-panel{border:2px solid var(--line);background:var(--ground);padding:11px 14px 13px;display:flex;flex-direction:column;gap:9px}
.cm-h{margin:0;font:600 10.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-2)}
.cm-bud{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;align-items:baseline}
.cm-bud .k{font-weight:600;color:var(--ink);font-size:14px}
.cm-bud .pct{font:700 15px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.cm-bud .cm-bb{grid-column:1 / -1;display:flex;height:8px;background:var(--panel-2);outline:1px solid var(--line)}
.cm-bud .used{background:var(--ink-2)}
.cm-bud .booked{background:repeating-linear-gradient(-45deg,var(--ink-2) 0 2px,transparent 2px 6px)}
.cm-bud .n{grid-column:1 / -1;font-size:12.5px;color:var(--ink-2)}
.cm-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;font-size:13.5px;color:var(--ink-2)}
.cm-list b{color:var(--ink);font-weight:600}
.cm-list .warn b{color:var(--hivis-ink);background:var(--hivis);padding:0 5px}
@media (max-width:1000px){.cm-grid{grid-template-columns:1fr 1fr}.cm-grid .cm-panel:last-child{grid-column:1 / -1}}
@media (max-width:900px){.cm-sc li{grid-template-columns:28px minmax(0,1fr) auto;row-gap:8px}.cm-sc .cm-track{grid-column:2 / -1;grid-row:2}.cm-sc .cm-num{grid-column:3;grid-row:1}.cm-sc .cm-st{grid-column:2 / -1;grid-row:3}}
@media (max-width:640px){.cm-grid{grid-template-columns:1fr}}
"""
