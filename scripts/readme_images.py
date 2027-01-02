#!/usr/bin/env python3
"""Draw the README's pictures (assets/readme/) in the site's look.

    python scripts/readme_images.py [name ...]      (no names: every picture)

Each picture is an HTML page rendered by headless Chrome, then trimmed and saved as WebP, three times: for the dark and
the light theme, and once for a phone, where the wide one would be too small to read. The phone's is dark on purpose, and
one for both themes: for a reader who has fixed GitHub's theme, GitHub rewrites every source that asks for a colour
scheme, and a source that asks for a width as well would then show the phone's picture on a computer.

What a picture says is checked first. The certificate's figures are read from README "What a finished job looks like" (the
rows the site's certificate reads too), the sentences on the other two must stand in the file named beside them, and the
board is the example's own page. The hats are the site's, as SVG. Needs Chrome (or Edge) and Pillow.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "readme"
sys.path.insert(0, str(ROOT / "scripts"))
from build_site import ROLE_ICONS  # noqa: E402  (the site's own role hats)

BROWSERS = [os.environ.get("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "google-chrome", "chromium", "chromium-browser"]

THEMES = {
    "dark": {"ground": "#101316", "panel": "#171B1E", "line": "#2C3337", "ink": "#E7EAE5", "ink2": "#B4BBB6", "ink3": "#808983",
             "ok": "#8FCB7C", "stamp": "#FF7A6E"},
    "light": {"ground": "#ECEEEA", "panel": "#F8F9F6", "line": "#C9CFC7", "ink": "#15181A", "ink2": "#454C50", "ink3": "#727A7E",
              "ok": "#2F6B3A", "stamp": "#C0392B"},
}

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800'
         '&family=Martian+Mono:wght@400;600;700&family=Public+Sans:wght@400;600;700&display=swap">')

BASE_CSS = """
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--ground);color:var(--ink);font:400 17px/1.45 "Public Sans",system-ui,sans-serif;padding:28px;width:1260px}
.mono{font-family:"Martian Mono",ui-monospace,monospace}
.disp{font-family:"Big Shoulders Display","Arial Narrow",sans-serif;font-weight:800;text-transform:uppercase}
.stripe{height:10px;background:repeating-linear-gradient(-45deg,#101316 0 10px,#FBB401 10px 20px)}
.lbl{font:600 12px/1.3 "Martian Mono",monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink3)}
.phone{width:420px;padding:14px}
"""


def css_vars(t):
    return ":root{" + "".join(f"--{k}:{v};" for k, v in THEMES[t].items()) + "}"


def says(name, sentences, *where):
    """Stop when a sentence the picture shows no longer stands in the file it comes from (the pictures' own alt texts prove nothing)."""
    text = " ".join(re.sub(r"<picture>.*?</picture>", "", ROOT.joinpath(*where).read_text(encoding="utf-8"), flags=re.S).split()).replace("**", "")
    for x in sentences:
        if x.lower() not in text.lower():
            raise SystemExit(f"readme_images: the {name} picture says {x!r}, {'/'.join(where)} doesn't")


def receipt_rows():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^## What a finished job looks like\n\n(.+?)\n\n```text\n(.+?)\n```", text, re.S | re.M)
    if not m:
        raise SystemExit("readme_images: README has no 'What a finished job looks like' text block")
    return dict(re.match(r"(.+?)\s{2,}(.+)", ln).groups() for ln in m.group(2).splitlines() if ln.strip())


def fig(rows, row, pat):
    hit = re.search(pat, rows.get(row, ""))
    if not hit:
        raise SystemExit(f"readme_images: no figure for {row!r} in the README receipt")
    return hit.groups()


# ---------------------------------------------------------------- 1 · the Superintendent: what you do, and what it does
ARROW = ('<div class="ar"><svg width="40" height="44" viewBox="0 0 40 44" aria-hidden="true"><path d="M2 22h28M18 8l16 14-16 14" fill="none" '
         'stroke="var(--ink)" stroke-width="6"/></svg></div>')


# a small tower with its last beam on and the flag up
TOWER = ('<svg width="66" height="71" viewBox="0 0 78 84" aria-hidden="true">'
         + "".join(f'<rect x="8" y="{24 + 11 * k}" width="50" height="9" fill="{"#FBB401" if k == 0 else "var(--ground)"}" stroke="var(--ink)" stroke-width="2.5"/>' for k in range(5))
         + '<path d="M52 23V3" stroke="var(--ink)" stroke-width="2.5"/><path d="M53 4h20v12H53Z" fill="#FBB401" stroke="#101316" stroke-width="2"/><path d="M0 81h78" stroke="var(--ink)" stroke-width="4"/></svg>')


def superintendent_page():
    """A whole board from the owner's side, in three steps."""
    wish, plan = "Take the bookshop to launch.", 'Say "go" to start.'
    job = "Each one is planned, built, checked by another company's model and merged with its proof."
    asks, end = "It asks you when something is yours to decide.", "At the end you go through the whole goal on the real product."
    says("Superintendent", (wish, plan, "Say what you want done", "It goes on by itself, job after job", job, asks, end, "A timer wakes it", "a guard refuses a merge"), "README.md")
    jobs = [("01", "merged", "ok"), ("02", "merged", "ok"), ("03", "merged", "ok"), ("04", "now", "run"), ("05", "asks you", "you"), ("06", "next", "next")]
    tiles = "".join(f'<div class="j {k}"><b class="disp">{n}</b><span>{"&#10003; " if k == "ok" else ""}{w}</span></div>' for n, w, k in jobs)
    q = lambda t: t.replace('"go"', "&ldquo;go&rdquo;").replace("'", "&rsquo;")
    return f"""<style>
.top{{display:flex;align-items:center;gap:14px;margin:0 0 14px}}.top h1{{margin:0;font-size:46px;line-height:1}}.top svg{{width:58px;height:58px;display:block;margin:-6px 0}}
.row{{display:grid;grid-template-columns:1.06fr 46px 1.4fr 46px 1fr;align-items:stretch}}
.st{{background:var(--panel);border:2px solid var(--ink);box-shadow:4px 4px 0 var(--ink);display:flex;flex-direction:column}}
.st header{{padding:14px 18px 12px;border-bottom:2px solid var(--ink)}}
.st .k{{display:block;font:700 12px/1 "Martian Mono",monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink3);margin-bottom:7px}}
.st b.h{{display:block;font-size:34px;line-height:.95}}
.st.you header{{background:#FBB401;color:#101316;border-bottom-color:#101316}}.st.you .k{{color:#30363B}}
.st .bd{{padding:14px 18px 18px;display:flex;flex-direction:column;gap:10px;color:var(--ink2);font-size:17px;line-height:1.4;flex:1}}
.st code{{align-self:flex-end;font:700 18px/1 "Martian Mono",monospace;background:#FBB401;color:#101316;border:2px solid #101316;padding:12px 18px}}
.me,.bot{{padding:10px 13px;border:2px solid var(--line);color:var(--ink);font-size:16px}}.me{{align-self:flex-end;background:var(--ground)}}.bot{{align-self:flex-start;border-color:#3F7FD9}}
.tags{{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto}}.tags span{{border:2px solid var(--line);padding:6px 9px;font:600 11.5px/1.2 "Martian Mono",monospace;color:var(--ink2)}}
.top-out{{align-self:flex-end;margin-top:auto;display:flex;align-items:flex-end;gap:12px;font:600 12px/1.3 "Martian Mono",monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink3)}}
.ar{{display:flex;align-items:center;justify-content:center}}
.jobs{{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:7px}}
.j{{border:2px solid var(--ink);padding:7px 6px 8px;display:flex;flex-direction:column;gap:3px;min-height:78px}}
.j b{{font-size:28px;line-height:1}}.j span{{font:600 10.5px/1.25 "Martian Mono",monospace;letter-spacing:.02em;color:var(--ink2)}}
.j.ok{{border-color:var(--ok)}}.j.ok b,.j.ok span{{color:var(--ok)}}
.j.run{{border-width:3px}}
.j.you{{background:#FBB401;border-color:#101316}}.j.you b,.j.you span{{color:#101316}}
.j.next{{border-style:dashed;border-color:var(--ink3)}}.j.next b,.j.next span{{color:var(--ink3)}}
.phone .top{{display:grid;grid-template-columns:50px 1fr;gap:0 10px}}.phone .top h1{{font-size:38px}}.phone .top svg{{width:50px;height:50px;grid-row:1/3}}.phone .top .lbl{{font-size:11px;letter-spacing:.06em}}
.phone .row{{grid-template-columns:1fr}}.phone .ar{{padding:9px 0 5px}}.phone .ar svg{{transform:rotate(90deg);width:28px;height:30px}}
.phone .jobs{{grid-template-columns:repeat(3,1fr)}}.phone .j span{{font-size:11.5px}}
</style>
<div class="top">{ROLE_ICONS["superintendent"]}<h1 class="disp">The Superintendent</h1><span class="lbl">One bot, one goal, a whole board</span></div>
<div class="row">
<div class="st you"><header><span class="k">1 &middot; You start it</span><b class="disp h">Say what you want</b></header>
<div class="bd"><span class="me">{wish}</span><span class="bot">Here is the plan. {q(plan)}</span><code>go</code></div></div>
{ARROW}
<div class="st"><header><span class="k">2 &middot; It runs the board</span><b class="disp h">By itself, job after job</b></header>
<div class="bd"><div class="jobs">{tiles}</div><span>{q(job)}</span><div class="tags"><span>a timer wakes it</span><span>a guard checks its merges</span></div></div></div>
{ARROW}
<div class="st you"><header><span class="k">3 &middot; You finish it</span><b class="disp h">Try the result</b></header>
<div class="bd"><span>{asks}</span><span>{end}</span><div class="top-out"><span>Topped out</span>{TOWER}</div></div></div>
</div>"""


# ---------------------------------------------------------------- 2 · the receipt, as an inspection certificate
def receipt_page():
    r = receipt_rows()
    pc = fig(r, "plan check", r"^(\d+) findings.*?(\d+) applied")
    lens = fig(r, "inspect 1", r"(\d+) fixes")
    grep = fig(r, "review", r"Greptile (\d+/\d+)")
    tests = fig(r, "tests", r"(\d+) -> (\d+) passing")
    probes = fig(r, "probes", r"(\d+) of (\d+) mutation")
    spend = fig(r, "spend", r"([\d.]+) USD in paid calls, against a ([\d.]+) USD cap")
    tiles = [
        (f"{pc[0]}", f"plan-check findings from a rival model family, {pc[1]} applied before any code"),
        (f"{lens[0]}", "fixes found by the lens inspectors, all accepted"),
        (("0" if "no findings" in r.get("inspect 2", "") else fig(r, "inspect 2", r"(\d+) findings")[0]),
         "findings from the independent inspector (another family)"),
        (f"{tests[0]}&rarr;{tests[1]}", "tests passing; nothing green at base went red"),
        (f"{probes[0]}/{probes[1]}", "mutation probes caught: each removes a guard, the tests must fail"),
        (f"{grep[0]}", "Greptile review score on the PR"),
    ]
    t = "".join(f'<div class="t"><b class="disp">{a}</b><span>{b}</span></div>' for a, b in tiles)
    return f"""<style>
.card{{background:var(--panel);border:2px solid var(--ink);position:relative;overflow:hidden}}
.hd{{display:flex;justify-content:space-between;align-items:flex-end;padding:22px 28px 14px;border-bottom:2px solid var(--line)}}
.hd h1{{margin:6px 0 0;font-size:54px;line-height:.9}}
.tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:0}}
.t{{padding:20px 28px 22px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);display:flex;flex-direction:column;gap:6px}}
.t:nth-child(3n){{border-right:0}}
.t b{{font-size:64px;line-height:.9;color:var(--ink)}}
.t span{{color:var(--ink2);font-size:16px;max-width:30ch}}
.ft{{display:flex;justify-content:space-between;gap:20px;padding:16px 28px 18px;font:600 13px/1.4 "Martian Mono",monospace;color:var(--ink2)}}
.ft b{{color:var(--ok)}}.po{{display:none}}.phone .po{{display:block}}
.stamp{{position:absolute;right:34px;top:20px;transform:rotate(-9deg);border:4px solid var(--stamp);color:var(--stamp);padding:8px 16px 6px;
 text-align:center;font:800 34px/1 "Big Shoulders Display",sans-serif;text-transform:uppercase;letter-spacing:.04em;opacity:.92}}
.stamp small{{display:block;font:700 12px/1.4 "Martian Mono",monospace;letter-spacing:.12em}}
.phone .hd{{padding:16px 16px 12px}}.phone .hd h1{{font-size:38px}}.phone .hd .lbl{{font-size:10.5px;letter-spacing:.06em;max-width:21em}}
.phone .tiles{{grid-template-columns:1fr 1fr}}.phone .t{{padding:14px 14px 15px 16px}}.phone .t:nth-child(3n){{border-right:1px solid var(--line)}}.phone .t:nth-child(2n){{border-right:0}}.phone .t b{{font-size:46px}}.phone .t span{{font-size:15px}}
.phone .ft{{flex-direction:column;gap:5px;padding:13px 16px 15px}}
.phone .stamp{{right:14px;top:18px;font-size:23px;border-width:3px;padding:6px 10px 5px}}.phone .stamp small{{display:none}}
</style>
<div class="card"><div class="stripe"></div>
<div class="hd"><div><div class="lbl">Inspection certificate &middot; one real job, ticket to merge, run on its own</div>
<h1 class="disp">Every claim, proven</h1></div></div>
<div class="stamp">Merged<small>tree = reviewed tree</small></div>
<div class="tiles">{t}</div>
<div class="ft"><span>Acceptance ledger: <b>every row PASS</b></span><span>Paid calls: at most <b>${spend[0]}</b> of a ${spend[1]} cap</span><span>Lessons saved for the next job</span><span class="po">Merged tree = reviewed tree</span></div>
</div>"""


# ---------------------------------------------------------------- 3 · one job, going up floor by floor
FLOORS = [  # (floor, the step, what happens, what it stops): lesson 4's own steps and sentences; the plan's are in lessons 3 and 4
    ("Top", "Close", "The record is filed, the lessons are written down.",
     "the end of a job that gets skipped because the next one is more fun"),
    ("6", "Merge", "Only when every required check is green.", "something landing that nobody looked at"),
    ("5", "Review the pull request", "Greptile reads it. Your project's own checks run on a clean machine.", '"it works on my computer"'),
    ("4", "Open the pull request", "First every requirement needs its evidence in one table.", '"it should work"'),
    ("3", "Inspect", "Fresh agents first, then a model from another company. They find and never fix.", "the mistake that looks right to whoever made it"),
    ("2", "Build", "It writes the test, sees it fail, writes the code, sees it pass, commits and stops.", "a test written after the code, to fit the code"),
    ("1", "Plan the job", "Another company's model reads the plan before any code.", "the builder from guessing what you meant"),
    ("G", "Start the shift", "It checks the notes against the code. Where they disagree, the code wins.", "starting from yesterday's picture of the project"),
]


def floors_page():
    lesson = ("site", "learn", "one-job.md")
    own = [f for f in FLOORS if f[1] != "Plan the job"]
    says("floors", [f"## {step}" for _n, step, _d, _s in own] + ["it plans this one job, and strangers read the plan"] + [f"What it stops: {s}." for *_x, s in own]
         + ["it checks the notes against the code", "Where they disagree, the code wins.", "Up to nine fresh agents", "One model from another company", "They find and never fix.", "Greptile reads it.",
            "Your project's own checks run on a clean machine"] + [d.rstrip(".") for n, _t, d, _s in own if n in ("Top", "6", "4", "2")], *lesson)
    says("floors", ["gives the plan to models from other companies", "It stops the builder from guessing what you meant."], "site", "learn", "goal-to-board.md")
    q = lambda t: re.sub(r'"([^"]*)"', r"&ldquo;\1&rdquo;", t).replace("'", "&rsquo;")
    no = '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9" fill="#D8432B"/><path d="M5 10h10" stroke="#fff" stroke-width="3.4"/></svg>'
    rows = "".join(f'<div class="fl{" top" if n == "Top" else ""}"><span class="n disp">{n}</span><div class="w"><b class="disp">{t}</b><p>{q(d)}</p></div>'
                   f'<div class="s">{no}<span>{q(s)}</span></div></div>' for n, t, d, s in FLOORS)
    return f"""<style>
.head{{display:grid;grid-template-columns:1fr 340px;align-items:end;margin:0 0 6px 118px}}
.head h1{{margin:0;font-size:46px;line-height:1}}.head div{{display:flex;align-items:baseline;gap:14px}}.head>.lbl{{padding-left:20px;color:var(--ink2)}}
.wrap{{display:grid;grid-template-columns:110px 1fr;align-items:end}}
.crane{{height:100%;position:relative}}.crane svg{{position:absolute;left:0;bottom:0;width:110px;height:100%}}
.bld{{border-left:8px solid var(--ink);border-right:8px solid var(--ink);position:relative}}
.fl{{display:grid;grid-template-columns:64px 1fr 340px;align-items:center;gap:0 16px;padding:11px 18px 12px;border-top:6px solid var(--ink);background:var(--panel)}}
.fl:nth-of-type(even){{background:var(--ground)}}
.fl .n{{font-size:40px;line-height:1;color:var(--ink3);text-align:center}}
.w b{{font-size:25px;line-height:1.05;letter-spacing:.01em}}.w p{{margin:2px 0 0;color:var(--ink2);font-size:16.5px;line-height:1.35;text-wrap:balance}}
.s{{display:grid;grid-template-columns:22px 1fr;gap:11px;align-items:center;font-size:16px;line-height:1.32;text-wrap:balance;color:var(--ink);border-left:2px dashed var(--line);padding:4px 0 4px 16px;min-height:50px}}.s svg{{width:22px;height:22px;display:block}}
.fl.top{{background:#FBB401;border-top-color:#101316;color:#101316}}.fl.top p,.fl.top .n,.fl.top .s{{color:#101316}}.fl.top .s{{border-left-color:#101316}}
.ground{{height:14px;background:repeating-linear-gradient(-45deg,#101316 0 10px,#FBB401 10px 20px);grid-column:1 / span 2}}
.phone .head{{display:block;margin:0 0 10px}}.phone .head h1{{font-size:35px}}.phone .head div{{display:block}}.phone .head>.lbl{{display:none}}.phone .head .lbl{{font-size:11px;letter-spacing:.06em}}
.phone .wrap{{grid-template-columns:1fr}}.phone .crane{{display:none}}.phone .ground{{grid-column:1}}
.phone .fl{{grid-template-columns:44px 1fr;padding:10px 12px 12px 6px;gap:0 10px}}.phone .fl .n{{font-size:32px;align-self:start}}
.phone .s{{grid-column:2;border-left:0;border-top:2px dashed var(--line);padding:7px 0 0;margin-top:8px;min-height:0;font-size:15px}}.phone .fl.top .s{{border-top-color:#101316}}.phone .s span::before{{content:"stops ";opacity:.7}}
.flag{{position:absolute;right:14px;top:-58px}}.phone .flag{{right:0;top:-46px;width:50px;height:46px}}
</style>
<div class="head"><div><h1 class="disp">One job, floor by floor</h1><span class="lbl">How a standard job goes up</span></div><span class="lbl">What each floor stops</span></div>
<div class="wrap"><div class="crane"><svg viewBox="0 0 110 600" preserveAspectRatio="none" aria-hidden="true">
<path d="M40 600V22M60 600V22" stroke="var(--ink3)" stroke-width="5"/>
<path d="M40 560L60 520M60 520L40 480M40 480L60 440M60 440L40 400M40 400L60 360M60 360L40 320M40 320L60 280M60 280L40 240M40 240L60 200M60 200L40 160M40 160L60 120M60 120L40 80M40 80L60 40" stroke="var(--ink3)" stroke-width="3"/>
<path d="M14 20H110" stroke="#FBB401" stroke-width="9"/></svg></div>
<div class="bld"><svg class="flag" width="64" height="58" viewBox="0 0 70 64" aria-hidden="true"><path d="M10 64V4" stroke="var(--ink)" stroke-width="5"/>
<path d="M12 6h50v28H12Z" fill="#FBB401" stroke="#101316" stroke-width="3"/><path d="M28 6L46 34M44 6l18 26" stroke="#101316" stroke-width="7"/></svg>{rows}</div>
<div class="ground"></div></div>"""


# ---------------------------------------------------------------- 4 · the top of a board page, as the board tool makes it
BOARD = ROOT / "examples" / "example-commission" / "board.html"


def board_page(theme, phone):
    """The example's own page in a frame, cut off after the Superintendent's part. Its label says that the data is made up."""
    text = BOARD.read_text(encoding="utf-8")
    if "synthetic demonstration data" not in text or '<section class="glance' not in text:
        raise SystemExit("readme_images: the example board's page lost its label or its Superintendent part")
    cut = f'<script>document.documentElement.setAttribute("data-theme","{theme}")</script><style>.wrap>*:not(.bar):not(.glance):not(#superintendent-detail),[data-theme-toggle]{{display:none!important}}</style>'
    text = text.replace('<button type="button" class="theme-toggle"', '<span class="eyb">Example: a made-up shop, synthetic demonstration data</span><button type="button" class="theme-toggle"', 1)
    return re.sub(r"(<title>.*?</title>)", lambda m: m.group(1) + cut, text, count=1, flags=re.S), 420 if phone else 1316


# ---------------------------------------------------------------- the crew's hats, for the README's table
def hat_svg(role):
    """A site hat as a sticker: a white rim round it, so its dark lines also show on a dark page."""
    art = re.sub(r"^<svg[^>]*>|</svg>$", "", ROLE_ICONS[role])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 3 52 50" width="104" height="100"><style>.r *{{fill:#fff!important;stroke:#fff!important;stroke-width:7px!important;'
            f'stroke-linejoin:round!important;opacity:1!important}}</style><g class="r">{art}</g>{art}</svg>\n')


HATS = ("you", "superintendent", "master", "foreman", "builder", "inspectors")
PAGES = {"superintendent": superintendent_page, "receipt": receipt_page, "floors": floors_page, "board": board_page}
SHOTS = {"dark": ("dark", False), "light": ("light", False), "phone": ("dark", True)}   # the file's ending: (the look, for a phone)


def chrome():
    for b in BROWSERS:
        if b and (Path(b).exists() or shutil.which(b)):
            return b
    raise SystemExit("readme_images: no Chrome or Edge found (set CHROME=<path>)")


def trim(png, pad, wide):
    im = Image.open(png).convert("RGB")
    im = im.crop((0, 0, min(im.width, 2 * wide), im.height))
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).getbbox()
    return im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad)))


