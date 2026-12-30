"""The 3D scenes on the front page, built by `python scripts/build_docs.py` into look/scenes.js.

The film: the Superintendent runs a board. The chat in Orca, a line in 3D beside it, the goals below. Its words, times and
camera are here, the drawing is in scripts/scenes/film.js. The jobs, the goals and their numbers are those of
examples/example-commission; what the example hasn't reached yet (jobs 06, 07 and 11) is one possible end of it, and the page
says so.

The windows: "Why Topping Out" is a site fence with four windows in it, each with a small scene behind it. Their words are
here, the scenes are in scripts/scenes/windows.js. Both are made of the parts in scripts/scenes/kit.js.

The still pictures, for a browser that doesn't play them: `node scripts/previews.mjs still`.
"""
import json
import re
from html import escape
from pathlib import Path

SCENES = Path(__file__).parent / "scenes"

GO, ADDED, END = 1.8, 15.95, 21.6  # seconds: you type go, the bot adds a job, the film starts again
GATES = [("Plan", "A rival model reads it first", 0x58B9FF), ("Build", "The test first, then the code", 0xFFB347),
         ("Inspect", "Fresh eyes, then a rival", 0x7DFFA0), ("Merge", "Only when every check is green", 0x9BE38A)]
# When a job comes in, leaves the line (e) and stands in the building (l). k: from when to when each gate works on job 01.
JOBS = [{"s": 1.9, "k": [2.7, 3.55, 3.95, 5.0, 5.4, 6.4, 6.8, 7.3], "e": 7.65, "l": 8.4}, {"s": 7.95, "e": 8.85, "l": 9.25}, {"s": 8.85, "e": 9.6, "l": 9.95},
        {"s": 9.55, "e": 10.25, "l": 10.6}, {"s": 10.2, "e": 10.85, "l": 11.2}, {"s": 10.8, "e": 11.45, "l": 11.8}, {"s": 11.3, "ask": 12.0, "ans": 13.7, "e": 14.45, "l": 14.95},
        {"s": 12.2, "e": 13.1, "l": 13.5}, {"s": 14.45, "e": 15.1, "l": 15.45}, {"s": 15.05, "e": 15.65, "l": 16.0}, {"s": 16.3, "e": 17.1, "l": 17.5}]
CALL, BEAM = 6, (18.2, 19.0)
CHAT = [(0.15, "me", "Take the bookshop to launch."), (0.95, "bot", "10 jobs, 4 goals. Say go."), (GO, "me go", "go"), (8.4, "bot", "Job 01 is merged. On to 02."),
        (12.0, "bot ask", "Refunds: card only, or store credit too?"), (13.6, "me", "Both."), (ADDED, "bot", "Packing still takes {slow} s. I&rsquo;ve added job 11."),
        (17.6, "bot", "All four goals met. Try the shop yourself."), (18.15, "me", "top it out")]
CAPTIONS = [(0, "You say what you want", "It cuts that into jobs"), (GO, "You type go", "One word for the whole board")] + [
    (at, name, line) for at, (name, line, _c) in zip((2.55, 3.8, 5.25, 6.65), GATES)] + [
    (8.3, "Then the next", "Day and night, one job at a time"), (11.95, "It asks you", "And carries on with job 08"), (13.7, "You answer", "And that one goes in too"),
    (15.9, "One goal is short", "So it adds a job"), (17.55, "All goals met", "You try it, and top it out")]
