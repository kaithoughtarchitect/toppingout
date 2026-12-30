#!/usr/bin/env python3
"""Build the site from plain Markdown: a front page, five groups of pages, and one page per skill and agent.

  python scripts/build_docs.py --out <new folder>    a preview, to open from the folder
  python scripts/build_docs.py --live                docs/, the site at toppingout.dev. The build owns everything there but content/ and assets/

The pages are Markdown files in site/ (site/learn/drift.md is learn/drift.html). MENU below is the order they are read in.
What moves (the crane, the Superintendent's board, the posters, the tower, the hoist) comes from build_site.py as it is.

What a page may hold, besides ordinary Markdown:
  front matter      title, menu (a shorter name for the menu), line (one line for the list of lessons), lede,
                    find (words people search for that the page itself doesn't use), sign: <blue|yellow|green|red|night> | <the band> | <the text>,
                    top: <a part that stands in place of the page's own title>
  ```paste ... ```  a line to paste, with a Copy button;  ```sh ... ``` a command
  ```chat ... ```   a conversation, "You: ..." and "Superintendent: ..."
  ```crew ... ```   one line for each of the crew, "Builder: ...", drawn with its hat
                    ```sudo, ```server, ```here and ```file say where a line goes; words after the kind replace its label
  > [!NOTE]         also TIP, CAUTION, and DONE for "it worked if"
  <!-- office --> ... <!-- /office -->   questions on the site office door: "### short words | The question", the answer, then the proof
  ![what it shows](../img/x.webp "caption")   a picture; two in a row stand side by side
  <!-- steps --> ... <!-- /steps -->   each ### inside is a numbered step ("steps from 5" goes on from 5). They also stand
                    beside the page, to tick off
  <!-- part: name -->                  a drawing or something to press, from docs_parts.py
  <!-- changes: 12 -->                 the newest 12 days of CHANGELOG.md, one line for each change, to open
"""
import argparse
import hashlib
import html
import json
import posixpath
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site as b  # noqa: E402
from docs_look import CSS, FRONT_LOOK, JS, PLUMB  # noqa: E402
from docs_parts import Parts, plain as part_plain, resub, words as part_words  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site"
esc = b.esc

MENU = [
    ("Start", ["start/what-it-is", "start/first-board", "start/what-you-need", "start/questions"]),
    ("Learn", ["learn/drift", "learn/crew", "learn/goal-to-board", "learn/one-job", "learn/proof", "learn/rehearsal",
               "learn/commission", "learn/memory"]),
    ("The Superintendent", ["superintendent/set-up-the-bot", "superintendent/charter-and-go", "superintendent/while-it-runs",
                            "superintendent/when-it-needs-you", "superintendent/switch-program", "superintendent/without-orca",
                            "superintendent/problems"]),
    ("Guides", ["guides/one-job-by-hand", "guides/night-shift", "guides/on-a-server", "guides/rented-test-machines"]),
    ("Reference", ["reference/skills-and-agents", "reference/rules", "reference/files", "reference/glossary", "reference/whats-new"]),
]
ORDER = [p for _g, ps in MENU for p in ps]
LESSONS = MENU[1][1]
# what the pages of the site before this one became, and the places on them. Links inside the parts follow it, and --live
# leaves a page at each old address that sends a visitor on
MOVED = {"start": "start/what-it-is", "start#kit": "start/what-you-need", "start#try": "start/first-board", "plain": "start/what-it-is",
         "requirements": "start/what-you-need",
         "route": "learn/one-job", "route#shape-the-idea": "learn/goal-to-board#settle-what-is-still-open", "route#write-the-plan": "learn/goal-to-board#write-the-plan",
         "route#check-the-plan": "learn/goal-to-board#have-strangers-read-it", "route#cut-into-tickets": "learn/goal-to-board#cut-it-into-jobs",
         "route#start-the-shift": "learn/one-job#start-the-shift", "route#build": "learn/one-job#build", "route#inspect": "learn/one-job#inspect",
         "route#open-the-pr": "learn/one-job#open-the-pull-request", "route#review-the-pr": "learn/one-job#review-the-pull-request", "route#merge": "learn/one-job#merge",
         "route#close": "learn/one-job#close", "route#words-list": "reference/glossary", "route#words": "reference/glossary", "route#once": "learn/goal-to-board",
         "route#every": "learn/one-job", "route#overview": "learn/one-job",
         "playbooks": "learn/crew", "playbooks#crews": "learn/crew", "playbooks#foreman": "learn/crew#who-does-what-in-full", "playbooks#builder": "learn/crew#who-does-what-in-full",
         "playbooks#f-writing-a-work-order": "learn/crew#who-does-what-in-full", "playbooks#master-builder": "learn/crew#three-ways-to-build-a-job",
         "playbooks#inspectors": "learn/crew#why-one-inspector-comes-from-another-company", "playbooks#you": "learn/crew#what-stays-yours",
         "playbooks#y-words": "reference/rules#what-needs-your-word", "playbooks#i-job": "reference/skills-and-agents#who-it-calls-in",
         "rehearsal": "learn/rehearsal", "rehearsal#worlds": "learn/rehearsal#how-a-blind-exam-works", "rehearsal#verdicts": "learn/rehearsal#three-marks-never-averaged",
         "rehearsal#what": "learn/rehearsal#one-question-decides-it", "rehearsal#rules": "learn/rehearsal#one-question-decides-it", "rehearsal#modes": "learn/rehearsal#how-a-blind-exam-works", "rehearsal#needs": "learn/rehearsal#how-a-blind-exam-works",
         "logbook": "learn/memory", "logbook#files-map": "reference/files", "logbook#files": "reference/files", "logbook#life": "learn/memory#lessons-get-old",
         "logbook#overview": "learn/memory", "logbook#cards": "learn/memory#four-places", "logbook#tools": "reference/skills-and-agents#remembering",
         "requirements#runs": "start/what-you-need#where-it-runs", "requirements#windows": "start/what-you-need#where-it-runs",
         "requirements#ground": "start/what-you-need#where-it-runs", "requirements#check": "start/what-you-need", "requirements#crew": "start/what-you-need#the-kit-to-start", "requirements#paper": "start/what-you-need#the-kit-to-start",
         "requirements#builders": "learn/crew#three-ways-to-build-a-job", "requirements#site": "start/what-you-need#for-every-check", "requirements#extra": "start/what-you-need#when-you-want-it", "requirements#addon": "start/what-you-need#when-you-want-it",
         "superintendent": "learn/commission", "superintendent#bot": "superintendent/set-up-the-bot", "superintendent#board": "superintendent/while-it-runs",
         "superintendent#checkin": "superintendent/when-it-needs-you", "superintendent#steps": "superintendent/charter-and-go", "superintendent#s1": "superintendent/charter-and-go", "superintendent#s2": "superintendent/charter-and-go#what-counts-as-your-go",
         "superintendent#s3": "superintendent/while-it-runs", "superintendent#s4": "learn/one-job", "superintendent#s5": "superintendent/when-it-needs-you", "superintendent#s6": "learn/commission#how-it-ends", "superintendent#acts": "learn/commission#what-your-go-covers",
         "superintendent#ways": "learn/crew#three-ways-to-build-a-job", "superintendent#hooks": "learn/memory#before-each-order", "superintendent#levels": "learn/rehearsal",
         "board": "superintendent/while-it-runs", "cloud": "guides/on-a-server", "cloud#steps": "guides/on-a-server#the-eight-steps", "cloud#night": "guides/night-shift",
         "cloud#need": "guides/on-a-server#what-to-rent", "cloud#tips": "guides/on-a-server#good-to-know", "cloud#s1": "guides/on-a-server#lock-the-door", "cloud#s2": "guides/on-a-server#install-orca",
         "cloud#s3": "guides/on-a-server#pair-your-computer", "cloud#s4": "guides/on-a-server#install-the-tools", "cloud#s5": "guides/on-a-server#sign-in",
         "cloud#s6": "guides/on-a-server#bring-your-project", "cloud#s7": "guides/on-a-server#let-codex-work", "cloud#s8": "guides/on-a-server#start-work",
         "burst": "guides/rented-test-machines", "burst#upload": "guides/rented-test-machines#what-leaves-your-computer", "burst#steps": "guides/rented-test-machines#set-it-up",
         "burst#race": "guides/rented-test-machines", "burst#where": "guides/rented-test-machines#day-to-day", "burst#s1": "guides/rented-test-machines#say-yes-to-the-add-on",
         "burst#s2": "guides/rented-test-machines#look-at-the-list", "burst#s3": "guides/rented-test-machines#look-at-the-list", "burst#s4": "guides/rented-test-machines#put-in-your-key",
         "burst#s5": "guides/rented-test-machines#let-it-prove-itself", "burst#s6": "guides/rented-test-machines#let-it-prove-itself",
         "burst#agree": "guides/rented-test-machines#what-leaves-your-computer", "burst#day": "guides/rented-test-machines#day-to-day", "burst#limits": "guides/rented-test-machines#day-to-day",
         "cloud#site": "guides/on-a-server#what-to-rent", "board#boardframe": "superintendent/while-it-runs#the-board-page", "board#events": "skills/f-board",
         "repo": "reference/files", "repo#folders": "reference/files#every-file", "repo#follow": "reference/files#every-file", "repo#never": "reference/files#what-it-leaves-alone",
         "skills#g-overview": "reference/skills-and-agents", "atlas#g-list": "reference/skills-and-agents", "atlas#g-map": "reference/skills-and-agents#atlas", "skills": "reference/skills-and-agents", "skills#sk-agents": "reference/skills-and-agents#who-it-calls-in",
         "skills#lenses": "reference/skills-and-agents#who-it-calls-in", "skills#g-agents": "reference/skills-and-agents#who-it-calls-in", "skills#g-route": "reference/skills-and-agents#running-a-job",
         "skills#g-toolkit": "reference/skills-and-agents#when-you-need-it", "skills#g-memory": "reference/skills-and-agents#remembering", "skills#sk-memory": "reference/skills-and-agents#remembering", "atlas": "reference/skills-and-agents#atlas"}
