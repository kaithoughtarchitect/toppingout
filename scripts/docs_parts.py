"""The moving parts of the pages: each one is cut out of the page of build_site.py that draws it, with only the styles it
uses. A page asks for one with <!-- part: name -->. Part.wide: it is wider than the text and stands across the page.
"""
import html
import re
from dataclasses import dataclass

import build_site as b
from docs_look import PLUMB

esc = b.esc


@dataclass
class Part:
    html: str
    css: str = ""
    js: str = ""
    wide: bool = True


# ---------- cutting ----------

def cut(page: str, sel: str) -> str:
    """The one element that #id or .class names, whole, with its tags balanced."""
    if sel[0] == "#":
        m = re.search(rf'<([a-z][\w-]*)[^<>]*\bid="{re.escape(sel[1:])}"[^<>]*>', page)
    else:
        m = re.search(rf'<([a-z][a-z0-9-]*)\b[^<>]*\bclass="(?:[^"]* )?{re.escape(sel[1:])}(?: [^"]*)?"[^<>]*>', page)
    if not m:
        raise SystemExit(f"docs_parts: today's site has no {sel} any more")
    depth = 0
    for k in re.finditer(rf"<(/?){m.group(1)}\b[^<>]*?(/?)>", page[m.start():]):
        depth += -1 if k.group(1) else 0 if k.group(2) else 1
        if depth == 0:
            return page[m.start():m.start() + k.end()]
    raise SystemExit(f"docs_parts: {sel} is never closed")


def swap(t: str, *pairs) -> str:
    """Each (old, new) in turn. An old text that is gone stops the build: then the wording of the part has moved on."""
    for old, new in pairs:
        if old not in t:
            raise SystemExit(f"docs_parts: a part no longer has {old[:80]!r}")
        t = t.replace(old, new)
    return t


def resub(pattern: str, new, t: str, at_least: int = 1) -> str:
    """The same with a pattern: it has to be found at least so many times."""
    t, n = re.subn(pattern, new, t, flags=re.S)
    if n < at_least:
        raise SystemExit(f"docs_parts: a part no longer has {pattern[:80]!r}")
    return t


def words(t: str) -> str:
    """What a reader sees of it, for the search."""
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", t, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def plain(t: str) -> str:
    """The same as lines of a list, for "Copy page": a part with switches as it stands at first."""
    t = re.sub(r"<(script|style|svg|button|iframe)\b.*?</\1>", " ", t, flags=re.S)
    for other in (".c-mb", ".y-lv", ".rvkey", ".rvmore", ".kc-res"):
        while re.search(rf'class="(?:[^"]* )?{re.escape(other[1:])}(?: [^"]*)?"', t):
            t = t.replace(cut(t, other), " ", 1)
    t = re.sub(r"</(?:tr|li|p|h\d|summary|dt|dd|div|figcaption|small)>|<br>", "\n", t)
    rows = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)).split()) for x in t.split("\n")]
    return "\n".join(f"- {x}" for x in rows if re.search(r"\w{2}", x))


# ---------- its styles ----------

def blocks(css: str) -> list:
    """[(what stands before the brace, what stands inside it)], one level deep."""
    css, out, i = re.sub(r"/\*.*?\*/", "", css, flags=re.S), [], 0
    while (j := css.find("{", i)) >= 0:
        depth, k = 1, j + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        out.append((css[i:j].split(";")[-1].strip(), css[j + 1:k - 1]))
        i = k
    return out


def split_list(sel: str) -> list:
    """A selector list at its own commas, not at those inside :is(a, b)."""
    out, depth = [""], 0
    for c in sel:
        depth += (c == "(") - (c == ")")
        if c == "," and not depth:
            out.append("")
        else:
            out[-1] += c
    return [x.strip() for x in out if x.strip()]