CLOCK = [(0, 17.5), (GO, 18.2), (7.65, 26.2), (11.9, 81.6), (13.75, 82.3), (15.95, 105.5), (17.5, 111.5), (19.0, 138.9), (END, 139.4)]  # hours since day 1, midnight
WIDE = [(0, 1.3, 1.5, 0.5, 18.4, 0.56), (GO, 1.1, 1.5, 0.5, 17.4, 0.55), (2.75, "job", 1.5, 0.35, 7.9, 0.62), (7.3, "job", 1.5, 0.35, 7.9, 0.52), (8.4, 6.2, 2.4, 0, 11.4, 0.5),
        (9.3, 2.3, 1.6, 0.4, 17.0, 0.53), (11.7, 2.0, 1.6, 0.4, 16.6, 0.5), (12.5, -1.6, 1.3, 1.3, 11.6, 0.5), (13.8, -1.3, 1.3, 1.3, 11.2, 0.48), (14.7, 3.4, 1.8, 0.4, 14.8, 0.5),
        (15.9, 4.6, 2.0, 0.3, 13.2, 0.5), (17.4, 6.2, 2.5, 0.2, 12.0, 0.48), (19.0, 7.2, 2.95, 0, 10.8, 0.42), (END, 7.2, 3.0, 0, 10.0, 0.33)]
PHONE = [(0, 3.2, 1.7, 0.4, 14.5, 0.56), (GO, 3.0, 1.7, 0.4, 13.8, 0.55), (2.75, "job", 1.35, 0.35, 5.9, 0.62), (7.3, "job", 1.35, 0.35, 5.9, 0.52), (8.4, 6.6, 2.3, 0, 8.8, 0.5),
         (9.3, 4.4, 1.7, 0.3, 12.6, 0.53), (11.7, 4.3, 1.7, 0.3, 12.4, 0.5), (12.5, -2.0, 1.2, 1.6, 7.9, 0.5), (13.8, -1.8, 1.2, 1.6, 7.7, 0.48), (14.7, 5.0, 1.9, 0.3, 11.4, 0.5),
         (15.9, 5.8, 2.1, 0.2, 10.4, 0.5), (17.4, 6.9, 2.6, 0.1, 9.4, 0.48), (19.0, 8.1, 3.5, 0, 8.7, 0.42), (END, 8.2, 3.6, 0, 8.3, 0.33)]


# The four windows: colour, the band, the headline, the line, the tags with the colour each has in the scene, what is told to
# somebody who can't see it, and the words on the glass (the first one shown where nothing plays is LABEL).
WINDOWS = [
    ("night", "Works continue overnight", "One goal, every job", "Say go, then sleep. The bot runs and merges job after job, and asks you only what's yours to decide.",
     [("lab", "You type"), ("cmd", "go")], "At bedtime you hit a button that says go and get into bed. Through the night a crane adds one room for every job. In the morning the building stands, with its flag up.",
     ["merged"], "03:10 \u00b7 3 merged"),
    ("yellow", "Inspection zone", "Checked by a rival", "Fresh agents inspect the work, then another company's model does. What they find gets fixed before it merges.",
     [("#10A457", "Fresh agents"), ("#1C66E6", "Rival model"), ("#7A3FE0", "Greptile, optional")],
     "Two inspectors scan a block. The first finds nothing. The second, from another company, finds one bad piece. A builder replaces it, a last scan passes, and the block is stamped and lifted away.",
     ["Fresh agents look first", "Then a rival model", "It finds one", "Fixed", "Greptile and the tests", "Pass. Merged"], "Pass. Merged"),
    ("blue", "Bring your own model", "Any model builds", "Swap the model, keep the drawing. A master builder plans and builds, or a foreman plans and a builder codes.",
     [("#F4702A", "Frontier"), ("#FBB401", "Fast"), ("#F4F6F4", "Cheap")],
     "A robot builds a brick wall from a drawing. Its model is a cartridge: frontier, then fast, then cheap. Whichever is in, the bricks land where the drawing has them.",
     ["Frontier", "Fast", "Cheap", "Same wall, as drawn", "Model: "], "Same wall, as drawn"),
    ("green", "Site diary kept at all times", "All on record", "What a job decides, learns and proves is filed in your project. The next one reads that first.",
     [("#FBB401", "Decisions"), ("#8CC6FF", "Lessons"), ("#86DCA6", "Proof")],
     "A worker files three cards in a giant book, a decision, a lesson and a proof, and goes. The next worker comes, reads all three, and then writes the first lines of their own page.",
     ["Job # files what it learned", "Job # reads that first", "Then it starts", "JOB", "Decision", "Lesson", "Proof"], "Job 08 reads that first"),
]