def page_html(name, theme, phone, tmp):
    """The page to take the picture of. The board stands in a frame as wide as the screen it is for, so that its own layout answers."""
    if name == "board":
        text, wide = board_page(theme, phone)
        (tmp / f"board-{theme}-{wide}.html").write_text(text, encoding="utf-8")
        return f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0}}iframe{{border:0;width:{wide}px;height:1400px;display:block}}</style><iframe src="board-{theme}-{wide}.html"></iframe>'
    return (f'<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css_vars(theme)}{BASE_CSS}</style></head>'
            f'<body class="{"phone" if phone else "wide"}">{PAGES[name]()}</body></html>')


def shoot(exe, tmp, name, ending):
    theme, phone = SHOTS[ending]
    page, png, out = tmp / f"{name}-{ending}.html", tmp / f"{name}-{ending}.png", OUT / f"{name}-{ending}.webp"
    page.write_text(page_html(name, theme, phone, tmp), encoding="utf-8")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=2", f"--user-data-dir={tmp / (name + ending)}",
                    f"--window-size={'600,1400' if phone else '1316,1400'}", "--virtual-time-budget=6000", f"--screenshot={png}", page.as_uri()], check=True, capture_output=True)
    trim(png, 28 if phone else 40, 420 if phone else 1316).save(out, "WEBP", quality=90, method=6)
    return f"wrote {out.relative_to(ROOT).as_posix()}, {out.stat().st_size // 1024} KB"


def main():
    names = sys.argv[1:] or [*PAGES, "hats"]     # names to draw; none: every picture
    if unknown := [n for n in names if n not in (*PAGES, "hats")]:
        raise SystemExit(f"readme_images: no picture called {', '.join(unknown)}: {', '.join((*PAGES, 'hats'))}")
    OUT.mkdir(parents=True, exist_ok=True)
    if "hats" in names:
        for role in HATS:
            (OUT / f"hat-{role}.svg").write_text(hat_svg(role), encoding="utf-8", newline="\n")
        print("wrote", ", ".join(f"hat-{r}.svg" for r in HATS))
    exe, tmp = chrome(), Path(tempfile.mkdtemp())
    try:
        with ThreadPoolExecutor(3) as pool:
            for line in pool.map(lambda job: shoot(exe, tmp, *job), [(n, e) for n in names if n in PAGES for e in SHOTS]):
                print(line)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