# places on the front page before this one
FRONT_MOVED = {"install": "start/first-board", "nx-call": "guides/night-shift", "route": "learn/one-job", "ord": "learn/one-job", "shift": "guides/night-shift", "nx-rep": "guides/night-shift", "lost": "learn/memory",
               "why": "start/questions", "office": "start/questions", "qlog": "start/questions", "needs": "start/what-you-need", "enf": "reference/rules#held-by-a-script-or-only-written-down"}
# the pages of other scripts, and the page each one shares as
RAW_FRAMES = {"raw/route.html": "learn/one-job.html", "raw/atlas.html": "reference/skills-and-agents.html", "raw/board.html": "superintendent/while-it-runs.html",
              "raw/foreman-playbook.html": "learn/crew.html", "raw/builder-playbook.html": "learn/crew.html", "raw/commission-board.html": "superintendent/while-it-runs.html"}
GROUP = {p: g for g, ps in MENU for p in ps}
SKILLS_PAGE = "reference/skills-and-agents"
NOTES = {"NOTE": ("blue", "Good to know"), "TIP": ("green", "Tip"), "CAUTION": ("yellow", "Caution"), "DONE": ("green", "It worked if")}
BOXES = {"paste": "Paste this", "sh": "Terminal", "sudo": "On the server, with sudo: yours to type", "server": "On the server", "here": "On your computer", "file": "A file"}
DIGITS = '<span class="dg" role="img" aria-label="zero"><i>0</i><i>0</i><i>0</i></span>'
REPO = f"https://github.com/{b.INSTALL['repo']}"
MONTHS = "January February March April May June July August September October November December".split()
PACKAGE = "scratch/topping-out-package"  # where the line to paste (b.NEW_HERE_SETUP) puts Topping Out, seen from the project's folder
SET_UP_BOT = f"node {PACKAGE}/addons/superintendent-bot/setup/setup.mjs install --records . --apply"
DESCRIPTION = ("The Superintendent is an Orca bot. Tell it what you want done, read its plan and type go. An open-source software factory for Claude Code, codex and agy: "
               "every job is built, checked by another company's model and merged with its proof.")
script = lambda s: re.sub(r"^\s*<script>|</script>\s*$", "", s)  # noqa: E731


def slug(t: str) -> str:
    return b.slug(re.sub(r"[`*]", "", t).replace("'", "").replace("\u2019", ""))


def bare(t: str) -> str:
    """The words alone: for search, a title, a description."""
    return re.sub(r"[`*]", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t))


# ---------- Markdown ----------

def inline(t: str, here: str = "") -> str:
    """Markdown inside a line. Links between pages are written to the .md file, so they also work on GitHub."""
    links = []

    def link(m):
        to = m.group(2)
        out = to.startswith("http")
        if not out:
            to = re.sub(r"\.md(?=$|#)", ".html", to)
        links.append((to, out, m.group(1)))
        return f"@@L{len(links) - 1}@@"

    t = b.inline(re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t))
    return re.sub(r"@@L(\d+)@@", lambda m: (lambda to, out, words: f'<a href="{esc(to)}"' + (' rel="noopener" target="_blank"' if out else "")
                                            + f">{b.inline(words)}</a>")(*links[int(m.group(1))]), t)


def whole(t: str) -> str:
    """An option such as --apply never breaks at its own dashes, and a path breaks only after a slash."""
    return re.sub(r"(?<=\s)--[a-z-]+|[\w.-]+/(?=\w)|(?<=/)[\w-]+\.\w+", lambda m: f'<span class="nb">{m.group(0)}</span>', t)


def plate(label: str, line: str, before: str = "", do: str = "") -> str:
    """The front page's plate for a line to paste, with a Copy button. `do`: something to press first, under the label `before`."""
    t = resub("</span></div><q>", lambda _m: f'</span><button type="button" data-copytext="{esc(line)}">Copy</button></div><q>', whole(b.try_plate(label, line)))
    dots = '<div class="tb"><i></i><i></i><i></i>'
    return resub(re.escape(dots), lambda _m: f'{dots}<span>{before}</span></div><p class="tdo">{do}</p><div class="tb two">', t) if do else t


def code_box(label: str, text: str, kind: str = "") -> str:
    shown = whole(re.sub(r"&lt;[^&]+&gt;", lambda m: f"<i>{m.group(0)}</i>", esc(text)))
    return (f'<div class="cbox{" " + kind if kind else ""}"><div class="cbh"><span>{esc(label)}</span>'
            f'<button type="button" data-copytext="{esc(text)}">Copy</button></div><pre tabindex="0"><code>{shown}</code></pre></div>')


def chat(text: str) -> str:
    who, out = {"You": "you", "Superintendent": "superintendent"}, []
    for line in text.splitlines():
        m = re.match(r"(You|Superintendent): (.*)", line)
        if m:
            out.append([m.group(1), [m.group(2)]])
        elif line.strip():
            out[-1][1].append(line)
    return ('<div class="chat" role="group" aria-label="An example chat"><span class="chl">Example</span>'
            + "".join(f'<div class="cm {who[w]}">{b.ROLE_ICONS[who[w]]}<div><b>{w}</b>' + "".join(f"<p>{inline(x)}</p>" for x in ls) + "</div></div>" for w, ls in out)
            + "</div>")


def crew(text: str) -> str:
    out = []
    for line in filter(str.strip, text.splitlines()):
        who, _, what = line.partition(": ")
        out.append(f'<li class="{who.lower()}">{b.ROLE_ICONS[who.lower()]}<div><b>{esc(who)}</b><p>{inline(what)}</p></div></li>')
    return f'<ul class="who">{"".join(out)}</ul>'


def headline(item: str) -> tuple:
    """(the line in bold, what completes it, the rest) of one entry: a line such as "Corrected:" needs its first sentence."""
    lead, rest = re.match(r"\*\*(.+?)\*\*\s*(.*)$", item).groups()
    if re.search(r"[.!?]$", lead) and lead.count(" ") > 1:
        return lead, "", rest
    m = re.match(r"(.+?[.:])(?:\s+(?=[A-Z`\"(])|$)(.*)$", rest)
    return (lead, *m.groups()) if m else (lead, "", rest)