def facts(b):
    """The example board's jobs and goals, and which merge moves which goal."""
    record, shop, tickets = b.commission_example()
    ids, goals = sorted(tickets), record["goals"]
    if ids != [f"{i:02d}" for i in range(1, 12)] or tickets["07"] != "Refund policy" or not any(j["id"] == "11" and j["event"] == "added" for j in record["jobs"]):
        raise SystemExit("docs_scenes: the bookshop's jobs changed: check the film on the front page")
    marks = [[(m["job"], m["value"]) for m in g["history"]] for g in goals]
    marks[1].append(("07", goals[1]["target"]))
    marks[2].append(("06", goals[2]["target"]))
    marks[3] = [marks[3][0], ("11", goals[3]["target"])]
    return record, shop, tickets, goals, marks


def film(b) -> str:
    """The film's script, with what it needs to know put in its place."""
    _record, _shop, tickets, goals, marks = facts(b)
    merged = lambda job: round(JOBS[int(job) - 1]["e"] - 0.12, 2)  # noqa: E731
    data = {"go": GO, "added": ADDED, "end": END, "beam": BEAM, "call": CALL, "chat": [t for t, *_ in CHAT], "caps": CAPTIONS, "clock": CLOCK, "cam": {"wide": WIDE, "phone": PHONE},
            "jobs": [{"n": f"{i:02d}", **j} for i, j in enumerate(JOBS, 1)], "gates": [{"name": n, "light": c} for n, _l, c in GATES],
            "goals": [{"start": g["start"], "start0": g["start"] if g["better"] == "lower" else 0, "target": g["target"], "unit": g["unit"], "marks": [(merged(j), v) for j, v in m]} for g, m in zip(goals, marks)],
            "first": f"Job 01 &middot; {escape(tickets['01'])}", "merged": "Job 01 &middot; merged", "callLabel": "Job 07 &middot; your call", "addedLabel": "+ Job 11", "stamp": "Topped out"}
    source = (SCENES / "film.js").read_text(encoding="utf-8")
    if source.count("__FILM__") != 1:
        raise SystemExit("docs_scenes: film.js has no place for its data")
    return source.replace("__FILM__", json.dumps(data, separators=(",", ":")))


def script(b) -> str:
    """look/scenes.js: the kit, then every scene built from it."""
    read = lambda name: (SCENES / name).read_text(encoding="utf-8")  # noqa: E731
    windows = read("windows.js")
    if windows.count("__WINDOWS__") != 1:
        raise SystemExit("docs_scenes: windows.js has no place for its words")
    return "(function(){\n" + read("kit.js") + film(b) + windows.replace("__WINDOWS__", json.dumps([w[6] for w in WINDOWS], separators=(",", ":"))) + "})();\n"