def styles(css: str, t: str, js: str = "") -> str:
    """The rules that can match something in `t`, kept inside .piece. Classes a script adds are the words in `js`."""
    known = set(" ".join(re.findall(r'class="([^"]*)"', t)).split()) | set(re.findall(r'\bid="([^"]*)"', t)) | set(re.findall(r"[\w-]+", js))

    def mine(sel: str) -> bool:
        names = re.findall(r"[.#](-?[a-zA-Z_][\w-]*)", re.sub(r":not\([^)]*\)|\[[^\]]*\]", "", sel))
        return bool(names) and all(n in known for n in names)

    def inside(sel: str) -> str:
        m = re.match(r"(:root\S*|html\S*)\s+(.+)", sel, re.S)
        return f"{m.group(1)} :where(.piece) {m.group(2)}" if m else f":where(.piece) {sel}"

    def keep(css: str) -> str:
        out = []
        for head, body in blocks(css):
            if head.startswith(("@media", "@supports", "@container")):
                inner = keep(body)
                if inner:
                    out.append(f"{head}{{{inner}}}")
            elif head.startswith("@keyframes"):
                frames.append((head.split()[1], f"{head}{{{body}}}"))
            elif not head.startswith("@"):
                sels = [inside(re.sub(r"(^|(?<=[\s>+~(]))main(?=[.#\[:\s])", "div", s)) for s in split_list(head) if mine(s)]
                if sels:
                    out.append(f"{','.join(sels)}{{{body}}}")
        return "\n".join(out)

    frames = []
    kept = keep(css)
    return kept + "\n" + "\n".join(f for name, f in frames if re.search(rf"\b{re.escape(name)}\b", kept))


# ---------- the parts ----------

def script(s: str) -> str:
    return re.sub(r"^\s*<script>|</script>\s*$", "", s)


