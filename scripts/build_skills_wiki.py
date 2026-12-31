"""Build skills-wiki/: one page per skill and agent, plus index.md.

The descriptions live in SKILLS, AGENTS and GROUPS below. Change them here, then run:
    python scripts/build_skills_wiki.py
    python scripts/wiki_lint.py skills-wiki
    python scripts/skills_wiki_sync.py
    python scripts/wiki_graph_html.py skills-wiki "Topping Out Skill Atlas"
Never hand-edit the generated pages; they are overwritten.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = ROOT / "skills-wiki"
(W / "agents").mkdir(parents=True, exist_ok=True)
DATE = "2026-09-25"

# name: (one-liner, role-in-foreman, body line, uses, used_by, used_after)
SKILLS = {
    "f-setup": ("Install the method into a repo or upgrade it, write the repo profile, and prove the install",
               "Before the first job, once per repo, and again for each upgrade (never while a job is open).",
               "The first time, the skill isn't in the repo yet: tell the session to read the package's `skills/f-setup/SKILL.md` and follow it. It reads the repo for the gates, remotes and keys before asking you anything, never overwrites a file the repo already has, and commits only on your yes. An upgrade brings the project's Superintendent bot up to date as well.",
               ["f-board", "f-signoff"], [], []),
    "f-sketch": ("Write down a rough idea and its open questions, before anything is decided",
               "Before a job, the very first step: when an idea is worth keeping but not ready to decide.",
               "A notes file, not a plan: what's agreed so far, the open questions and the options turned down. When it's ready it moves on to [[f-survey]].",
               [], [], []),
    "f-survey": ("Turn a rough request into clear decisions, one round of questions at a time",
                "Before a job, step 1: turning an idea into decisions.",
                "It settles each choice by checking the actual code, so the plan written next has no open questions.",
                ["model-council", "agent-council", "speak"], [], ["f-sketch"]),
    "f-blueprint": ("Write the full plan once every decision is made",
                      "Before a job, step 2: the full plan for a project, checked next by [[f-plancheck]] and then split into jobs by [[f-schedule]].",
                      "It sets the goal, the decisions that are fixed, what must be true when it's done, the tasks, and anything that needs your approval. No code yet.",
                      [], [], ["f-survey"]),
    "f-plancheck": ("Have AI models from other companies read the plan fresh and point out problems",
                  "Before a job, step 3, between [[f-blueprint]] and [[f-schedule]]: the plan has to pass this check before it's split into jobs.",
                  "One to five AI models from other companies read the plan side by side, all with the same checklist, and their findings are combined, never voted on.",
                  ["agents/plan-validator"], [], ["f-blueprint"]),
    "f-schedule": ("Split a big plan into jobs, in order, and draw the project board",
                    "Before a job, step 4: it won't start on a plan that hasn't passed the plan check, and it waits for your go before writing anything.",
                    "Anything that needs research or your decision becomes its own job, every requirement belongs to a job, and the ticket wording is copied exactly. Each dependency says what it uses, order-only rules become gates, and each job declares the folders it will change and its size in work orders, so a width report can show how much two jobs at once would gain before you say go. It writes the project's folder and its board.",
                    ["f-board", "agents/simplicity-critic"], [], ["f-plancheck"]),
    "f-shift": ("Start a session as the foreman: read the role, the rules and the playbook first",
                      "Job start: the first command of every new session. It loads the lessons from past jobs that apply to this one.",
                      "It reads the method, the rules, the playbook and the builder's notes, checks the job's facts for itself, then looks over the repo before any work starts.",
                      ["f-board"], [], []),
    "f-board": ("Update the project board when a job starts, merges, gets stuck or is added",
                "Throughout a project: marks a job as started when you say go, merged after the merge, and stuck when it stops.",
                "It works out by itself which jobs are ready and which are waiting, counts each change as a new version, and republishes the board page at the same link. When every job is done the board tops out: it is frozen as the project's record, and the next head gets a new board. An iteration board takes small jobs as they are found. Tags show what each job needs to run (a browser, you present, a screen, a login by its name, never the password), and \"Needs you\" lists what to set up before it runs.",
                [], ["f-schedule", "f-shift", "f-audit"], ["f-signoff"]),
    "f-signoff": ("Close a merged job: check every requirement passed, save the lessons, file the job away",
                "After the merge: closes the job only when every requirement has passed, with nothing put off for later.",
                "Then come the dev report, the choice of the next job, the board update and the handover, in that order. At the board's head it tops the project out instead: a topping out report, the frozen board, and candidate next heads for you to pick from.",
                ["agents/spec-validator-fixer"], [], []),
    "model-council": ("Ask a panel of AI models, each answering on its own, to help settle a design choice",
                      "Before a job, when you allow it: [[f-survey]] can ask it to settle a design choice that doesn't need the code.",
                      "The panel only sees a written brief, never the code. It needs an OpenRouter key.",
                      [], [], []),
    "agent-council": ("Ask AI agents that can read the code to help settle a design choice",
                      "Before a job, optional: [[f-survey]] can ask it about a choice only the code can answer, if you allow the code to be shared.",
                      "A heavier version of [[model-council]]: the agents run on your AI subscriptions and can read the repo.",
                      [], [], []),
    "speak": ("Read one reply out loud as a short spoken summary",
              "Any time: the voice add-on. It can also read [[f-survey]] rounds aloud.",
              "Needs `scripts/speak.ts`, an OpenRouter key and Node.",
              [], [], []),
    "converse": ("Speak a short summary of every reply until you turn it off",
                 "Any time: like [[speak]], but it keeps going for every reply until you stop it.",
                 "Uses the same voice setup as [[speak]].",
                 ["speak"], [], []),
    "f-comply": ("Check whether the agent really follows a rule when it's tempted to break it",
                 "Before trusting a new builder, or before making a rule automatic: it checks that the rules in RULES.md are really followed.",
                 "It grades what the session actually did, not what it said. A result that isn't clear counts as a fail.",
                 [], [], []),
    "f-inspect": ("Have specialist reviewers check the finished job's changes and report only problems",
               "Near the end of a job, the first of two reviews: the foreman runs it once the build is finished, before any pull request. Small, low-risk jobs skip it.",
               "It reviews only this job's changes, makes no fixes and gives no verdict, just findings. Every lens runs on the session's own model. The record goes in `templates/LENS-INSPECTION.md`.",
               ["agents/lens-code", "agents/lens-tests", "agents/lens-errors", "agents/lens-types", "agents/lens-comments", "agents/lens-instructions", "agents/lens-migrations", "agents/lens-loose-ends", "agents/lens-simplify"], [], []),
    "f-greploop": ("Run an open pull request through Greptile's review, up to three rounds",
                   "On every pull request, right after it opens and before you say \"merge\"; a fourth round is your word, \"greploop\". Then the pull request's description is checked, on every job.",
                   "Each finding is checked, the builder makes the fixes, the tests run again every round, and the fixes are pushed with your permission.",
                   [], [], ["f-inspect"]),
    "f-audit": ("Audit the whole codebase between two boards, and turn the findings you keep into their own board",
                "Between boards, only when you pick it: a topping out offers it once 100 jobs have merged since the last audit, and \"next head: audit\" starts it in a fresh foreman session. Never in the middle of a board, never by itself.",
                "It reads main at one pinned commit: the repo's own tools first, then finders from two AI companies, then a script that checks every cited file, line and quote is real, then a skeptic from the other company who tries to disprove each serious finding. What survives is rated against your threat model and written to a run record. You strike or add in one reply, and the kept findings become an audit board, one job per root cause. No reader can write, and a finder's suggested check runs only when it is on a short list of git reads.",
                ["agents/audit-finder", "agents/audit-refuter", "f-board"], [], ["f-signoff"]),
    "f-night-shift": ("Run several jobs one after another without you: a shift boss opens a fresh foreman for each",
                      "When you type /goal night shift with a list of jobs, or a number of jobs to pick: usually before you sleep.",
                      "Each job is its own autonomous run; the boss only starts it and checks the repo. Any stop ends the shift, and so does a completed topping out (the next head is yours to pick); the morning summary is one file. It runs wherever Orca runs: on your computer, or on a Linux server of your own (`SETUP.md` §8b), so your computer can sleep too. Before the first job it checks each job's tags: a job that needs you, or a login that isn't set, is named before bed and skipped if you don't fix it, never left stuck at 2am.",
                      [], [], ["f-signoff"]),
    "f-commission": ("Start a commission: one Superintendent runs the rest of a board toward a goal you set",
                     "Between jobs, when a board has two or more jobs toward one outcome you can measure: [[f-signoff]]'s card offers it as option D, and [[f-schedule]] names it once a board is cut.",
                     "It drafts the charter from your records, asks you at most four questions, commits it, installs the Superintendent's hooks for the tool you use, and prints one grant line. Nothing starts until you paste it. The Superintendent then runs each job as its foreman, merges it, and checks in when it needs you. The role: `Superintendent-Playbook.md`.",
                     ["f-board"], [], ["f-schedule", "f-signoff"]),
    "orca-pi-connect": ("Link the foreman to a Pi, Claude Code or agy builder in the Orca pane beside it, and know when it finishes",
                        "Handing work to the builder in Orca: the foreman sends each work order itself and is woken up when the builder finishes.",
                        "Comes with a finish signal for each builder (Pi's extension, a Stop hook for Claude Code and for agy), starts the builder inside the job's folder without the trust question, and binds a pane it opened itself without asking.",
                        [], [], []),
    "pack-review": ("Bundle the goal, the rules and the changes into one brief for an outside reviewer",
                    "Near the end, the second review: **the foreman** writes one brief for an outside reviewer once the first review's fixes are in, and checks it before it goes out (`templates/PACK-REVIEW.md`).",
                    "It removes anything that names a model or an AI company, so the reviewer judges the work, not who wrote it.",
                    [], [], ["f-inspect"]),
    "xreview": ("Review another session's work with fresh eyes: list each claim, never rewrite it",
                "The second review: run in a **new session from a different AI company** (codex when the foreman is Claude), by hand or with `scripts/cross-review-dispatch.mjs`.",
                "It starts by confirming it hasn't seen the work before, and it never counts on work the same session wrote.",
                [], [], ["pack-review"]),
    "adjudicate": ("Go through a review point by point: accept, reject, partly accept, or can't verify",
                   "The second review: **the foreman** goes through the outside reviewer's findings, and the accepted fixes go to the builder as a work order.",
                   "Every point is checked against the code first. How sure the reviewer sounded doesn't count as evidence.",
                   [], [], ["xreview"]),
    "f-card": ("Save one lesson worth keeping as a Logbook card",
               "The Logbook (the project's memory of lessons): any time something worth keeping is learned, during a job or not.",
               "Each card is a lesson (why), a method (how) or a record of what was built, written from the templates in `foreman/logbook/entries/`, with its evidence.",
               [], [], []),
    "f-search": ("Find Logbook cards about a topic",
                 "The Logbook: any time. [[f-shift]] uses it to load the lessons that apply to a job.",
                 "Searches current cards only; older ones are in [[f-archive-search]].",
                 [], ["f-shift"], []),
    "f-archive": ("Move old Logbook cards to the archive past 250 live cards, keeping 50 index cards and every ruled-out card",
                  "The Logbook: [[f-shift]] and the other card-counting skills run it through by themselves once there are more than 250 cards.",
                  "Moves older cards to `foreman/logbook/archived/` and keeps a short summary set, as `ARCHIVE-SYSTEM.md` describes.",
                  [], ["f-shift"], []),
    "f-archive-search": ("Search the archived Logbook cards",
                         "The Logbook: when [[f-search]] finds nothing and the lesson may be older.",
                         "Searches `foreman/logbook/archived/`.",
                         [], [], ["f-search"]),
    "f-catchup": ("Write Logbook cards for past jobs that never got any",
                  "The Logbook: by itself at every close, for up to three past jobs not yet looked at; by hand to fill it from many past jobs at once, when it shows you what's missing and waits for a yes.",
                  "Checks each lesson against its job before writing it, and skips jobs with nothing to learn.",
                  ["agents/code-explorer"], [], []),
    "f-context": ("Get a full picture of a repo you arrive at cold, before working in it",
                  "The Logbook: when you're new to a repo, or before rethinking a plan. At a job's start, [[f-shift]] already does this for the job.",
                  "It only reads, never changes anything. It can trace features with code-explorer, and `--deep` also digs through the commit history.",
                  ["agents/code-explorer"], [], []),
    "f-distill": ("Turn the most important lessons into firm rules, with your approval",
                  "The Logbook: every 10th close writes a preview of the lessons ready to become rules; you apply it whenever you like. Lessons about the product become rules in the repo's own instructions; lessons about the method become Foreman rules.",
                  "Shows you the proposed rules first and writes nothing until you approve them.",
                  [], [], []),
    "f-dream": ("Look back over past jobs: merge repeated lessons, update stale ones and spot mistakes that keep happening",
                "The Logbook: automatically every 10th close, applying only merges and supersessions its guards allow and leaving the rest for you; or by hand any time, dry run first.",
                "Every change can be undone, and it never removes a card marked critical.",
                [], [], []),
    "f-status": ("Tell you in plain words where things stand and what's next",
                 "Only when you ask. Different from the short status lines at the end of every reply.",
                 "It only uses what's in the current session and runs no tools.",
                 [], [], []),
}

AGENTS = {
    "plan-validator": ("Check a plan against the real code before it's built (used inside f-plancheck)",
                       "Not used on its own: [[f-plancheck]] gives its checklist to every reader."),
    "simplicity-critic": ("Find the overbuilt parts of a plan and suggest the simplest version",
                          "Used, optionally, on the foreman's plan, and on a big project being split in [[f-schedule]]."),
    "handoff-builder": ("Write the handover notes so the next session can pick up the work",
                        "Used at the end of every job that has a next job, from `templates/HANDOFF-SESSION-BRIEF.md`; the answers to its quiz go in a separate file. A topping out writes none."),
    "lens-code": ("Look for bugs and broken project rules in the changed code",
                      "Used as a reviewer inside [[f-inspect]], the first end-of-job review."),
    "lens-errors": ("Find errors that get silently ignored, and risky fallbacks",
                              "Used as a reviewer inside [[f-inspect]]."),
    "lens-types": ("Check that the data types can't hold invalid values",
                             "Used as a reviewer inside [[f-inspect]]."),
    "lens-tests": ("Find changes that aren't properly tested",
                         "Used as a reviewer inside [[f-inspect]]; it adds to the test-coverage check every work order already runs."),
    "lens-comments": ("Check that comments and docs still match the code",
                         "Used as a reviewer inside [[f-inspect]]."),
    "lens-simplify": ("Spot code that could be simpler, without changing what it does",
                        "Used as a reviewer inside [[f-inspect]]; it never edits code while a job is being built."),
    "spec-validator-fixer": ("Correct statements in a plan that are provably wrong",
                             "Used at close: [[f-signoff]] hands it the job file to correct anything the record says that the code doesn't."),
    "code-explorer": ("Trace how an existing feature works through the code",
                      "Optional: the foreman can use it while planning."),
    "lens-instructions": ("Check prompts, skills and templates for contradictions and broken references",
                             "Used as a reviewer inside [[f-inspect]] when skills, prompts or templates change; also used to check Topping Out itself after an edit."),
    "lens-migrations": ("Review database changes: migrations, queries and access rules",
                              "Used as a reviewer inside [[f-inspect]] when the changes touch the database. Every database change also needs your approval."),
    "lens-loose-ends": ("Find what a change should also have touched: an untouched copy, a sibling line, a companion piece, an existing function",
                        "Used as a reviewer inside [[f-inspect]]; the only lens that reads the rest of the repo rather than the diff. Its candidate list comes from a local script in f-inspect's folder."),
    "audit-finder": ("Read one part of the codebase and report what is wrong, with the file, the line and the code quoted",
                     "Used by [[f-audit]], one finder per component, from two AI companies. It finds and never rates: the foreman sets the severity after the finding has been checked."),
    "audit-refuter": ("Try to disprove one audit finding: is it there, does it ship, can it be reached, does it do harm",
                      "Used by [[f-audit]], always from a different AI company than the one that raised the finding. A refutation needs a cited defence, or it counts as unverifiable."),
}


# when to reach for each one, in plain words (the Atlas shows this; the skills' own descriptions stay as the agents' triggers)
WHEN = {
    'f-setup': 'When a repo should start running the method, or a newer package should go over an existing install.',
    'f-sketch': "When you have an idea worth writing down but you're not ready to decide anything about it yet.",
    'f-survey': 'When a request is still vague or has open choices, before anyone writes the plan.',
    'f-blueprint': "When every choice is settled and it's time to write the plan for the whole project.",
    'f-plancheck': "After a plan is written and before it's split into jobs; also on a job's own plan before its second work order.",
    'f-schedule': 'When a plan has passed the plan check and is ready to be split into jobs.',
    'f-shift': 'At the start of every foreman session, before looking at any ticket.',
    'f-board': 'Whenever a job starts, merges, gets stuck or is added, so the board stays true.',
    'f-signoff': "Right after a job's pull request is merged and the merge is confirmed.",
    'model-council': "When a design choice is stuck between options and you've agreed to let AI models weigh in.",
    'agent-council': "When a design choice depends on what's in the code and you've agreed to let agents read it.",
    'speak': "When you'd rather hear a reply than read it.",
    'converse': 'When you want every reply read aloud for a stretch of work.',
    'f-comply': 'Before you trust a Claude builder or foreman with real work, or before turning a rule into an automatic check.',
    'f-inspect': "When a job's build is finished and its tests pass, before the pull request is opened.",
    'f-greploop': 'On every pull request, right after it opens.',
    'f-audit': 'After a topping out says the audit is due and you say "next head: audit". Never in the middle of a board.',
    'f-night-shift': 'Before you sleep, when the next jobs are on the board and you want them built one after another without you.',
    'f-commission': 'When you want one session to run the rest of a board toward one goal, merging each job, and to hear from it only at check-ins.',
    'orca-pi-connect': 'When the builder runs in an Orca pane next to the foreman.',
    'pack-review': "Once the first review's fixes are in, to prepare the brief for the outside reviewer.",
    'xreview': 'When the brief is ready and a session from a different AI company can review the work.',
    'adjudicate': "When the outside reviewer's findings come back.",
    'f-card': 'Whenever you learn something worth remembering for future jobs.',
    'f-search': 'When you want to know what past jobs learned about a topic.',
    'f-archive': 'When the Logbook passes 250 cards (f-shift does it for you).',
    'f-archive-search': 'When a normal Logbook search finds nothing and the lesson might be old.',
    'f-catchup': 'Automatically at every close, for up to three past jobs without lessons; by hand to seed many at once.',
    'f-context': "When you arrive at a repo you don't know, or before re-planning work.",
    'f-distill': 'When the close report says lessons are waiting in the preview, or whenever you like.',
    'f-dream': 'Automatically every 10th close, with guards; by hand any time.',
    'f-status': 'When you want a plain summary of where things stand.',
    'plan-validator': "You don't call it yourself: f-plancheck uses it for every reader.",
    'simplicity-critic': 'When a plan or a project split looks bigger than it needs to be.',
    'handoff-builder': 'At the end of every job that has a next job, to write the notes for the next session.',
    'lens-code': 'In every end-of-job review; it always runs.',
    'lens-errors': 'When the changes touch error handling or fallbacks.',
    'lens-types': 'When the changes touch data types, schemas or rules about valid values.',
    'lens-tests': 'When tests changed, or changed behaviour has no test.',
    'lens-comments': 'When comments or documentation changed.',
    'lens-simplify': 'Last in every end-of-job review, as a report only.',
    'spec-validator-fixer': "In `/f-blueprint`'s accuracy pass, and at close when the job file needs more than a line or two corrected.",
    'code-explorer': 'When the foreman needs to understand how an existing feature works.',
    'lens-instructions': 'When skills, prompts, agents or templates changed. It also runs on demand, outside any job, whenever you decide: ask the session "run lens-instructions over <files or folder>" (`/f-setup` installs it in `.claude/agents/`).',
    'lens-migrations': 'When the changes touch the database.',
    'lens-loose-ends': 'When the changes add functions or edit existing code, which is nearly every job.',
    'audit-finder': "You don't call it yourself: `/f-audit` seats one per part of the codebase.",
    'audit-refuter': "You don't call it yourself: `/f-audit` seats it on every serious finding and on a random sample of the rest.",
}


def fm(title, pid, typ, relates):
    rel = "\n".join(f"  - {r}" for r in relates)
    return f"---\ntitle: {title}\nid: {pid}\ntype: {typ}\nstatus: confirmed\nrelates:\n{rel}\nupdated: {DATE}\n---\n\n"


def skill_page(name):
    one, role, line, uses, used_by, after = SKILLS[name]
    relates = ["index"] + uses + used_by + after
    body = [f"# {name}", "", f"Slash: `/{name}`. Folder: `skills/{name}/SKILL.md`.", "", one[0].upper() + one[1:] + ".", "",
            f"**On site:** {role}", "", line, "", f"**When to use it:** {WHEN[name]}", ""]
    edges = [f"- uses [[{u}]]" for u in uses] + [f"- used by [[{u}]]" for u in used_by] + [f"- used after [[{u}]]" for u in after]
    if edges:
        body += ["## Links", ""] + edges + [""]
    body += ["## See also", "", "- [[index]]", ""]
    return fm(name, name, "skill", list(dict.fromkeys(relates))) + "\n".join(body)


def agent_page(name):
    one, role = AGENTS[name]
    pid = f"agents/{name}"
    users = [s for s, v in SKILLS.items() if pid in v[3]]
    relates = ["index"] + users
    body = [f"# {name}", "", f"Agent: `agents/{name}.md`.", "", one[0].upper() + one[1:] + ".", "",
            f"**On site:** {role}", "", f"**When to use it:** {WHEN[name]}", ""]
    users = sorted(users, key=lambda u: (u != "f-inspect", u))
    if users:
        label = {"f-inspect": "used by [[f-inspect]] (the lens inspection, inside a job)"}
        body += ["## Links", ""] + [f"- {label.get(u, f'used by [[{u}]]')}" for u in users] + [""]
    body += ["## See also", "", "- [[index]]", ""]
    # role text may carry [[...]] links: add them to relates so NEIGHBOR holds both ways
    import re
    for m in re.findall(r"\[\[([^\]]+)\]\]", role):
        if m not in relates:
            relates.append(m)
    return fm(name, pid, "agent", relates) + "\n".join(body)


for n in SKILLS:
    (W / f"{n}.md").write_text(skill_page(n), encoding="utf-8", newline="\n")
for n in AGENTS:
    (W / "agents" / f"{n}.md").write_text(agent_page(n), encoding="utf-8", newline="\n")

GROUPS = [
    ("Setting up", ["f-setup"]),
    ("Before a job: plan → project", ["f-sketch", "f-survey", "f-blueprint", "f-plancheck", "f-schedule"]),
    ("Settling a fork", ["model-council", "agent-council"]),
    ("Starting and running a job", ["f-shift", "f-board", "orca-pi-connect"]),
    ("The end game: two inspections", ["f-inspect", "pack-review", "xreview", "adjudicate"]),
    ("PR and merge", ["f-greploop"]),
    ("Close", ["f-signoff"]),
    ("Several jobs in a row", ["f-night-shift"]),
    ("A whole board under a commission", ["f-commission"]),
    ("Between boards: the audit", ["f-audit"]),
    ("The Logbook: context that outlives a job", ["f-card", "f-search", "f-archive", "f-archive-search", "f-catchup", "f-context", "f-distill", "f-dream"]),
    ("Catch-up", ["f-status"]),
    ("Rules that bind", ["f-comply"]),
    ("Voice", ["speak", "converse"]),
]
AG_GROUPS = [
    ("Agents still in use", ["simplicity-critic", "handoff-builder", "spec-validator-fixer"]),
    ("Used only inside f-plancheck", ["plan-validator"]),
    ("Agents used as review lenses (through f-inspect)", ["lens-code", "lens-errors", "lens-types", "lens-tests", "lens-comments", "lens-instructions", "lens-migrations", "lens-loose-ends", "lens-simplify"]),
    ("Agents used only inside f-audit", ["audit-finder", "audit-refuter"]),
    ("Agents that are optional", ["code-explorer"]),
]
all_ids = list(SKILLS) + [f"agents/{a}" for a in AGENTS]
idx = [fm("Skills map", "index", "map", all_ids).rstrip("\n"), "", "# Skills map", "",
       "Topping Out's skills and agents. Cold agents start here: catalog, then one map page, then that skill's `SKILL.md` or agent file. `f-*` skills are Topping Out's own; the rest are shared tools Topping Out uses.", "",
       "The method itself: `../README.md` → `../METHOD.md`. The whole flow as a picture: `../flow.html`.", ""]
for title, names in GROUPS:
    idx += [f"## {title}", ""] + [f"- [[{n}]]: {SKILLS[n][0]}" for n in names] + [""]
idx += ["**Do the agents still matter?** Yes, but fewer. The foreman plays the planning roles and the builder assembles, so the planning and assembly agents aren't used. The ones below are how the plan and the build get checked.", ""]
for title, names in AG_GROUPS:
    idx += [f"## {title}", ""] + [f"- [[agents/{n}]]: {AGENTS[n][0]}" for n in names] + [""]
idx += ["## The record", "", "The foreman plans and the builder builds from work orders; there are no planning or build agents. The job **file** and its templates (`../foreman/templates/`) are the record of every job.", "", "Picture of the same body links: [graph.html](graph.html).", ""]
(W / "index.md").write_text("\n".join(idx), encoding="utf-8", newline="\n")

(W / "README.md").write_text("""# Skills wiki

Mirror graph of the **runnable** skills in `skills/` and the agents in `agents/`.

**Folders run. This wiki maps.** Cold start: `[[index]]`. The process: `../METHOD.md`. The flow: `../flow.html`.

A skill is not done until `skills/<name>/SKILL.md` **and** `skills-wiki/<name>.md` exist. Agents live in `skills-wiki/agents/`.

```
python scripts/wiki_lint.py skills-wiki
python scripts/wiki_graph_html.py skills-wiki "Topping Out Skill Atlas"
python scripts/skills_wiki_sync.py .
```
""", encoding="utf-8", newline="\n")

(W / "_template.md").write_text(f"""---
title: skill-name
id: skill-name
type: skill
status: draft
relates:
  - index
updated: {DATE}
---

# skill-name

Slash: `/skill-name`. Folder: `skills/skill-name/SKILL.md`.

One line: what it does. Do not paste the SKILL.md.

**On site:** where it sits in the flow.

## See also

- [[index]]
""", encoding="utf-8", newline="\n")
print("pages:", len(SKILLS), "skills,", len(AGENTS), "agents")