def html(b) -> str:
    """The section, as it stands when the film has ended: that is also what a reader without scripts gets."""
    _record, shop, _tickets, goals, _marks = facts(b)
    slow = goals[3]["history"][0]["value"]
    said = "".join(f'<li class="{who} on"><div><p>{text.format(slow=slow)}</p></div></li>' for _t, who, text in CHAT)
    cells = "".join(f'<i class="ok">{i:02d}</i>' for i in range(1, 12))
    meters = "".join(f'<div class="ln-goal met"><span>{escape(g["name"])}</span><b>{g["target"]} s</b><div><i></i></div></div>' if g["unit"] == "s" else
                     f'<div class="ln-goal met"><span>{escape(g["name"])}</span><b>{g["target"]}/{g["target"]}</b><div><i></i></div></div>' for g in goals)
    _t, title, line = CAPTIONS[-1]
    return ('<section id="oj" class="ln-all" aria-labelledby="ln-title"><div class="ln-head"><h2 id="ln-title">Watch the Superintendent run a board</h2>'
            '<span>One Orca bot runs every job, in one chat.</span><button type="button" class="ln-play" hidden>Play</button></div>'
            '<div class="ln-show" aria-hidden="true"><div class="ln-chat" data-state="out"><div class="ln-who"><img src="assets/brand/kai-badge-320.png" alt="" width="46" height="46" decoding="async">'
            '<b>Superintendent</b><small><img src="assets/brands/orca.png" alt="" width="15" height="15">Orca bot</small><em class="ln-count">11 of 11 done</em></div>'
            f'<div class="ln-cells">{cells}</div><ol class="ln-msgs">{said}</ol></div>'
            f'<div class="ln-box" id="ln-box"><div class="ln-cap"><div class="ln-time"><small class="ln-day">Day 6</small><strong class="ln-clk">18:50</strong></div><b>{title}</b><span>{line}</span></div></div>'
            f'<div class="ln-goals">{meters}</div><div class="ln-bar"><i></i></div></div>'
            '<p class="ln-sum">You say what you want done, in one chat. The Superintendent, a bot in Orca, answers with a plan of ten jobs toward four goals, and you type go. Every job passes four gates: '
            'a rival model reads its plan, it is built with the test first, fresh inspectors and a rival model check it, and it is merged only when every check is green. Then comes the next, day and night. '
            f'Job 07 is a question for you, and job 08 goes on while it waits. At {escape(shop)} one goal is still short after ten jobs, so the bot adds an eleventh. When all four goals are met, you try the shop yourself and top it out.</p>'
            '<div class="ln-foot"><span><b>Example</b> One possible run of the <a href="raw/commission-board.html">example board</a>, much faster than real life.</span>'
            '<a href="superintendent/while-it-runs.html">What it does while it runs &rarr;</a></div></section>')


def windows(b) -> str:
    """The fence and its four windows. A still picture stands in each until its scene plays."""
    def tag(kind, text):
        return f'<li class="{kind}">{escape(text)}</li>' if kind in ("lab", "cmd") else f'<li><i style="background:{kind}"></i>{escape(text)}</li>'
    return ('<div class="hoard" id="hoard"><div class="haz" role="presentation"></div><div class="pillars">' + "".join(
        f'<article class="wn wn-{color}"><p class="wn-band">{escape(band)}</p><div class="wn-glass" role="img" aria-label="{escape(told)}">'
        f'<img src="img/window-{color}.webp" alt="" width="920" height="497" loading="lazy" decoding="async"><canvas></canvas><span class="wn-say">{escape(label)}</span></div>'
        f'<div class="wn-text"><h3>{escape(title)}</h3><p>{b.inline(line)}</p><ul class="wn-tags">{"".join(tag(k, x) for k, x in tags)}</ul></div></article>'
        for color, band, title, line, tags, told, _words, label in WINDOWS) + '</div><button type="button" class="wn-play" hidden></button></div>')


def own_names(rest):
    """These styles may only start at names that nothing else on the site has: a shared one reshapes that other part too."""
    heads = lambda css: [s for h in re.findall(r"([^{}]+)\{", re.sub(r"/\*.*?\*/", "", css, flags=re.S)) for s in h.split(",")]
    first = {m.group(1) for m in (re.search(r"\.([A-Za-z][\w-]*)", s) for s in heads(CSS)) if m}
    shared = sorted(first & {n for s in heads(rest) for n in re.findall(r"\.([A-Za-z][\w-]*)", s)})
    if shared:
        raise SystemExit(f"docs_scenes: another part of the site has these class names too, so rename them here: {', '.join(shared)}")