def changes(days: int) -> list:
    """The newest entries of CHANGELOG.md: [(date, [headline()])]."""
    out = []
    for day in re.split(r"^## ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), flags=re.M)[1:days + 1]:
        date, _, rest = day.partition("\n")
        items = [" ".join(x.split()) for x in re.findall(r"^- (.*(?:\n  .*)*)", rest, re.M)]
        out.append((date.strip(), [headline(x) for x in items]))
    return out


def in_words(date: str) -> str:
    y, m, d = date.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def to_copy(pid: str, text: str, parts) -> str:
    """The page as Markdown for "Copy page": links that work anywhere, the words of its parts, and none of the builder's own marks."""
    def link(m):
        to = re.sub(r"\.md(?=$|#)", ".html", m.group(1))
        return m.group(0) if re.match(r"[a-z]+:", to) else f"](https://{b.DOMAIN}/" + (f"{pid}.html{to}" if to[0] == "#" else posixpath.normpath(posixpath.join(posixpath.dirname(pid), to)))

    text = re.sub(r"^<!-- part: ([\w-]+) -->$", lambda m: part_plain(parts[m.group(1)].html), text, flags=re.M)
    text = re.sub(r"^<!-- changes: (\d+) -->$", lambda m: "\n\n".join(f"## {in_words(d)}\n\n" + "\n".join(" ".join(filter(None, [f"- **{a}**", more, z])) for a, more, z in items) for d, items in changes(int(m.group(1)))), text, flags=re.M)
    text = re.sub(r"^### [^|\n]+ \| (.+)$", r"### \1", text, flags=re.M)
    return re.sub(r"\]\(([^)\s]+)", link, re.sub(r"^<!-- .* -->\n+", "", text, flags=re.M))


def markdown(text: str, parts=None, name: str = "a page") -> tuple:
    """The page's HTML, its sections [(id, title)], what search knows of it [(id, title, words)], and its numbered steps [(id, title)].
    A part stands in the HTML as <!--part:name-->: Docs.doc() puts it there."""
    out, subs, find, numbered = [], [], [["", "", []]], []
    lines, i, steps = text.split("\n"), 0, 0

    def words(s: str) -> None:
        find[-1][2].append(bare(s).replace("|", " "))

    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif m := re.match(r"```(\w*)(?: (.+?))?\s*$", ln):
            j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith("```"))
            body, kind = "\n".join(lines[i + 1:j]), m.group(1)
            words(body)
            out.append({"chat": chat, "crew": crew}[kind](body) if kind in ("chat", "crew") else code_box(m.group(2) or BOXES.get(kind, kind or "Text"), body, kind))
            i = j + 1
        elif ln.startswith("<!-- office -->"):
            j = lines.index("<!-- /office -->", i)
            asked = [office_question(q) for q in "\n".join(lines[i + 1:j]).split("\n### ")[1:]]
            find.extend([q["id"], q["full"], [bare(q["raw"])]] for q in asked)
            parts.made["office"] = parts.office(asked)
            out.append("<!--part:office-->")
            find.append(["", "", []])
            i = j + 1
        elif m := re.match(r"<!-- (/?)(steps|part)(?: from (\d+))?(?:: ([\w-]+))? -->", ln):
            if m.group(2) == "part":
                words(part_words(parts[m.group(4)].html))
                out.append(f"<!--part:{m.group(4)}-->")
            elif m.group(1):
                out.append("</li></ol>")
                steps = 0
            else:
                steps = int(m.group(3) or 1)
                out.append(f'<ol class="steps" start="{steps}">')
                steps = -steps
            i += 1
        elif m := re.match(r"<!-- changes: (\d+) -->", ln):
            for date, items in changes(int(m.group(1))):
                sid = f"d-{date}"
                subs.append((sid, in_words(date)))
                find.append([sid, in_words(date), [bare(a) for a, _m, _z in items]])
                out.append(f'<h2 id="{sid}"><a href="#{sid}">{in_words(date)}</a></h2>'
                           + "".join(f'<details><summary><span>{inline(a)}{f"<i>{inline(more)}</i>" if more else ""}</span></summary><p>{inline(z)}</p></details>' if z else
                                     f'<p class="chg"><b>{inline(a)}</b> {inline(more)}</p>' for a, more, z in items))
            out.append(f'<p>Older changes are in <a href="{REPO}/blob/main/CHANGELOG.md" rel="noopener" target="_blank">CHANGELOG.md</a>.</p>')
            i += 1
        elif m := re.match(r"(##|###) (.+)", ln):
            title, sid = m.group(2).strip(), slug(m.group(2))
            level = "" if subs else ' aria-level="2"'
            find.append([sid, bare(title), []])
            if m.group(1) == "##":
                subs.append((sid, bare(title)))
                out.append(f'<h2 id="{sid}"><a href="#{sid}">{inline(title)}</a></h2>')
            elif steps:
                n = abs(steps)
                numbered.append((sid, bare(title)))
                out.append(("</li>" if steps > 0 else "") + f'<li><span class="sn" aria-hidden="true">{n}</span><h3 id="{sid}"{level}>{inline(title)}</h3>')
                steps = n + 1
            else:
                out.append(f'<h3 id="{sid}"{level}>{inline(title)}</h3>')
            i += 1
        elif re.match(r"!\[", ln):
            pics = []
            while i < len(lines) and (m := re.match(r'!\[([^\]]*)\]\((\S+) "([^"]+)"\)\s*$', lines[i])):
                pics.append(m.groups())
                i += 1
            if not pics:
                raise SystemExit(f"build_docs: a picture is written ![what it shows](file \"caption\"): {ln[:80]}")
            pics = [(*x, *picture_size(SRC / "img" / Path(x[1]).name)) for x in pics]
            out.append('<div class="pics">' + "".join(f'<figure><a href="{esc(src)}" title="Open the picture"><img src="{esc(src)}" alt="{esc(alt)}" width="{w}" height="{h}" loading="lazy"></a><figcaption>{inline(cap)}</figcaption></figure>'
                                                      for alt, src, cap, w, h in pics) + "</div>")
        elif ln.startswith("> "):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            body = [x[1:].strip() for x in lines[i:j]]
            m = re.match(r"\[!(\w+)\]", body[0])
            kind, label = NOTES[m.group(1)] if m else ("blue", "Good to know")
            words(" ".join(body[1:] if m else body))
            out.append(f'<aside class="note s-{kind}"><b>{label}</b><p>{inline(" ".join(body[1:] if m else body))}</p></aside>')
            i = j
        elif ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in lines[i:j]]
            head = rows[0]
            words(" ".join(" ".join(r) for r in rows[2:]))
            short = all(len(bare(r[-1])) < 15 for r in rows[2:])
            out.append(f'<table class="c{len(head)}{" ls" if short else ""}"><thead><tr>' + "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f'<td data-th="{esc(re.sub("[`*]", "", h))}"><div>{inline(c)}</div></td>' for h, c in zip(head, r)) + "</tr>" for r in rows[2:]) + "</tbody></table>")
            i = j
        elif re.match(r"(- |\d+\. )", ln):
            j, items, tag = i, [], "ol" if ln[0].isdigit() else "ul"
            while j < len(lines) and re.match(r"(- |\d+\. |  +\S)", lines[j]):
                if re.match(r"(- |\d+\. )", lines[j]):
                    items.append(re.sub(r"^(- |\d+\. )", "", lines[j]))
                else:
                    items[-1] += " " + lines[j].strip()
                j += 1
            words(" ".join(items))
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            i = j
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not re.match(r"(```|#|> |\||- |\d+\. |<!--|!\[)", lines[j]):
                j += 1
            if j == i:
                raise SystemExit(f"build_docs: {name} has a line this script doesn't know, so it would be left out: {ln[:100]!r}")
            words(" ".join(lines[i:j]))
            out.append(f"<p>{inline(' '.join(lines[i:j]))}</p>")
            i = j
    return "".join(out), subs, [(sid, t, " ".join(" ".join(w).split())) for sid, t, w in find if w or t], numbered


def levels(t: str, top: int) -> str:
    """The headings of a part, told to a screen reader at the level they have on this page. Their tags stay, for their looks."""
    had = [int(n) for n in re.findall(r"<h([2-6])", t)]
    return re.sub(r"<h([2-6])", lambda m: f'<h{m.group(1)} aria-level="{int(m.group(1)) - min(had) + top}"', t) if had and min(had) != top else t


def picture_size(f: Path) -> tuple:
    """(width, height) of a WebP or PNG file, from its first bytes."""
    d = f.read_bytes()[:32]
    n = lambda a, z, order="little": int.from_bytes(d[a:z], order)  # noqa: E731
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return n(16, 20, "big"), n(20, 24, "big")
    kind = d[12:16] if d[:4] == b"RIFF" else b""
    if kind == b"VP8X":
        return n(24, 27) + 1, n(27, 30) + 1
    if kind == b"VP8L":
        return (n(21, 25) & 0x3FFF) + 1, (n(21, 25) >> 14 & 0x3FFF) + 1
    if kind == b"VP8 ":
        return n(26, 28) & 0x3FFF, n(28, 30) & 0x3FFF
    raise SystemExit(f"build_docs: {f.name} is no WebP or PNG picture")


def office_question(block: str) -> dict:
    """One sticker on the site office door: "short words | The question", the answer in one paragraph, the proof in the next."""
    head, _, rest = block.partition("\n")
    short, full = [x.strip() for x in head.split("|")]
    lead, proof = [" ".join(x.split()) for x in rest.strip().split("\n\n", 1)]
    return {"id": slug(full), "short": short, "full": full, "lead": inline(lead), "proof": inline(proof), "raw": f"{lead} {proof}"}


def read_page(pid: str) -> dict:
    """site/<pid>.md: what stands between its two --- lines, and the text after them."""
    text = (SRC / f"{pid}.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n+", text, re.S)
    page = dict(re.findall(r"^(\w+): (.+)$", m.group(1), re.M)) if m else {}
    if not {"title", "lede"} <= page.keys() or (pid in LESSONS and "line" not in page):
        raise SystemExit(f"build_docs: site/{pid}.md needs a title and a lede between two --- lines at its top, and a lesson its line too")
    return {**page, "text": text[m.end():]}


# ---------- the frame ----------

class Docs:
    def __init__(self):
        self.site, self.twins = b.Site(), {}
        self.parts, self.used = Parts(self.site), {}
        self.pages = {p: read_page(p) for p in ORDER if p != SKILLS_PAGE} | {"about": read_page("about")}
        self.pages[SKILLS_PAGE] = {"title": "Skills and agents", "text": "", "lede": ""}
        self.find = []

    def name(self, pid: str) -> str:
        return self.pages[pid].get("menu", self.pages[pid]["title"])

    def frame(self, title: str, description: str, here: str, body: str, up: str = "", subs=None, head: str = "", tail: str = "", where: str = "") -> str:
        """One page: the menu, the phone bar, then the body. The page's sections stand under its own entry, and the hoist rides them."""
        sub = '<ul class="subs">' + "".join(f'<li><a href="#{esc(s)}">{esc(t)}</a></li>' for s, t in subs) + "</ul>" if subs else ""

        def entry(pid, label, num=""):
            cur = pid == here
            return (f'<li{" data-floor=" + chr(34) + pid + chr(34) if pid in LESSONS else ""}><a class="it" href="{up}{pid}.html"' + (' aria-current="page"' if cur else "")
                    + ">" + (f"<b>{num}</b>" if num else "") + f"<span>{esc(label)}</span></a>{sub if cur else ''}</li>")

        groups = "".join(f'<section class="mg" aria-labelledby="mg-{n}"><h2 id="mg-{n}">{esc(g)}</h2><ul class="ml">'
                         + "".join(entry(p, self.name(p), str(k) if g == "Learn" else "") for k, p in enumerate(ps, 1)) + "</ul></section>" for n, (g, ps) in enumerate(MENU))
        brand = (f'<a class="brand" href="{up}index.html"><img class="mark" src="{up}assets/brand/topping-out-mark-h96.png" alt=""><span class="wm" role="img" aria-label="Topping Out">'
                 '<b aria-hidden="true">Topping</b><b class="out" aria-hidden="true">Out</b></span></a>')
        find = '<button type="button" class="find" data-find><svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.5 10.5L14.5 14.5"/></svg><span>Search</span>'
        plan = (f'<nav class="plan" id="menu" aria-label="Menu"><div class="ph">{brand}<button type="button" class="planx" data-plan aria-expanded="false">Close</button></div>'
                f'<div class="haz" role="presentation"></div>{find}<kbd>Ctrl K</kbd></button><div class="menu"><ul class="ml">{entry("index", "Home")}</ul>{groups}</div>'
                '<div class="tblock"><div class="ttog"><span>Theme</span><button type="button" class="theme-toggle" data-theme-toggle>Light</button></div>'
                f'<a class="drawn" href="{up}about.html"><img src="{up}assets/brand/kai-badge-160.png" alt="" width="34" height="34"><span><small>Drawn by</small>'
                '<b>Kai Thought Architect</b></span><em>About me &rarr;</em></a></div></nav>')
        named = find.replace("data-find", 'data-find aria-label="Search"')  # in the header it shows only its picture
        mbar = (f'<header class="mbar">{brand}<span class="where">{esc(where)}</span>{named}</button>'
                '<button type="button" class="mb" data-plan aria-expanded="false">Menu</button><noscript><a class="mb" href="#menu">Menu</a></noscript></header>')
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                f'<title>{esc(title)}</title><meta name="description" content="{esc(description)}">{b.SHARE_MARK}'
                f'<link rel="icon" type="image/png" href="{up}assets/brand/topping-out-icon-128.png">{b.THEME_HEAD}{b.FONTS}<link rel="stylesheet" href="{up}look/site.css">{head}'
                '<noscript><style>.find,.theme-toggle,.pctl,.fa button,[data-copytext],[data-copypage],button[data-plan]{display:none!important}'
                '@media (max-width:900px){.site{display:flex;flex-direction:column}.plan{display:block;position:static;order:2;height:auto}.mbar noscript{margin-left:auto}}</style></noscript></head>'
                f'<body data-base="{up}"><a class="skip" href="#main">Skip to the text</a><div class="site">{plan}<div class="mainc">{mbar}{body}</div></div>'
                f'<script src="{up}look/site.js"></script>{b.THEME_TAIL}{tail}</body></html>\n')

    def foot(self, up: str) -> str:
        return f'<footer class="site-foot"><span>Topping Out</span><a href="{REPO}">Open source, MIT</a><a href="{up}about.html">About Kai</a></footer>'

    def tower(self, up: str) -> str:
        """The building of the eight lessons: the closing tower's own drawing, each floor a link to its lesson."""
        floors = [(n, p, esc(self.name(p))) for n, p in enumerate(LESSONS, 1)]
        t = b.topout_svg(floors).replace('aria-label="The building this page put up: one floor per section, and the last beam with its tree on top"',
                                         'aria-label="A building with one floor for each lesson, and the last beam with its tree on top"')
        t = resub(r'(<rect class="pl" [^>]*?width=")\d+', r"\g<1>218", t, len(LESSONS))  # the letters here are narrower than on the drawing's first page
        for _n, p, _t in floors:
            t = t.replace(f'<a class="fl" href="#{p}"', f'<a class="fl" data-floor="{p}" href="{up}{p}.html"')
        return t

    def sign(self, spec: str) -> str:
        kind, band, text = [x.strip() for x in spec.split("|")]
        return f'<p class="hsign s-{kind}" style="--r:{".9" if len(text) % 2 else "-.8"}deg"><b>{esc(band)}</b><span>{esc(text).replace("{000}", DIGITS)}</span></p>'

    # ---------- a page to read ----------

    def doc(self, pid: str) -> str:
        p, up = self.pages[pid], "../" * pid.count("/")
        body, subs, find, numbered = markdown(p["text"], self.parts, f"site/{pid}.md")
        lesson = LESSONS.index(pid) + 1 if pid in LESSONS else 0
        group = GROUP.get(pid, "About")
        self.find.append({"u": f"{pid}.html", "t": p["title"], "g": f"Lesson {lesson}" if lesson else group, **({"k": p["find"].lower()} if p.get("find") else {}),
                          "s": [["", "", bare(p["lede"])]] + [list(x) for x in find]})
        # a page to look things up in has no reading time
        minutes = "" if group == "Reference" else f'<span>{max(1, round(len(re.findall(chr(92) + "w+", p["text"])) / 220))} min read</span>'
        meta = f'<p class="dm">{minutes}<button type="button" data-copypage>Copy page</button></p>'
        kicker = f"Learn &middot; Lesson {lesson} of {len(LESSONS)}" if lesson else esc(group)
        h = [f'<main class="doc{" lesson" if lesson else ""}" id="main"><header class="dh"><p class="dk">{kicker}</p><h1>{inline(p["title"])}</h1>'
             f'<p class="dl">{inline(p["lede"])}</p>{meta}</header>' + (f'<div class="dsign">{self.sign(p["sign"])}</div>' if p.get("sign") else "")]
        if p.get("top"):
            self.used[p["top"]] = self.parts[p["top"]]
            h = [f'<main class="doc" id="main"><div class="piece p-{p["top"]}">{self.seen_from(self.parts[p["top"]].html, up)}</div>']
        end = ""
        if lesson:
            nxt = LESSONS[lesson] if lesson < len(LESSONS) else ""
            end = (f'<section class="floor" id="floor" data-lesson="{pid}" aria-labelledby="floor-h"><div class="haz" role="presentation"></div><div class="fb"><h2 id="floor-h">Floor {lesson} of {len(LESSONS)}</h2>'
                     f'<p data-say>Finished this lesson? Put its floor up. The crane does the rest.</p><p class="fa"><button type="button" class="btn main" data-up>Put up floor {lesson}</button>'
                     + (f'<a class="btn" href="{up}{nxt}.html">Next: {esc(self.name(nxt))} &rarr;</a>' if nxt else f'<a class="btn" href="{up}start/first-board.html">Now run your first board &rarr;</a>') + "</p></div></section>")
            subs = subs + [("floor", f"Floor {lesson}")] if subs else subs
        flow, here = self.placed(body, up)
        here += [p["top"]] if p.get("top") else []
        if not flow or flow[-1][0] != "text":
            flow.append(["text", ""])
        flow[-1][1] += end
        beside = ""
        if lesson:
            beside = (f'<aside class="dside" aria-label="Your tower"><div class="ds"><p class="dst"><b>Your tower</b><span data-count>0 of {len(LESSONS)}</span></p>{self.tower(up)}'
                     '<p class="dsn" data-tower-note>One floor for each lesson you finish. It is kept in this browser only.</p></div></aside>')
        elif numbered:
            beside = (f'<aside class="dside ticks" aria-label="Your steps" data-page="{pid}"><div class="ds"><p class="dst"><b>Your steps</b><span data-ticked>0 of {len(numbered)}</span></p><ol>'
                     + "".join(f'<li><input type="checkbox" data-tick="{sid}" aria-label="Step {k} is done"><a href="#{sid}"><b>{k}</b>{esc(t)}</a></li>' for k, (sid, t) in enumerate(numbered, 1))
                     + '</ol><p class="dsn">Tick them off as you go. It is kept in this browser only.</p></div></aside>')
        # what stands beside the page stands beside its first long piece of text
        size = [len(re.sub("<[^>]+>", "", t)) if kind == "text" else 0 for kind, t in flow]
        at = next((k for k, n in enumerate(size) if n > 900), size.index(max(size)))
        for k, (kind, t) in enumerate(flow):
            h.append((f'<article class="dc">{t}</article>' if kind == "text" else f'<div class="piece p-{kind}">{t}</div>') + (beside if k == at else ""))
        h.append(self.flip(pid, up) + "</main>" + self.foot(up))
        copy = self.twins[pid] = to_copy(pid, "\n\n".join(["# " + p["title"], p["lede"], p["text"]]), self.parts)
        h.append(f'<script type="text/plain" id="page-md">{copy.replace("</", "<" + chr(92) + "/")}</script>')
        head = "".join(f'<link rel="stylesheet" href="{up}look/parts/{n}.css">' for n in here if self.parts[n].css.strip())
        tail = "".join(f'<script src="{up}look/parts/{n}.js"></script>' for n in here if self.parts[n].js.strip())
        return self.frame(f'{bare(p["title"])} · Topping Out', bare(p["lede"]), pid, "".join(h), up, subs, head, tail, self.name(pid))

    def seen_from(self, t: str, up: str) -> str:
        """A part's pictures, and its links to the pages of the site before this one, as they are from the page it stands on."""
        def link(m):
            page, at = m.group(1), m.group(2) or ""
            to = page if "/" in page else MOVED.get(page + at) or MOVED.get(page)
            if not to:
                raise SystemExit(f"build_docs: a part links to {page}.html, which has no new address in MOVED")
            page, mark, at = to.partition("#")
            return f'href="{up}{page}.html{mark}{at}"'

        return re.sub(r'href="((?:skills|agents)/[\w-]+|[a-z]+)\.html(#[^"]*)?"', link, t).replace('src="assets/', f'src="{up}assets/').replace('src="raw/', f'src="{up}raw/')

    def placed(self, body: str, up: str) -> tuple:
        """The page as pieces in order, ["text", html] or [the name of a wide part, html], and the names of its parts. A part that isn't wide stands in the text."""
        flow, here, above = [], [], 1
        for k, x in enumerate(re.split(r"<!--part:([\w-]+)-->", body)):
            if k % 2:
                here.append(x)
                p = self.used[x] = self.parts[x]
                t = levels(self.seen_from(p.html, up), above + 1)
                if p.wide:
                    flow.append([x, t])
                    continue
                x = t
            elif "<h2" in x:
                above = 2
            if flow and flow[-1][0] == "text":
                flow[-1][1] += x
            elif x:
                flow.append(["text", x])
        return flow, here

    def flip(self, pid: str, up: str) -> str:
        if pid not in ORDER:
            return ""
        k = ORDER.index(pid)
        cell = lambda q, way, arrow: (f'<a class="{way}" rel="{way}" href="{up}{q}.html"><small>{arrow}</small><b>{esc(self.name(q))}</b></a>')  # noqa: E731
        return ('<nav class="pn" aria-label="Previous and next page">' + (cell(ORDER[k - 1], "prev", "&larr; Previous") if k else "<span></span>")
                + (cell(ORDER[k + 1], "next", "Next &rarr;") if k + 1 < len(ORDER) else "") + "</nav>")

    # ---------- a skill or an agent ----------

    def skill(self, pid: str) -> str:
        s, up, n = self.site, "../", self.site.by[pid]
        name, content = n["label"], b.read_content(pid)
        says, derived = b.says_and_when(n.get("use", ""))
        when = n.get("when") or derived
        kinds = dict((x, t) for _k, t, x in s.card_order())
        order = [x for _k, _t, x in s.card_order()]
        steps = b.step_of_skill()
        rel = lambda r: f'<a href="{up}{b.page_path(r["id"])}.html">{esc(s.by[r["id"]]["label"])}</a>'  # noqa: E731
        secs, md = [], [f"# {name}", "", b.cap(n["blurb"]) + ".", ""]

        def named(t):
            link = lambda m: f"[{m.group(0)}]({up}skills/{m.group(1)}.md)" if m.group(1) in s.built and m.group(1) != pid else m.group(0)  # noqa: E731
            return "".join(x if x.startswith("`") else re.sub(r"(?<![\w/-])/?(f-[a-z-]+[a-z])(?![\w-])", link, x) for x in re.split(r"(`[^`]*`)", t))

        def inline(t):
            return globals()["inline"](named(t)).replace(f'<a href="{up}skills/', f'<a class="sk" href="{up}skills/')

        def sec(title, body, plain):
            secs.append((slug(title), title, body, plain))
            md.extend([f"## {title}", "", plain, ""])

        if n.get("role"):
            sec("What it does", f'<p>{inline(n["role"])}</p>' + (f'<p>{inline(n["note"])}</p>' if n.get("note") else ""), n["role"] + " " + n.get("note", ""))
        body = f"<p>{inline(when)}</p>" if when else ""
        if n.get("slash"):
            body += f'<p class="say">Type <code>{esc(n["slash"])}</code>' + (", or say " + ", ".join(f"<q>{esc(x)}</q>" for x in says) if says else "") + ".</p>"
        if n.get("not"):
            body += f'<aside class="note s-yellow"><b>Not for</b><p>{inline(b.not_for(n["not"]))}</p></aside>'
        sec("When to reach for it", body, " ".join([when, "Not for: " + b.not_for(n["not"]) if n.get("not") else ""]))
        sec("It's working if", '<ul class="works">' + "".join(f"<li>{inline(c)}</li>" for c in content["checks"]) + "</ul>", "\n".join(f"- {c}" for c in content["checks"]))
        sec("Common questions", "".join(f"<details><summary>{inline(q)}</summary><p>{inline(a)}</p></details>" for q, a in content["faq"]),
            "\n\n".join(f"### {q}\n\n{a}" for q, a in content["faq"]))
        rels = [(t, rs) for t, rs in (("Comes after", n["after"]), ("Leads to", n["before"]), ("Uses", n["uses"]), ("Used by", n["usedBy"])) if rs]
        fits = f'<p>Step {steps[pid][0]} of the 11 every job goes through: {esc(steps[pid][1].lower())}. See <a href="{up}learn/one-job.html">One job, start to end</a>.</p>' if pid in steps else ""
        if rels or fits:
            sec("Where it fits", fits + ('<dl class="fits">' + "".join(f"<dt>{t}</dt><dd>{', '.join(rel(r) for r in rs)}</dd>" for t, rs in rels) + "</dl>" if rels else ""),
                "\n".join(f"- {t}: " + ", ".join(s.by[r["id"]]["label"] for r in rs) for t, rs in rels))
        k = order.index(pid)
        group = [x for x in order if kinds[x] == kinds[pid]]
        flip = (f'<nav class="pn" aria-label="Previous and next">' + (f'<a class="prev" rel="prev" href="{up}{b.page_path(order[k - 1])}.html"><small>&larr; Previous</small><b>{esc(s.by[order[k - 1]]["label"])}</b></a>' if k else "<span></span>")
                + (f'<a class="next" rel="next" href="{up}{b.page_path(order[k + 1])}.html"><small>Next &rarr;</small><b>{esc(s.by[order[k + 1]]["label"])}</b></a>' if k + 1 < len(order) else "") + "</nav>")
        text = self.twins[b.page_path(pid)] = "\n".join(md)
        self.find.append({"u": f"{b.page_path(pid)}.html", "t": n.get("slash") or name, "g": "Skill" if n["type"] == "skill" else "Agent",
                          "s": [["", "", b.cap(n["blurb"]) + "."]] + [[i, t, re.sub(r"[`*#]", " ", pl)] for i, t, _b, pl in secs]})
        body = (f'<main class="doc skill" id="main"><header class="dh"><p class="dk"><a href="{up}{SKILLS_PAGE}.html">Skills and agents</a> &middot; {esc(kinds[pid])} &middot; {group.index(pid) + 1} of {len(group)}</p>'
                f'<h1>{esc(name)}</h1><p class="dl">{inline(b.cap(n["blurb"]))}.</p><p class="dm"><span>{max(1, round(len(re.findall(chr(92) + "w+", text)) / 220))} min read</span><button type="button" data-copypage>Copy page</button>'
                f'<a href="{REPO}/blob/main/{esc(n.get("path", ""))}">Source</a></p></header><article class="dc">'
                + (code_box("Type this in your coding agent", n["slash"], "paste") if n.get("slash") else "")
                + "".join(f'<section><h2 id="{i}"><a href="#{i}">{esc(t)}</a></h2>{bd}</section>' for i, t, bd, _p in secs) + f"</article>{flip}</main>" + self.foot(up)
                + f'<script type="text/plain" id="page-md">{text.replace("</", "<" + chr(92) + "/")}</script>')
        return self.frame(f"{name} · Topping Out", b.cap(n["blurb"]) + ".", SKILLS_PAGE, body, up, [(i, t) for i, t, _b, _p in secs], where=name)

    def skills(self) -> str:
        """Every skill and agent, grouped by when you reach for it, and the Atlas."""
        s, up = self.site, "../"
        say = {"Order of works": ("Running a job", "The steps every job goes through, in order."), "Memory": ("Remembering", "What keeps one session's work for the next."),
               "Toolkit": ("When you need it", "The rest of the kit, for a board, a check or a tidy-up."), "Agents": ("Who it calls in", "Inspectors and helpers. You never call these yourself: the skills do.")}
        n_skill, n_agent = s.counts()
        lede = f"The {n_skill} skills and {n_agent} agents, grouped by when you reach for them. In the bot's chat you need none of them by name: say what you want."
        secs, sub, find, md = [], [], [], ["# Skills and agents", "", lede]
        for _k, title in dict((k, t) for k, t, _x in s.card_order()).items():
            ids = [x for _k2, t, x in s.card_order() if t == title]
            head, line = say[title]
            sid = slug(head)
            sub.append((sid, head))
            find.append([sid, head, " ".join(s.by[x]["label"] for x in ids)])
            md += ["", f"## {head}", "", line, ""] + [f"- [{s.by[x].get('slash') or s.by[x]['label']}]({b.SITE_URL}{b.page_path(x)}.md): {b.cap(s.by[x]['blurb'])}" for x in ids]
            secs.append(f'<h2 id="{sid}"><a href="#{sid}">{head}</a> <small>{len(ids)}</small></h2><p>{line}</p><ul class="rows">'
                        + "".join(f'<li><a href="{up}{b.page_path(x)}.html"><b>{esc(s.by[x].get("slash") or s.by[x]["label"])}</b><span>{inline(b.cap(s.by[x]["blurb"]))}</span></a></li>' for x in ids) + "</ul>")
        self.twins[SKILLS_PAGE] = "\n".join(md) + "\n"
        self.find.append({"u": f"{SKILLS_PAGE}.html", "t": "Skills and agents", "g": "Reference", "s": [["", "", lede]] + find})
        atlas = ('<h2 id="atlas"><a href="#atlas">The Skill Atlas</a></h2><p>How they hang together. Press "Play the route" to follow one job through all of them.</p>'
                 f'<div class="wide"><iframe class="tall" src="{up}raw/atlas.html" title="The Skill Atlas" loading="lazy"></iframe></div>')
        body = (f'<main class="doc skill" id="main"><header class="dh"><p class="dk">Reference</p><h1>Skills and agents</h1><p class="dl">{esc(lede)}</p></header>'
                f'<article class="dc">{"".join(secs)}{atlas}</article>{self.flip(SKILLS_PAGE, up)}</main>' + self.foot(up))
        return self.frame("Skills and agents · Topping Out", lede, SKILLS_PAGE, body, up, sub + [("atlas", "The Skill Atlas")], where="Skills and agents")

    # ---------- the front page ----------

    def front(self) -> str:
        F = b.FRONT
        gh = f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{b.BRAND_MARKS["github"]}" fill="currentColor"/></svg>'
        caps = [(9, 17.5, "You say what you want done", "it drafts the plan"), (19, 22.5, "You type go", "that one word starts the whole board"),
                *F["night_caps"][2:]]
        hero = (f'<section class="board" id="access" aria-labelledby="h"><div class="haz" role="presentation"></div><div class="bh">{self.site.mark}<div><div class="kick">{esc(F["board_kicker"])}</div>'
                f'<h1 id="h">{"".join(f"<span>{esc(x)}</span>" for x in F["headline"])}</h1>'
                '<a class="orcab" href="superintendent/set-up-the-bot.html"><img src="assets/brands/orca.png" alt="" width="46" height="46"><span><b>The Superintendent is an Orca bot</b><small>Orca is a desktop app for running coding agents. You talk to the bot there, in a chat</small></span></a>'
                '<p class="sub">Say what your software should do. It makes a board, the list of jobs that gets you there, and shows you the plan. You type <b>go</b>. '
                'Every job is built, checked by a rival model and merged with its proof. It asks you when something is yours to decide.</p>'
                '<div class="tobtns"><a class="toinst tonew" href="start/first-board.html">Run your first board &rarr;</a><a class="toinst" href="learn/drift.html">Learn it in 8 lessons</a></div>'
                f'<p class="ogh"><a href="{REPO}" rel="noopener" target="_blank">{gh}Open source on GitHub &#8599;</a><a href="learn/proof.html">The proof of one real job &rarr;</a><a href="https://orca.dev" rel="noopener" target="_blank">Get Orca &#8599;</a></p></div>'
                '<div class="jhw"><div class="jh" id="jh" role="img" aria-label="One board on site: by day you say what you want done; in the evening you type go; through the night a crane builds one floor per job, an inspection rejects a bad block and it is replaced, and each floor is merged; at dawn the tower is topped out with a flag, ready for your walk"></div>'
                f'<div class="jcap" id="jcap" aria-hidden="true"><b class="clk">09:00</b><span class="cap"><b>{caps[0][2]}</b> {caps[0][3]}</span><span class="pips"><i class="on"></i><i></i><i></i><i></i><i></i><i></i></span></div></div></div>'
                + self.demo() + self.start_strip() + "</section>")
        n = iter(range(1, 9))

        def sec(sid, sign, title, lede):
            k = next(n)
            return (f'<section class="sec" id="{sid}" aria-labelledby="{sid}-h"><div class="sec-h"><span class="n">{k:02d}</span><h2 id="{sid}-h">{title}</h2>{b.hoard_sign(sign)}</div>'
                    f'<p class="lede">{inline(lede)}</p>')

        def chip(c):
            return f'<li class="cmd">{esc(c)}</li>' if c.startswith("/") or c == "go" else f'<li class="lab">{esc(c[:-1])}</li>' if c.endswith(":") else f"<li>{esc(c)}</li>"

        pillars = [(t, w, ["You type:", "go"] if k == 0 else chips) for k, (t, w, chips) in enumerate(F["pillars"])]
        posters = (sec("pillars", "pillars", "Why Topping Out", "Named for the day a building's last beam goes on. Here, it's the day every job on a board is done: the project tops out, and the next one starts from it.")
                   + '<div class="hoard" id="hoard"><div class="haz" role="presentation"></div><div class="pillars">' + "".join(
                       f'<article class="pil s-{kind}"><p class="pb">{esc(band)}</p><div class="sgn"><svg class="pic" viewBox="0 0 160 160" role="img" aria-label="{esc(sign)}">{svg}</svg></div>'
                       f'<div class="pt"><h3>{esc(t)}</h3><p class="pw">{inline(w)}</p><ul class="pf">{"".join(chip(c) for c in chips)}</ul></div></article>'
                       for (t, w, chips), (kind, band, sign, svg) in zip(pillars, b.SIGNS)) + "</div></div></section>")
        lessons = (sec("lessons", "route", "Learn it in eight lessons", "Read them in order, or jump around. Each lesson you finish puts a floor on your tower, and after the eighth it tops out.")
                   + '<ol class="less">' + "".join(f'<li data-floor="{p}"><a href="{p}.html"><span class="ln">{k}</span><span class="lt"><b>{esc(self.pages[p]["title"])}</b><span>{inline(self.pages[p]["line"])}</span></span></a></li>'
                                                   for k, p in enumerate(LESSONS, 1)) + "</ol></section>")
        views = [("superintendent/while-it-runs", "superintendent", "The Superintendent", "Its board, and what it does while you are away"), ("guides/one-job-by-hand", "guides", "Guides", "One job by hand, a night shift, a server of your own"),
                 (SKILLS_PAGE, "atlas", "Skills and agents", "Every skill and inspector, and how they hang together"), ("reference/files", "reference", "Reference", "The rules, the files it writes, the words it uses")]
        look = (sec("see", "see", "Look around", "Already know what you're after? Go straight there, or search.") + '<div class="reg"><section class="reg-set"><ul class="reg-c four">' + "".join(
            f'<li><a class="card" href="{u}.html"><span class="shot"><img class="pl" src="assets/see/{pic}-light.webp" alt="" loading="lazy" width="840" height="{1110 if pic == "atlas" else 1350}">'
            f'<img class="pd" src="assets/see/{pic}-dark.webp" alt="" loading="lazy" width="840" height="{1110 if pic == "atlas" else 1350}"><i class="bolts" aria-hidden="true"></i></span>'
            f'<span class="tb"><span class="tt"><b>{esc(t)}</b><span>{esc(w)}</span></span></span><span class="go">Open<i aria-hidden="true">&rarr;</i></span></a></li>' for u, pic, t, w in views) + "</ul></section></div></section>")
        self.find.append({"u": "index.html", "t": "Topping Out", "g": "Home", "s": [["", "", "The Superintendent is an Orca bot. Say what your software should do. It makes a board, shows you the plan, you type go, and it runs every job."]]})
        body = f'<main id="main"><div class="wrap">{hero}{posters}{lessons}{look}{self.closer()}</div></main>' + self.foot("")
        tail = b.THREE_JS + b.TOWER_JS.replace("__CAPS__", json.dumps(caps)) + b.BUILD_JS + self.welcome() + b.TOUCH_JS
        subs = [("access", "In short"), ("oj", "Watch it run a board"), ("start-it", "Start it"), ("pillars", "Why Topping Out"), ("lessons", "Eight lessons"), ("see", "Look around"), ("top-out", "Top out")]
        head = (f'<script>(function(m,h){{if({{}}.hasOwnProperty.call(m,h))location.replace(m[h])}})({json.dumps(self.moved()["index"])},location.hash.slice(1))</script>'
                '<link rel="stylesheet" href="look/front.css">')
        return self.frame("Topping Out", DESCRIPTION, "index", body, "", subs, head=head, tail=tail, where="Home")

    def demo(self) -> str:
        """The Superintendent's board as it is on today's site; only its first scene changes: a typed go."""
        keep = b.COMMISSION_SCENES[0]
        b.COMMISSION_SCENES[0] = (*keep[:6], "You type go", "You\u2019ve read the plan. The Superintendent can now run the board.", keep[-1])
        t = b.commission_html()
        b.COMMISSION_SCENES[0] = keep
        for old, new in ((r"<code>/goal commission: .*?</code>", '<code>A builder on every job.<br>I merge each one, once every check has passed.<br>Say "go" to start.<br><b>&gt; go</b></code>'),
                         (r"Give <code>/f-commission</code> a goal, review the charter and paste the grant line\.", "Say what you want done, read the plan and type go."),
                         (r'href="superintendent\.html">How a commission works', 'href="superintendent/while-it-runs.html">What it does while it runs'),
                         (r"<span>One session runs every job\.</span>", "<span>One Orca bot runs every job, in one chat.</span>"),
                         (r"(?<=example board</a>\.)</span>", " You set both limits, and both can be 0.</span>"), (r"<span>Spend cap <b>", "<span>Extras limit <b>"), (r"<span>Rehearsal <b>", "<span>Testing limit <b>"),
                         (r'(?<=decoding="async">)</div>', '<b class="sw-tag"><img src="assets/brands/orca.png" alt="" width="22" height="22">Orca bot</b></div>')):
            t, hits = re.subn(old, lambda _m, new=new: new, t, flags=re.S)
            if hits != 1:
                raise SystemExit(f"build_docs: the Superintendent's board no longer has {old!r}")
        return t

    def start_strip(self) -> str:
        step = lambda n, title, plate, cap: f'<li><span class="tn">{n}</span><span class="tt">{title}</span>{plate}<div class="tcap"><p>{cap}</p></div></li>'  # noqa: E731
        return ('<div class="bb"><div class="access" id="start-it"><div class="bbh"><span class="al">Start it</span><b>Set it up once, then say what you want</b><a href="start/first-board.html">Every step, with pictures of what you see &rarr;</a></div>'
                '<p class="bef">First: <a href="start/what-you-need.html">what you need</a>, <a href="start/what-you-need.html#what-it-costs">what it costs</a> and <a href="start/first-board.html#what-you-agree-to">what you agree to</a>.</p><ol class="tsteps three">'
                + step(1, "Put it in your project", plate("Paste into your agent", b.NEW_HERE_SETUP), "In your project&rsquo;s folder. It asks only what it can&rsquo;t find out, and lists the files it added. Commit and push them.")
                + step(2, "Make the Orca bot", plate("Then, in a terminal", SET_UP_BOT, "In Orca", "<kbd>Bots +</kbd> then <kbd>New bot</kbd><br>Name <kbd>Superintendent</kbd><br>Agent <kbd>Claude</kbd>"),
                       '<a href="start/first-board.html#make-the-bot-in-orca">See the form</a>. The command gives the bot a timer that wakes it, and a guard that checks its merges. You can switch it to GPT or Gemini later. No Orca? <a href="superintendent/without-orca.html">Run it without</a>.')
                + step(3, "Say it, then go", b.try_plate("In the bot&rsquo;s chat, in Orca", "Take the bookshop to launch. A customer can find a book, pay for it and get a refund.", "go", '<div class="talt"><span>It shows you the plan. You answer</span><q class="big">go</q></div>'),
                       'First it cuts your wish into jobs and <a href="superintendent/charter-and-go.html#no-board-yet-it-makes-one-with-you">shows you the cut</a>. Your go covers that goal, within its limits: it may add or split a job, and anything bigger comes back to you.')
                + "</ol></div></div>")

    def closer(self) -> str:
        repo = b.INSTALL["repo"]
        return ('<section class="closer" id="top-out" aria-labelledby="closer-h"><div class="haz" role="presentation"></div><div class="cl">'
                f'<div class="clh">{self.site.mark}<div><span class="clk">The last beam</span><h2 id="closer-h">Top out your <em>first board.</em></h2>'
                '<p class="cll">This tower has one floor for each lesson. Yours starts with one word.</p></div></div>'
                '<div class="cldo"><p class="clgo"><a class="main" href="start/first-board.html">Run your first board &rarr;</a><a href="learn/drift.html">Start lesson 1 &rarr;</a></p>'
                f'<div class="clrepo"><a class="gh" href="{REPO}" rel="noopener" target="_blank"><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path fill="currentColor" d="{b.GH_MARK}"/></svg>'
                f'<span><b>{esc(repo).replace("/", "/<wbr>")}</b><small>Open source on GitHub · MIT</small></span><i aria-hidden="true">&#8599;</i></a></div></div>'
                f'<div class="clside">{self.tower("")}</div></div><div class="clgnd"><p><b>Ground level</b><span data-tower-note>Each floor is a lesson. Pick one to read it.</span></p>'
                '<button type="button" class="rebuild" hidden>Knock it down and build it again &#8635;</button></div></section>')

    def welcome(self) -> str:
        """Kai's welcome, on the front page only."""
        t = b.WELCOME_JS
        for old, new in ((r'if(!force&&/(about|start)\.html$/.test(location.pathname))return;', ""), ("start.html", "start/what-it-is.html"), ("Start with the two-minute page.", "Start with what it is.")):
            if old not in t:
                raise SystemExit(f"build_docs: the welcome no longer has {old!r}")
            t = t.replace(old, new)
        return t


    # ---------- only on the site itself ----------

    def nowhere(self) -> str:
        """404.html: GitHub Pages shows it at any address it doesn't know, so its links start at the root."""
        doors = [("start/what-it-is", "New here?"), ("start/first-board", "Want to start?"), ("learn/drift", "Here to learn?"), ("superintendent/problems", "Something doesn't work?")]
        body = ('<main class="doc" id="main"><header class="dh"><p class="dk">404</p><h1>No such floor</h1><p class="dl">There is nothing at this address. The page may have moved, or it was never built.</p></header>'
                f'<div class="dsign">{self.sign("red | Mind the gap | The lift goes to every floor but this one.")}</div>'
                '<article class="dc"><p>Press <b>Ctrl K</b> to search, or take one of these:</p><ul>'
                + "".join(f'<li>{esc(q)} <a href="/{p}.html">{esc(self.name(p))}</a></li>' for p, q in doors) + "</ul></article></main>" + self.foot("/"))
        return self.frame("No such floor · Topping Out", "There is nothing at this address.", "404", body, "/", where="No such floor")

    def moved(self) -> dict:
        """{old page: {a place on it: where that is now}}. The place "" is the page itself; the front page has kept its address."""
        page = lambda to: to.partition("#")[0] + ".html" + "".join(to.partition("#")[1:])  # noqa: E731
        out = {"index": {k: page(v) for k, v in FRONT_MOVED.items()}}
        for k, v in MOVED.items():
            out.setdefault(k.partition("#")[0], {})[k.partition("#")[2]] = page(v)
        for x in self.site.built:  # a skill or an agent on the two old lists has a page of its own
            old = x.replace("agents/", "agent-")
            out["skills"][old] = out["atlas"][old] = out["atlas"][f"lk-{old}"] = f"{b.page_path(x)}.html"
        return out

    def forwards(self) -> dict:
        """{old address: a page that sends a visitor on}, also to the right place on the new page."""
        out = {}
        for old, places in self.moved().items():
            if old == "index":
                continue
            go, at, name = places[""], {k: v for k, v in places.items() if k}, self.name(MOVED[old].partition("#")[0])
            out[f"{old}.html"] = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(name)} · Topping Out</title>'
                                  f'<link rel="canonical" href="{b.SITE_URL}{go.partition("#")[0]}"><script>(function(m,h){{location.replace({{}}.hasOwnProperty.call(m,h)?m[h]:{json.dumps(go)})}})({json.dumps(at)},location.hash.slice(1))</script>'
                                  f'<meta http-equiv="refresh" content="1;url={go}"></head><body><p>This page has moved: <a href="{go}">{esc(name)}</a></p></body></html>\n')
        return out

    def for_machines(self) -> dict:
        """The Markdown twin of every page, llms.txt, llms-full.txt, sitemap.xml and robots.txt."""
        link = lambda p: f"- [{self.name(p)}]({b.SITE_URL}{p}.md): {bare(self.pages[p]['lede'] or self.pages[p]['title'])}"  # noqa: E731
        llms = ["# Topping Out", "", "> " + b.readme_lead(), "", DESCRIPTION, "", f"Open source (MIT): {REPO}. Every page below is Markdown; the same address ending in .html is the page itself.", ""]
        for group, pages in MENU:
            llms += [f"## {group}", ""] + [link(p) for p in pages] + [""]
        llms += ["## Optional", "", link("about"), f"- [Everything in one file]({b.SITE_URL}llms-full.txt): every guide, lesson and reference page, the skills and agents too", ""]
        order = ORDER + ["about"] + sorted(p for p in self.twins if p.startswith(("skills/", "agents/")))
        full = ["# Topping Out: the whole documentation", "", "> " + b.readme_lead(), ""]
        for p in order:
            full += ["", "---", "", f"Source: {b.SITE_URL}{p}.md", "", self.twins[p].strip(), ""]
        urls = "".join(f"<url><loc>{esc(b.SITE_URL + u)}</loc></url>\n" for u in ["", *(f"{p}.html" for p in order)])
        twins = {**self.twins, "skills": self.twins[SKILLS_PAGE]}  # skills.md: the address of that list on the site before this one
        return {**{f"{p}.md": t.strip() + "\n" for p, t in twins.items()}, "llms.txt": "\n".join(llms), "llms-full.txt": "\n".join(full),
                "sitemap.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
                "robots.txt": f"# every crawler is welcome, AI crawlers included\nUser-agent: *\nAllow: /\n\nSitemap: {b.SITE_URL}sitemap.xml\n"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--out", help="a preview, in a new folder or one this script made")
    where.add_argument("--live", action="store_true", help="docs/, the site at " + b.DOMAIN)
    where.add_argument("--check", action="store_true", help="make and check what --live would write, and leave docs/ as it is")
    args = ap.parse_args()
    b.check_locked_terms(DESCRIPTION)
    goal, mark = Path(args.out).resolve() if args.out else b.OUT, ".made-by-build-docs"
    if args.out and goal.exists() and any(goal.iterdir()) and not (goal / mark).exists():
        raise SystemExit(f"build_docs: {goal} holds other files. Name a new folder.")
    # the whole site is made and checked in a folder of its own, so an error on the way leaves the last one as it was
    with tempfile.TemporaryDirectory(prefix="build-docs-") as made:
        out = Path(made) / "site"
        shutil.copytree(b.OUT / "assets", out / "assets")
        pages, more, moved = build(out, args.live or args.check)
        dead = dead_links(out, moved)
        for d in dead:
            print("DEAD LINK", d)
        if args.check:
            print(f"checked {pages} pages{more}")
            return 1 if dead else 0
        if dead and args.live:
            print(f"{goal} is as it was: put the links right first")
            return 1
        if args.live:
            shutil.rmtree(out / "assets")
        else:
            (out / mark).write_text("", encoding="utf-8")
            goal.mkdir(parents=True, exist_ok=True)
        put_in_place(out, goal, ("content", "assets") if args.live else ())
    stale = stale_previews() if args.live else []
    if stale:
        print(f"WARN pictures on the front page taken before their page last changed (node scripts/previews.mjs, then build again): {', '.join(stale)}")
    print(f"wrote {goal}: {pages} pages{more}")
    return 1 if dead else 0


def put_in_place(made: Path, goal: Path, stays: tuple) -> None:
    """The site just made takes the place of the last one. When that fails on the way (a file another program holds, a full disk), the last one comes back."""
    with tempfile.TemporaryDirectory(prefix=".site-before-", dir=goal.parent) as hold:  # beside it, so on the same disk: a folder moves there whole or not at all
        had, moved = [f.name for f in goal.iterdir() if f.name not in stays], []
        try:
            for name in had:
                (goal / name).rename(Path(hold) / name)
                moved.append(name)
            shutil.copytree(made, goal, dirs_exist_ok=True)
        except BaseException:
            for f in list(goal.iterdir()):
                if f.name in moved or f.name not in (*had, *stays):
                    shutil.rmtree(f) if f.is_dir() else f.unlink()
            for name in moved:
                (Path(hold) / name).rename(goal / name)
            print(f"build_docs: {goal} is as it was")
            raise


def build(out: Path, live: bool) -> tuple:
    """Every file of the site into `out`. Gives back the number of pages, what else to say about it, and where the old addresses lead."""
    site, count = Docs(), 0

    def write(rel: str, text: str) -> None:
        nonlocal count
        if b.SHARE_MARK in text:
            title, says = (html.unescape(x) for x in re.search(r'<title>(.*?)</title><meta name="description" content="(.*?)">' + b.SHARE_MARK, text).groups())
            tags = '<meta name="robots" content="noindex">' if not live or rel == "404.html" else b.share_tags(rel, title, says) + (b.site_json_ld(DESCRIPTION) if rel == "index.html" else "")
            text = text.replace(b.SHARE_MARK, tags, 1)
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(text, encoding="utf-8", newline="\n")
        count += rel.endswith(".html")
        if chr(0x2014) in text and not rel.startswith("look/"):
            print(f"WARN em dash in {rel}")

    write("index.html", site.front())
    for pid in [p for p in ORDER if p != SKILLS_PAGE] + ["about"]:
        write(f"{pid}.html", site.doc(pid))
    write(f"{SKILLS_PAGE}.html", site.skills())
    for pid in sorted(site.site.built):
        write(f"{b.page_path(pid)}.html", site.skill(pid))
    shutil.copytree(SRC / "img", out / "img")
    b.write_raw(out, RAW_FRAMES, DESCRIPTION)
    write("look/site.css", b.BASE_CSS + b.BUILD_CSS + CSS + b.PHONE_CSS)
    write("look/front.css", b.FRONT_CSS + FRONT_LOOK)
    write("look/site.js", script(b.SHELL_JS) + "\n" + JS)
    for name, p in site.used.items():
        for kind in ("css", "js"):
            if getattr(p, kind).strip():
                write(f"look/parts/{name}.{kind}", getattr(p, kind).strip().replace(":where(.piece)", f":where(.p-{name})") + "\n")
    write("look/search.js", "window.TO_FIND=" + json.dumps(site.find, ensure_ascii=False, separators=(",", ":")) + ";\n")
    pages, old = count, site.forwards() if live else {}
    if live:
        # search engine ownership files stand at the site root, kept forever; not pages, so never in sitemap.xml or llms.txt
        for name, text in {".nojekyll": "", "CNAME": b.DOMAIN + "\n", **b.SITE_KEYS, "404.html": site.nowhere(), **old, **site.for_machines()}.items():
            write(name, text)
    return pages, f", and {len(old)} old addresses that forward" if live else "", site.moved()


def stale_previews() -> list:
    """The cards under "Look around" whose page changed since its picture was taken (previews.mjs notes each page's hash in sources.json)."""
    seen = json.loads((b.OUT / "assets/see/sources.json").read_text(encoding="utf-8"))
    return [page for page, was in seen.items() if not (b.OUT / page).exists() or hashlib.sha1((b.OUT / page).read_bytes()).hexdigest() != was]


def dead_links(out: Path, moved: dict) -> list:
    """Every link between pages, every search result and every old address has to lead to a page, and to a place that is on it."""
    pages = {f.resolve(): f.read_text(encoding="utf-8") for f in out.rglob("*.html") if f.relative_to(out).parts[0] != "raw"}
    ids, dead = {f: set(re.findall(r'\bid="([^"]+)"', t)) for f, t in pages.items()}, set()
    for f, text in pages.items():
        for to, at in re.findall(r'(?:href|src)="([^"#?]*)(?:\?[^"#]*)?(?:#([^"]*))?"', text):
            if "'+" in to or re.match(r"[a-z]+:", to):
                continue
            goal = (out / to[1:] if to[0] == "/" else f.parent / html.unescape(to)).resolve() if to else f
            if not goal.exists() or (at and goal in ids and html.unescape(at) not in ids[goal]):
                dead.add(" -> ".join([f.relative_to(out).as_posix(), to + ("#" + at if at else "")]))
    for old, places in moved.items():
        for place, to in places.items():
            goal, at = (out / to.partition("#")[0]).resolve(), to.partition("#")[2]
            if goal not in ids or (at and at not in ids[goal]):
                dead.add(f"{old}.html#{place}, an old address -> {to}")
    found = (out / "look/search.js").read_text(encoding="utf-8")
    for page in json.loads(found[found.index("["):found.rindex("]") + 1]):
        goal = (out / page["u"]).resolve()
        dead.update(f"search -> {page['u']}#{at}" for at, *_ in page["s"] if at and at not in ids.get(goal, ()))
        if goal not in ids:
            dead.add(f"search -> {page['u']}")
    return sorted(dead)


if __name__ == "__main__":
    raise SystemExit(main())