class Parts:
    """Each part is a method, made once. Today's pages are made once as well."""

    def __init__(self, site: "b.Site"):
        self.site, self.pages, self.made = site, {}, {}

    def __getitem__(self, name: str) -> Part:
        if name not in self.made:
            make = getattr(self, "part_" + name.replace("-", "_"), None)
            if not make:
                raise SystemExit(f"docs_parts: there is no part called {name}")
            self.made[name] = make()
        return self.made[name]

    def page(self, name: str) -> str:
        if name not in self.pages:
            self.pages[name] = getattr(self.site, name)()
        return self.pages[name]

    def look(self, name: str) -> str:
        """That page's own styles, without the ones every page has."""
        css = re.search(r"<style>(.*?)</style></head>", self.page(name), re.S).group(1)
        return css.removeprefix(b.BASE_CSS).removesuffix(b.PHONE_CSS) + b.PHONE_CSS

    def part_board(self) -> Part:
        """The example board under a commission, a page of its own in a frame."""
        return Part('<iframe class="tall" src="raw/commission-board.html" title="An example board, run by a Superintendent" loading="lazy"></iframe>')

    def part_plumb(self) -> Part:
        return Part(PLUMB, wide=False)

    def of(self, page: str, t: str, js: str = "", extra: str = "") -> Part:
        """A part made of `t`, with what it uses of that page's styles. A button that opened a pane there is a link here."""
        small = "\n@media (max-width:760px){.rw,.ry{font-size:11px;letter-spacing:.06em}.ry q,.ry em{font-size:12px}.ry:has(>i+b:last-child){flex-wrap:nowrap}}" if page in ("order", "playbooks") else ""
        css = self.look(page).replace("h5 button", "h5 :is(button,a)") + extra + small
        return Part(t, styles(css, t, js), script(js))

    # --- who does what, and the steps of a job. Both have the same two switches ---

    SWITCHES = ('<div class="rset"><div class="ropt"><div class="rsw" role="group" aria-label="Crew"><span>Crew</span>'
                '<button type="button" data-set="crew" data-v="fb" aria-pressed="true">Foreman + builder</button>'
                '<button type="button" data-set="crew" data-v="mb" aria-pressed="false">Master builder</button></div>'
                '<p class="c-fb">The foreman plans, writes each work order and checks every change. It never writes product code. The builder builds.</p>'
                '<p class="c-mb">One session plans the job and builds it. Every review is still done by someone else.</p></div>'
                '<div class="ropt"><div class="rsw" role="group" aria-label="Your yes"><span>Your yes</span>'
                '<button type="button" data-set="yes" data-v="up" aria-pressed="true">Up front</button>'
                '<button type="button" data-set="yes" data-v="lv" aria-pressed="false">Live</button></div>'
                '<p class="y-up">You type <code>go</code> to the Superintendent&rsquo;s plan. That is your yes at every <span class="ry ry-g up"><i aria-hidden="true"></i></span> mark, for every job on the board. '
                'A stop holds that line of work and asks you.</p>'
                '<p class="y-lv">You stay, and run one job by hand. At every <span class="ry ry-g lv"><i aria-hidden="true"></i></span> mark it waits for your word: go, open the PR, merge.</p></div></div>')
    YES = (("Yes given up front, in a /goal", "Yes given up front, with your go"), ("Your word only: never a /goal&rsquo;s", "Your word only: your go never covers it"),
           ("<em>/goal</em>", "<em>go</em>"))
    STEPS = {1: ("shape-the-idea", "settle-what-is-still-open"), 2: ("write-the-plan", "write-the-plan"), 3: ("check-the-plan", "have-strangers-read-it"), 4: ("cut-into-tickets", "cut-it-into-jobs"),
             5: ("start-the-shift", "start-the-shift"), 6: ("build", "build"), 7: ("inspect", "inspect"), 8: ("open-the-pr", "open-the-pull-request"), 9: ("review-the-pr", "review-the-pull-request"),
             10: ("merge", "merge"), 11: ("close", "close")}

    def desk(self, root: str, t: str) -> str:
        """What the switches of a part look for around it. `js`: as today's page is once its script has run."""
        return f'<div id="{root}" class="js" data-desk data-crew="fb" data-yes="up" data-host="0"><section class="spage ovw rv{" crw" if root == "roles" else ""}">{t}</section></div>'

    def step_links(self, t: str) -> str:
        """The step cards open their step in the text around them."""
        for _n, (old, new) in self.STEPS.items():
            t = re.sub(rf'<button type="button" data-open="{old}">(.*?)</button>', rf'<a href="#{new}">\1</a>', t)
        if "data-open" in t:
            raise SystemExit("docs_parts: a step card still opens a pane of the page it comes from")
        return resub(r'<span class="rvmore">.*?<span aria-hidden="true">&rarr;</span></span>', '<span class="rvmore">What happens <span aria-hidden="true">&darr;</span></span>', t, 11)

    def part_crews(self) -> Part:
        zones = re.split(r'(?=<div class="rvz">)', cut(self.page("playbooks"), "#crews-map"))
        gh = f"https://github.com/{b.INSTALL['repo']}/blob/main/"
        t = self.SWITCHES + cut(zones[0], ".rvkey") + "".join(zones[1:]).removesuffix("</section>")
        for tab, to, more in (("f", gh + "Foreman-Playbook.md", "The foreman&rsquo;s playbook"), ("b", gh + "Builder-Playbook.md", "The builder&rsquo;s playbook"), ("m", gh + "METHOD.md", "Its job, step by step"),
                              ("i", "../reference/skills-and-agents.html#who-it-calls-in", "Each inspector, one by one"), ("y", "../reference/rules.html", "What your go covers")):
            t, n = re.subn(rf'(<h5><)button type="button" data-rtab="{tab}">(.*?)</button>(.*?<span class="rvmore">).*?( <span aria-hidden="true">)', rf'\1a href="{to}">\2</a>\3{more}\4', t, count=1, flags=re.S)
            if n != 1:
                raise SystemExit(f"docs_parts: the crew map has no card {tab}")
        t = swap(t, *self.YES, ("Start each job: one <code>/goal</code> line, or &ldquo;go&rdquo; live", "Start the work with one word: go"),
                 ("Give your word for each act that needs it", "Answer the calls that are yours"), ("<i>You merge</i>", "<i>Merge</i>"),
                 ("<small>Nothing merges without your yes.</small>", '<small class="y-up">The Superintendent does it, unless you kept the merge for yourself.</small><small class="y-lv">Nothing merges without your word.</small>'),
                 ("Read the morning report, or watch the PR live", "Try the result yourself at the end"))
        t = resub(r'<span class="pbsay">.*?</q></span>', "", t)
        t = resub(r'<p class="rvnote">Your first job asks.*?</p>', '<p class="rvnote">The Superintendent suggests one for each job and asks you. Until you answer, a builder does it. By hand, your first job asks, and your answer holds until you say another.</p>', t)
        t = resub(r'<p class="rvnote">Every step in order.*?</p>', '<p class="rvnote">What each of them does, step by step: <a href="one-job.html">One job, start to end &rarr;</a></p>', t)
        return self.of("playbooks", self.desk("roles", t), b.CREWS_JS, "\n.crl{letter-spacing:.03em}")

    def route(self) -> dict:
        t = self.step_links(cut(self.page("order"), "#overview-map"))
        return {k: cut(t, "." + k) for k in ("rvkey", "rva", "rvb", "rvj", "rvtop")}

    def part_plan_steps(self) -> Part:
        z = self.route()
        t = z["rva"] + z["rvb"]
        t = resub(r'<p class="rvnote">.*?</p>', "", t)
        t = resub(r'<b>Once per <span class="gt".*?</span></b>', "<b>Once per board</b>", t)
        t = swap(t, ("Plan it, check it, cut it into tickets. No code yet.", "Plan it, check it, cut it into jobs. No code yet."), ("Cut into tickets", "Cut into jobs"), ("Nothing written until you say go.", "Written once you agree to the cut."),
                 ('<a href="board.html">See an example board &rarr;</a>', '<a href="../superintendent/while-it-runs.html">See a whole board &rarr;</a>'))
        t = resub(r'<div class="rvy">.*?</div>', '<div class="rvy"><span class="ry ry-w"><i aria-hidden="true"></i><b>You see it first</b></span></div>', t)
        return self.of("order", self.desk("order", t))

    def part_topped_out(self) -> Part:
        t = resub(r"Once 100 jobs have merged.*?</p>", "</p>", self.route()["rvtop"])
        return self.of("order", self.desk("top", f'<div class="rvz rvt">{t}</div>'))

    def part_job_steps(self) -> Part:
        z = self.route()
        t = swap(self.SWITCHES + z["rvkey"] + z["rvj"], *self.YES, ("Only under your /goal, or on your word.", "Only under your go, or on your word."),
                 ("<b>For every ticket</b>", "<b>For every job</b>"), ("A fresh foreman reads the notes, then the code.", "The foreman reads the notes, then the code."), ("Next ticket: a fresh session, started from files, at step 05", "Next job: from the files again, at step 05"),
                 ("<b>Your word only</b><q>greploop</q>", "<b>A fourth round asks you</b>"), ("<b>Your word only</b><q>tracker transition</q>", "<b>Moving your ticket asks you</b>"))
        return self.of("order", self.desk("order", t), b.CREW_JS)

    def part_seats(self) -> Part:
        t = swap(cut(self.page("front"), ".cstrip"), ("One line, up front. Nothing merges without it.", "One word, up front: go. Nothing merges without it."))
        t = resub(r'<a href="playbooks\.html">.*?</a>', "", t)
        return self.of("front", f'<div class="seats">{t}</div>', extra="\n.seats{border:3px solid var(--ink);background:var(--panel)}")

    # --- proof, rehearsal, the commission, memory ---

    def part_certificate(self) -> Part:
        return self.of("front", f'<div class="seats">{b.receipt_html()}</div>', extra="\n.seats{border:3px solid var(--ink);background:var(--panel)}")

    def part_levels(self) -> Part:
        return self.of("rehearsal", cut(self.page("rehearsal"), ".rq"))

    def part_built_twice(self) -> Part:
        return self.of("rehearsal", cut(self.page("rehearsal"), ".rstory"))

    def part_go_covers(self) -> Part:
        t = cut(self.page("superintendent"), "#acts")
        t = swap(cut(t, ".bup") + cut(t, ".cwarn"), ("Any change to the charter: that is a new commit and a new grant line, yours.", "Any change to the plan: that takes a new go from you."),
                 ("The charter repeats the full table, and can only narrow it.", "Your charter repeats the full table. It can take acts away, never add one."),
                 ("The grant names the charter&rsquo;s commit. Before using it, and after every compaction, the Superintendent checks the file against that commit: a difference is a stop.",
                  "Your go is for the charter as you saw it, down to the commit. The Superintendent compares the two before it uses your go, and again whenever its chat has been squeezed. A difference is a stop."))
        # the rules' table has four more acts than today's card
        t = swap(t, ("real customer data.</li></ul>", "real customer data.</li><li>A change in your ticket tracker, or a message to a customer or a colleague.</li>"
                     "<li>A file outside the job, or a new database migration, unless your project holds a standing yes that names commissions.</li><li>Running a migration on a database you would miss.</li><li>A payment method, a plan, a sign-up or a password.</li>"
                     "<li>Giving a job to a master builder, or building it itself, without your word for that job.</li></ul>"))
        return self.of("superintendent", t)

    def part_memory(self) -> Part:
        t = b.memmap_html()
        js = re.search(r'<script>\(function\(\)\{var m=document\.getElementById\("memmap"\);if\(!m\)return;m\.classList\.add\("js"\);.*?</script>', self.page("logbook"), re.S).group(0)
        # its two windows open inside the part: outside it they would lose their colours
        js = swap(js, ("document.body.appendChild(d)", '(m.closest(".piece")||document.body).appendChild(d)'))
        p = self.of("logbook", t, js + b.CALLOUT_JS)
        return Part(p.html, p.css, script(js) + ";\n" + script(b.CALLOUT_JS))

    # --- the guides, and the rest ---

    def part_night(self) -> Part:
        t = cut(self.page("front"), "#shift")
        js = re.search(r'<script>\(function\(\)\{var r=document\.getElementById\("nx-rep"\).*?</script>', t, re.S).group(0)
        return self.of("front", cut(t, ".nx") + cut(t, ".nx-rules"), js)

    def part_race(self) -> Part:
        js = re.search(r'<script>\(function\(\)\{var f=document\.getElementById\("race"\).*?</script>', self.page("burst"), re.S).group(0)
        return self.of("burst", cut(self.page("burst"), "#race"), js)

    def part_folders(self) -> Part:
        t = cut(self.page("repo"), "#folders-map")

        def step(m):
            n = int(m.group(1))
            page = "goal-to-board" if n < 5 else "one-job"
            return f'<a class="{m.group(2)}" href="../learn/{page}.html#{self.STEPS[n][1]}" title="{m.group(3)}">{m.group(4)}</a>'

        t = re.sub(r'<button type="button" data-step="(\d+)" class="([^"]*)" title="([^"]*)">(.*?)</button>', step, t)
        t = re.sub(r'<button type="button" class="([^"]*)" data-step="(\d+)" title="([^"]*)">(.*?)</button>', lambda m: step(re.match(r"(\d+)\|(.*?)\|(.*?)\|(.*)", f"{m.group(2)}|{m.group(1)}|{m.group(3)}|{m.group(4)}", re.S)), t)
        if "data-step" in t:
            raise SystemExit("docs_parts: a step button of the folder map is still a button: " + t[t.index("data-step") - 80:][:200])
        t = swap(t, ("the Order of works step that writes it: press for the step", "the step that writes it: press to read it"), ("Once per head", "Once per board"), ("while a head is planned", "while a board is planned"))
        p = self.of("repo", f'<div id="roles" class="js rp" data-desk data-crew="fb" data-yes="up" data-show="all">{t}</div>', b.CREWS_JS)
        return p

    def part_floors(self) -> Part:
        return self.of("about", f'<div class="ab">{cut(self.page("about"), ".tower")}</div>')

    def part_kai(self) -> Part:
        t = resub(r'<p class="lede">.*?</p>|<a class="abjump".*?</a>', "", cut(self.page("about"), ".abhero"), 2)
        return self.of("about", f'<div class="ab">{t}</div>')

    def part_enforced(self) -> Part:
        t = b.enforced_html()
        js = re.search(r"<script>.*</script>", t, re.S).group(0)
        return self.of("front", t.replace(js, ""), js)

    # --- the site office door: the questions come from the page ---

    def office(self, asked: list) -> Part:
        """The door and its stickers as on today's front page, with one notice for each question beside it. On a narrow
        screen, and without JavaScript, the same questions are a list to open."""
        page, n = self.page("front"), len(asked)
        if n > len(b.STICKERS):
            raise SystemExit(f"docs_parts: the door has room for {len(b.STICKERS)} questions, not {n}")
        kinds = [(style, bg.replace("#E0442F", "#CE3A26"), fg) for _short, style, bg, fg in b.STICKERS]  # white on the lighter red is too faint
        stickers = "".join(f'<button type="button" class="stk {style}" data-q="{i}" aria-pressed="{"true" if i == 1 else "false"}" aria-controls="{q["id"]}"><b>{i:02d}</b>{esc(q["short"])}</button>'
                           for i, (q, (style, _bg, _fg)) in enumerate(zip(asked, kinds), 1))
        answers = "".join(f'<article class="ans" id="{q["id"]}" data-a="{i}"><div class="ah"><span>Site office</span><span>Query {i:02d} of {n:02d}</span></div><h3>{esc(q["full"])}</h3>'
                          f'<p class="lead">{q["lead"]}</p><p class="pr"><span>Proof</span><b>{q["proof"]}</b></p></article>' for i, q in enumerate(asked, 1))
        log = "".join(f'<details class="query" data-q="{i}"><summary><b style="--c:{bg};--k:{fg}">{i:02d}</b><span class="qq">{esc(q["full"])}</span><span class="qa">{q["lead"]}</span><i aria-hidden="true"></i></summary>'
                      f'<div class="resp"><p class="pr"><span>Proof</span><b>{q["proof"]}</b></p></div></details>' for i, (q, (_style, bg, fg)) in enumerate(zip(asked, kinds), 1))
        office, qlog = cut(page, "#office"), cut(page, "#qlog")
        office = office.replace(cut(office, ".stks"), f'<div class="stks" role="group" aria-label="Questions stuck on the door">{stickers}</div>')
        office = resub(r'<article class="ans".*</article>', lambda _m: answers, office)
        qlog = resub(r"<details.*</details>", lambda _m: log, qlog)
        qlog = resub(r'(<span class="qn">).*?(</span>)', rf"\g<1>{n} questions. Open a line for its proof.\2", qlog)
        js = re.search(r'<script>\(function\(\)\{var o=document\.getElementById\("office"\).*?</script>', page, re.S).group(0)
        # a question has an address of its own: the desk, or on a narrow screen the list, opens at it
        js = js.replace("</script>", ';(function(){function at(){var h=decodeURIComponent(location.hash.slice(1)),o=document.getElementById("office");if(!h||!o)return;'
                        '[].forEach.call(o.querySelectorAll(".stk"),function(s){if(s.getAttribute("aria-controls")!==h)return;s.click();'
                        'var d=document.querySelector(\'#qlog details[data-q="\'+s.dataset.q+\'"]\');if(d&&d.getClientRects().length){d.open=true;d.scrollIntoView({block:"center"})}else o.scrollIntoView({block:"center"})})}'
                        'addEventListener("hashchange",at);at()})()</script>')
        return self.of("front", office + qlog, js)

    # --- the kit check ---

    KIT = [("need", "To start", "the bot and its first board", [("orca", "Orca 1.4.326+"), ("claude", "Claude Code"), ("codex", "Codex"), ("gh", "GitHub, and gh"), ("git", "Git"), ("node", "Node 18+"), ("python", "Python 3.9+"), ("bash", "Bash")]),
           ("later", "For every check", "the full method", [("greptile", "Greptile"), ("pi", "Pi"), ("openrouter", "OpenRouter key")]),
           ("night", "When you want it", "optional", [("agy", "Gemini, by agy"), ("server", "A Linux server"), ("daytona", "Daytona, for Burst")])]
    MARKS = {"orca": ("img:orca", ""), "claude": ("claude", "#D97757"), "codex": ("openai", ""), "gh": ("github", ""), "git": ("git", "#F03C2E"), "node": ("nodedotjs", "#5FA04E"), "python": ("python", "#3776AB"),
             "bash": ("gnubash", "#4EAA25"), "greptile": ("img:greptile", ""), "openrouter": ("img:openrouter", "")}

    def part_kit(self) -> Part:
        """The kit check of today's requirements page, with the bot's kit: tick what you have, and the pass says what is missing."""
        by = {r[2]: r for r in b.FRONT["req_core"] + b.FRONT["req_opt"]}
        marks = self.MARKS | {k: by[n][:2] for k, n in (("pi", "Pi"), ("agy", "Antigravity"), ("server", "Linux server"), ("daytona", "Burst"))}
        tick = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8.5l3.6 3.6 7.4-8"/></svg>'
        bays = "".join(f'<fieldset class="kc-bay {k}"><legend><b>{t}</b><small>{sub}</small></legend><ul>' + "".join(
            f'<li><label class="kc-i"><input type="checkbox" value="{key}" data-bay="{k}" data-name="{esc(n)}" aria-label="{esc(n)}"><span class="bx" aria-hidden="true">{tick}</span>{b.brand_mark(*marks[key])}<span>{esc(n)}</span><i class="ring" aria-hidden="true"></i></label></li>'
            for key, n in items) + "</ul></fieldset>" for k, t, sub, items in self.KIT)
        n = len(self.KIT[0][3])
        meters = "".join(f'<li class="kc-m" data-bay="{k}">{t}<b>0 / {len(items)}</b></li>' for k, t, _s, items in self.KIT[1:])
        t = ('<div class="rq js" id="req"><section class="kc" id="check" aria-labelledby="kc-t"><div class="kc-h"><span class="al">Site induction</span><h2 id="kc-t">Kit check</h2><p>Tick what you already have.</p></div>'
             f'<div class="kc-b"><div class="kc-bays">{bays}</div><div class="kc-res"><div class="kc-ph"><span>Your pass</span></div><div class="kc-pb"><div class="kc-dyn"><div class="kc-k">To start</div><div class="kc-count"><b class="kc-n">0</b><i> / {n}</i></div>'
             '<div class="kc-bar" aria-hidden="true"><i></i></div></div><div class="kc-dyn" role="status"><p class="kc-msg"></p><ul class="kc-miss" hidden></ul></div>'
             f'<ul class="kc-ms kc-dyn" aria-label="The other two">{meters}</ul><div class="kc-pf"><span>Kept in this browser</span><button type="button" class="kc-reset kc-dyn">Start again</button></div>'
             '<div class="kc-stamp" aria-hidden="true">Cleared<br>to start</div></div></div></div></section></div>')
        return self.of("requirements", t, KIT_JS)