CSS = r"""
/* Why Topping Out: the site fence, with four windows in it (scripts/scenes/windows.js) */
.hoard{position:relative;overflow:hidden;border:3px solid var(--ink);background:var(--panel-2) repeating-linear-gradient(90deg,transparent 0 118px,var(--line) 118px 120px);
 --mono:"Martian Mono",ui-monospace,monospace;--display:"Big Shoulders Display","Arial Narrow",Impact,sans-serif}
.hoard>.haz{height:12px}
.pillars{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:32px 26px;padding:30px 26px 50px}
.wn{position:relative;display:flex;flex-direction:column;min-width:0;background:var(--panel);border:3px solid var(--ink);box-shadow:6px 7px 0 rgba(0,0,0,.22)}
.wn:nth-child(1){transform:rotate(-.7deg)}.wn:nth-child(2){transform:rotate(.5deg) translateY(5px)}.wn:nth-child(3){transform:rotate(.45deg)}.wn:nth-child(4){transform:rotate(-.6deg) translateY(3px)}
.wn-band{position:relative;margin:0;padding:9px 30px 8px;background:#101316;color:#FBB401;font:700 10.5px/1.25 var(--mono);letter-spacing:.14em;text-transform:uppercase}
.wn-band::before,.wn-band::after{content:"";position:absolute;top:50%;width:8px;height:8px;margin-top:-6px;border-radius:50%;background:#8C949A;border:2px solid #101316;box-shadow:0 0 0 1px #4A5258}
.wn-band::before{left:9px}.wn-band::after{right:9px}
.wn-glass{position:relative;aspect-ratio:1.85;max-height:340px;overflow:hidden;border-bottom:3px solid var(--ink);background:#14233B}
.wn-yellow .wn-glass{--a:#FFD24F;--b:#F7AC00;--l:rgba(16,19,22,.09)}.wn-blue .wn-glass{--a:#3F8BDC;--b:#1B5596;--l:rgba(222,240,255,.16)}.wn-green .wn-glass{--a:#2FA368;--b:#155F38;--l:rgba(225,255,236,.13)}
.wn-yellow .wn-glass,.wn-blue .wn-glass,.wn-green .wn-glass{background:linear-gradient(90deg,var(--l) 1px,transparent 1px) 50% 50%/11.1% 100%,linear-gradient(var(--l) 1px,transparent 1px) 50% 50%/100% 20.5%,linear-gradient(var(--a),var(--b))}   /* the drawing table behind the scene */
.wn-glass img,.wn-glass canvas{position:absolute;inset:0;width:100%;height:100%;display:block;object-fit:cover}
.wn-glass canvas{display:none}.wn-glass.on canvas{display:block}.wn-glass.on img{display:none}
.wn-glass::after{content:"";position:absolute;inset:0;pointer-events:none;box-shadow:inset 6px 7px 0 rgba(8,12,16,.34),inset 0 0 0 1px rgba(8,12,16,.5);background:linear-gradient(118deg,transparent 72%,rgba(255,255,255,.1) 72.2% 80%,transparent 80.2% 82.5%,rgba(255,255,255,.07) 82.7% 85%,transparent 85.2%)}
.wn-say{position:absolute;z-index:1;left:14px;bottom:11px;padding:8px 10px 7px;background:#101316;color:#F4F4EF;font:700 11px/1 var(--mono);letter-spacing:.02em;white-space:nowrap;box-shadow:3px 3px 0 rgba(8,12,16,.32)}
.wn-text{flex:1;display:flex;flex-direction:column;padding:15px 18px 16px}
.wn h3{margin:0 0 7px;font:800 30px/1 var(--display);text-transform:uppercase;letter-spacing:.005em;text-wrap:balance}
.wn-text p{margin:0 0 14px;font-size:15.5px;line-height:1.48;color:var(--ink);text-wrap:pretty}
.wn-tags{list-style:none;margin:auto 0 0;padding:0;display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.wn-tags li{display:flex;align-items:center;gap:6px;padding:5px 7px 4px;border:1.5px solid var(--line);background:var(--panel-2);font:600 9.5px/1.3 var(--mono);letter-spacing:.05em;text-transform:uppercase;color:var(--ink)}
.wn-tags i{width:9px;height:9px;flex:none;box-shadow:0 0 0 1px rgba(16,19,22,.55)}
.wn-tags .lab{padding-left:0;padding-right:2px;border-color:transparent;background:none;color:var(--ink-2)}
.wn-tags .cmd{border-color:#101316;background:#FBB401;color:#101316;text-transform:none;letter-spacing:0;font-size:11.5px;padding-inline:10px;box-shadow:2px 2px 0 var(--ink)}
.wn-play{position:absolute;right:20px;bottom:9px;width:36px;height:28px;display:grid;place-items:center;padding:0;color:var(--ink);background:var(--panel);border:2px solid currentColor;cursor:pointer}
.wn-play[hidden]{display:none}.wn-play:hover{background:#FBB401;color:#101316}.wn-play:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
.wn-play::before{content:"";border:6px solid transparent;border-left:10px solid currentColor;border-right:0}
.wn-play[data-state="on"]::before{width:3px;height:11px;border:solid currentColor;border-width:0 4px}
@media (max-width:560px){.pillars{padding:22px 14px 48px;gap:26px}.wn-text{padding:13px 14px 14px}.wn h3{font-size:27px}.wn-say{font-size:10px;left:12px;bottom:9px}.wn-band{letter-spacing:.09em;font-size:10px}}
/* The film on the front page: the bot's chat in Orca, the line beside it, the goals below (scripts/docs_scenes.py) */
.ln-all{padding:24px 28px 20px;border-bottom:3px solid var(--ink);container-type:inline-size;
 --mono:"Martian Mono",ui-monospace,monospace;--display:"Big Shoulders Display","Arial Narrow",Impact,sans-serif;--gold:#FBB401;--meter:#3472BE;--done:#248452}
:root[data-theme="dark"] .ln-all{--meter:#80AFE9;--done:#7CD49C}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .ln-all{--meter:#80AFE9;--done:#7CD49C}}
.ln-head{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:8px 18px;margin:0 0 16px}
.ln-head h2{margin:0;font:800 clamp(26px,3.55cqw,35px)/1.04 var(--display);text-transform:uppercase;text-wrap:balance}
.ln-head h2::before{content:"";display:inline-block;width:.78em;height:.77em;margin-right:.32em;transform:skewX(-19deg);background:repeating-linear-gradient(90deg,var(--gold) 0 .19em,transparent .19em .295em)}
.ln-head span{color:var(--ink-2);font-size:clamp(14px,1.56cqw,15px);line-height:1.35;text-wrap:balance}
.ln-play{display:flex;align-items:center;justify-content:center;gap:9px;width:99px;height:40px;padding:0;font:700 11px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink);background:var(--panel);border:2px solid currentColor;box-shadow:3px 3px 0 var(--ink);cursor:pointer}
.ln-play[hidden]{display:none}
.ln-play::before{content:"";height:0;width:0;border:6px solid transparent;border-left:10px solid currentColor;border-right:none}
.ln-play[aria-label^="Pause"]::before{height:12px;width:3px;border:solid currentColor;border-width:0 4px}
.ln-play:hover{background:var(--gold);color:#101316}.ln-play:focus-visible{outline:3px solid var(--focus);outline-offset:4px}
.ln-sum,.ln-foot{margin:16px 0 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.ln-foot{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline}.ln-foot span{margin-right:auto}
.ln-foot b{font:700 10.5px/1.35 var(--mono);letter-spacing:.04em;text-transform:uppercase;margin-right:8px;color:var(--brand)}
.ln-foot a{color:var(--ink);text-decoration-color:var(--brand);text-underline-offset:3px}
.ln-show{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,7fr);border:3px solid var(--ink);box-shadow:4px 4px 0 var(--gold);background:var(--panel)}
.ln-chat{display:flex;flex-direction:column;min-width:0;height:clamp(372px,43cqw,424px);background:#15191C;color:#F1F2EA;border-right:3px solid #101316}
.ln-who{display:grid;grid-template-columns:46px minmax(0,1fr) auto;gap:3px 10px;align-items:center;padding:12px 14px 10px}
.ln-who>img{grid-row:1/3;width:46px;height:46px}
.ln-who b{grid-column:2/4;align-self:end;font:800 21px/1 var(--display);letter-spacing:.015em;text-transform:uppercase}
.ln-who small{display:flex;align-items:center;gap:5px;font:700 10.5px/1 var(--mono);color:#B4BBB6;white-space:nowrap}
.ln-who small img{width:15px;height:15px;background:#F4F4EF}
.ln-who em{font:700 10.5px/1 var(--mono);color:#FBB401;white-space:nowrap}
.ln-cells{display:flex;gap:3px;padding:0 14px 11px;border-bottom:2px solid #2C3337}
.ln-cells i{flex:1 1 0;min-width:0;height:21px;display:grid;place-items:center;font:700 9.5px/1 var(--mono);font-style:normal;color:#8A938D;background:#23292D;transition:background .15s,color .15s}
.ln-cells .now{color:#FBB401;box-shadow:inset 0 0 0 1.5px #FBB401}.ln-cells .ok{background:#7CD49C;color:#0F2418}.ln-cells .ask{background:#FBB401;color:#101316}.ln-cells .no{visibility:hidden}
.ln-msgs{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:flex-end;margin:0;padding:0 14px 14px;list-style:none;overflow:hidden}
.ln-msgs li{display:grid;grid-template-rows:0fr;margin:0;opacity:0;flex:none}
.ln-msgs li.on{grid-template-rows:1fr;opacity:1;transition:grid-template-rows .2s ease-out,opacity .14s}
.ln-msgs li>div{overflow:hidden;min-height:0;display:flex}
.ln-msgs p{margin:9px 0 0;max-width:88%;padding:8px 11px;background:#262D31;font-size:14.5px;line-height:1.36;font-weight:500;color:#F1F2EA}
.ln-msgs .me p{margin-left:auto;background:#FBB401;color:#101316;font-weight:650}
.ln-msgs .go p{padding:7px 18px 6px;font:800 27px/1 var(--display);letter-spacing:.02em}
.ln-msgs .ask p{box-shadow:inset 0 0 0 2px #FBB401}
.ln-box{position:relative;min-width:0;height:clamp(372px,43cqw,424px);overflow:hidden;background:#1C3A6E url(../img/run-still.webp) 58% 50%/cover}
.ln-box canvas{position:absolute;inset:0;width:100%!important;height:100%!important;display:block}
.ln-box::after{content:"";position:absolute;inset:0;background:#101316;opacity:var(--fade,0);pointer-events:none}
.ln-l{position:absolute;left:0;top:0;z-index:1;opacity:0;white-space:nowrap;pointer-events:none;transform-origin:50% 100%}
.ln-g{display:flex;align-items:center;gap:7px;padding:5px 9px 4px;background:#101316;color:#F4F4EF;font:800 19px/1 var(--display);letter-spacing:.04em;text-transform:uppercase;transition:background .1s,color .1s}
.ln-g i{width:9px;height:9px;background:#566370}.ln-g.on{background:#FBB401;color:#101316}.ln-g.on i{background:#101316}
.ln-j{padding:6px 9px 5px;background:#FFFDF2;color:#101316;font:700 11.5px/1 var(--mono);letter-spacing:.02em;text-transform:uppercase;box-shadow:3px 3px 0 #101316}
.ln-j.ln-ok{background:#8FE0A6}.ln-j.ln-y{background:#FBB401}.ln-j.ln-b{background:#A9E6FF}
.ln-out{z-index:2;left:20px;top:102px;padding:9px 14px 6px;border:5px double #FBB401;color:#FBB401;background:#101316D9;font:800 clamp(27px,4.9cqw,47px)/1 var(--display);letter-spacing:.03em;text-transform:uppercase;transform-origin:50% 50%}
.ln-cap{position:absolute;z-index:2;inset:0 0 auto;display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;gap:2px 13px;padding:16px 16px 44px;color:#fff;background:linear-gradient(#0B1016C7,#0B101699 45%,#0B101600);text-shadow:0 1px 2px #0B1016B0}
.ln-time{grid-row:1/3;display:grid;gap:5px;text-shadow:none;padding:8px 9px 7px;background:#101316;border:1px solid #3A444B;text-align:center}
.ln-time small{font:700 10px/1 var(--mono);letter-spacing:.05em;text-transform:uppercase;color:#F1F2EA}.ln-time strong{font:700 17px/1 var(--mono);color:#FBB401}
.ln-cap>b{align-self:end;font:800 clamp(25px,3.4cqw,33px)/1 var(--display);letter-spacing:.01em;text-transform:uppercase}
.ln-cap>span{align-self:start;font-size:clamp(14px,1.7cqw,16px);line-height:1.3;font-weight:500;color:#E3E8E6}
.ln-goals{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:3px solid #101316}
.ln-goal{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:baseline;gap:7px 8px;padding:11px 16px 13px;border-left:1px solid var(--line)}.ln-goal:first-child{border-left:0}
.ln-goal span{font-size:14px;font-weight:600;line-height:1.25}.ln-goal b{font:700 12.5px/1 var(--mono);white-space:nowrap}
.ln-goal>div{grid-column:1/-1;height:8px;background:var(--panel-2)}.ln-goal>div i{display:block;height:100%;background:var(--meter);transform-origin:left;transition:transform .35s cubic-bezier(.2,.8,.3,1),background .2s}
.ln-goal.met>div i{background:var(--done)}.ln-goal.met b::before{content:"";display:inline-block;width:.68em;height:.38em;margin:0 .5em .22em 0;border:solid var(--done);border-width:0 0 2.5px 2.5px;transform:rotate(-45deg)}
.ln-bar{grid-column:1/-1;height:5px;background:var(--line)}.ln-bar i{display:block;height:100%;background:#FBB401;transform-origin:left}
.ln-live .ln-sum{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.ln-flat .ln-box{display:none}.ln-flat .ln-chat{grid-column:1/-1}
@media (prefers-reduced-motion:no-preference){.ln-live .ln-cap.in>b{animation:ln-in .22s ease-out}.ln-live .ln-cap.in>span{animation:ln-in .22s .05s ease-out both}}
@keyframes ln-in{from{opacity:0;transform:translateY(7px)}}
@media (max-width:640px){.ln-all{padding:18px 14px}}
@media (max-width:375px){.ln-all{padding-inline:9px}}
@container (max-width:849px){
 .ln-head{grid-template-columns:minmax(0,1fr) auto;gap:6px 12px}.ln-head h2{font-size:clamp(23px,5.6cqw,34px)}.ln-head span{grid-row:2;grid-column:1/-1}.ln-play{grid-column:2;grid-row:1}
}
@container (max-width:539px){.ln-head h2::before{display:none}.ln-head span{font-size:13px}.ln-play{width:78px;font-size:10px;gap:6px}.ln-sum,.ln-foot{font-size:13px}.ln-foot b{display:block;margin-bottom:4px}}
@container (max-width:719px){
 .ln-show{grid-template-columns:minmax(0,1fr)}
 .ln-box{order:-1;height:clamp(286px,80cqw,400px);border-bottom:3px solid #101316}
 .ln-chat{height:262px;border-right:0}
 .ln-goals{grid-template-columns:1fr 1fr}.ln-goal:nth-child(3){border-left:0}.ln-goal:nth-child(n+3){border-top:1px solid var(--line)}
 .ln-goal{padding:9px 12px 11px}.ln-goal span{font-size:13px}.ln-goal b{font-size:11.5px}
 .ln-g{font-size:16px;padding:4px 7px 3px}.ln-cap{padding:10px 10px 36px;gap:1px 10px}.ln-cap>b{font-size:clamp(21px,6.4cqw,30px)}.ln-out{left:10px;top:66px}
}
"""