KIT_JS = r"""<script>(function(){var kc=document.getElementById("check");if(!kc)return;
var K="to-kit-3",have={},boxes=[].slice.call(kc.querySelectorAll("input[type=checkbox]")),q=function(s){return kc.querySelector(s)},msg=q(".kc-msg"),miss=q(".kc-miss"),was=-1;
try{have=JSON.parse(localStorage.getItem(K)||"{}")||{}}catch(e){have={}}
function save(){try{localStorage.setItem(K,JSON.stringify(have))}catch(e){}}
function bay(b){return boxes.filter(function(x){return x.dataset.bay===b})}
function left(b){return bay(b).filter(function(x){return !x.checked})}
function names(a){return a.map(function(x){return x.dataset.name}).join(", ")}
function paint(){boxes.forEach(function(x){x.checked=!!have[x.value]});
 var need=bay("need"),nl=left("need"),got=need.length-nl.length,all=!nl.length,any=boxes.some(function(x){return x.checked}),l=left("later");
 q(".kc-n").textContent=got;q(".kc-bar i").style.width=(100*got/need.length)+"%";
 ["later","night"].forEach(function(b){var t=bay(b),o=left(b),m=q('.kc-m[data-bay="'+b+'"]');m.querySelector("b").textContent=(t.length-o.length)+" / "+t.length;m.classList.toggle("full",!o.length)});
 miss.innerHTML="";nl.forEach(function(x){var li=document.createElement("li"),a=document.createElement("a");a.href="#the-kit-to-start";a.textContent=x.dataset.name;li.appendChild(a);miss.appendChild(li)});miss.hidden=all||!any;
 msg.textContent=all?"You have what your first board needs."+(l.length?" For every check, still to add: "+names(l)+".":" And every check is covered."):any?"Still to get, "+nl.length+" of "+need.length+":":"Tick what you already have, and this pass says what is missing.";
 kc.classList.toggle("done",all);if(all&&was>=0&&was<need.length)kc.classList.add("fresh");if(!all)kc.classList.remove("fresh");was=got}
boxes.forEach(function(x){x.addEventListener("change",function(){have[x.value]=x.checked;save();paint()})});
q(".kc-reset").addEventListener("click",function(){have={};save();paint();boxes[0].focus()});paint()})()</script>"""
