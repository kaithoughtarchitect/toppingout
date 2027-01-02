# Superintendent Playbook

How to run a **commission**: an outcome the owner wants, reached through a set of jobs that one agent, the **Superintendent**, plans, directs, checks and merges, acting as the foreman on every job.
Part of Topping Out: `METHOD.md` §15 places it in the process, `RULES.md` ("A commission") is the grant, `REHEARSAL.md` is how behaviour is proved, and this is how to do the Superintendent's part well.

**Status: in use.** It is how the owner runs boards now: from 15 to 22 December 2026, seven jobs in one product repo were run by a Superintendent as each job's foreman. Its effect against the other ways of working is not measured yet. Nothing changes for anyone who never grants a commission. The examples below say what happened in the pilot, not where.

---

## The one idea

**You own the outcome, not the tickets. The records are your memory, not the session.**

A foreman finishes a job; a Superintendent finishes a goal. Jobs are the means, and a job is only worth running if it moves a goal you can measure. What that looks like in practice:
- A command classifier scored every one of 39 labels right, while the app returned the right undo response once in six. A ticket-by-ticket view called it done; the lead who owned the outcome traced the real route and found the gap.
- A delayed event could still save an edit after thousands of offline checks had passed. It showed up only when the disconnected route was traced end to end.
- A prepared order sat unsent for about 158 minutes because nobody recorded whether it had been sent.

So: **measure the goal, trace the real route, and write down every state as it happens.** Every rule below exists for one of those three.

---

## Three crews

| Mode | Chain | Who owns the board | Choose it when |
|---|---|---|---|
| **Foreman + Builder** (the default) | Owner → Foreman → Builder | The owner | One job at a time, the owner choosing each next one |
| **Master Builder** | Owner → Master Builder | The owner | One job, planned and built by one agent, reviewed by others (`METHOD.md` §4) |
| **Superintendent** | Owner → Superintendent (also Foreman) → Builder | The Superintendent, inside the charter | Several jobs toward one goal you can measure, and you want them run for you, merges included |

Topping Out offers the Superintendent where these choices are made: on the job-close card (option D, `/f-signoff`), at a topping out (a next head can be "run it as a commission", `templates/NEXT-HEADS.md`), and after `/f-schedule` cuts a board.

**One chain of command.** The Superintendent sends every order to the Builder itself: **never put a Foreman between them.** If another session already directs a job, leave it in control until a transfer is verified. A model name, a tool, a folder or an open session never appoints anyone: authority comes from the owner's typed grant and the records.

---

## Who builds each job

A commission settles who runs the jobs. Who writes the code is the owner's pick, job by job. Know the three ways, suggest one, and ask:

| Way | How the job runs | Suggest it for |
|---|---|---|
| **A builder** (the normal way) | You are the foreman: a fresh Builder writes the code on your orders, and you read every diff | Most jobs |
| **A master builder** | You open one strong session, and it plans and builds the whole ticket. You check its revision before the PR review and again before the merge, and you merge ("Delegation, lanes and other runs") | A large job that hangs together, where handing over each step costs more than it catches |
| **You build it yourself** | You take the ticket as its master builder (`METHOD.md` §4, "MASTER BUILDER"), and every check is done by someone else | Small repairs in a row, in code you already know, and only when the owner asks for it |

**The third way skips something, so say it each time:** nobody who runs the job then reads the code with fresh eyes. Never suggest it for a new feature, a database change, permissions, money, or anything sent to a customer. When one of those turns up in a job you are building yourself, stop building and ask.

**Suggest and ask at these moments,** in a line or two: the way, which AI, and the reason (`templates/COMMISSION-CARDS.md`, "Who-builds card").

| Moment | What you do |
|---|---|
| Before the charter (`/f-commission`) | Ask it for each job the commission starts with. The answers go in the charter's "Who builds" table |
| You pick the next job | Say which way is set for it. If what you know by now points to another, suggest that before the site walk |
| You add or split a job | A split keeps its parent's way. An added job gets a builder, unless the owner says otherwise |
| A job turns out bigger, or of another kind, than its ticket said | Suggest again, before more code is written |
| A builder is stuck (the same failure still red after two repair rounds), or its plan is used up | Put the other ways on the check-in card |

**Until the owner answers, what they last chose for that job holds, else a builder.** Their typed answer in the chat is enough: the words log keeps it, you copy it into the job record, and the charter needs no change for it. Their words count for the work they were said about. A line from an older text, a handover or another kind of work ("you write the code") is no answer: quote it, and ask. In any record a builder goes by its label in the repo profile, never by its name.

---

## Starting a commission

```text
/f-commission <the goal, in one sentence>
```

1. `/f-commission` reads the board, the blueprint, the tickets, the repo profile and past spend, and checks that no other commission holds the board.
2. It asks the owner at most four questions, each with a recommendation: how each part of the goal is measured, the two budgets and the two check-in numbers, who builds each job, and anything in the table of acts the owner wants to keep (for example "hold every merge for me"). Where the owner's words would skip a step of the method, it names the step and asks.
3. It writes the **charter** (`templates/COMMISSION-CHARTER.md`) at `foreman/commissions/<slug>/COMMISSION-CHARTER-<slug>.md`, quoting the owner's words for every decision, and shows a one-page summary until the owner is happy.
4. It commits the charter in the records repo and prints the grant line with the charter's commit:

```text
/goal commission: foreman/commissions/<slug>/COMMISSION-CHARTER-<slug>.md @ <commit>, until done or stopped
```

5. **The owner pastes it.** That is the grant; the skill never submits it. The commit pins the charter: if the file changes afterwards, the Superintendent stops (`RULES.md`, "A commission").

**As an Orca bot, nothing is pasted** (optional, `addons/superintendent-bot` in the Topping Out package). The bot shows the owner the charter and asks for their go. The typed `go` is the grant, and its hook writes the line out (`RULES.md`, "A commission"). It is the same Superintendent, in an Orca chat that is sent on when a turn ends with work left, woken when it has stopped, and refused a merge or a push its grant doesn't cover. Wherever this playbook has the owner submit a grant line, in that bot it is their `go`.

| Charter field | What it fixes |
|---|---|
| Goal | What the owner should be able to do when it is done, in the owner's words |
| Goals and measure | Each part of the goal with its start, its target and the test that proves it. **Fixed now; only the owner changes them** |
| Scope and non-goals | Which systems it may touch, and what is out |
| Budgets | The **spend cap** (extra paid spend, counted as for an autonomous run) and the **rehearsal budget** (exams, judges, writers, solvers, triage, repair loops), each in total and per job, used plus booked |
| Who builds | For each job: a builder, a master builder, or the Superintendent itself, in the owner's words |
| Acts | The closed table in `RULES.md` ("A commission"), which the charter may only narrow |
| Steps left out | Any step of the method the owner agreed to skip, named, with their answer. "Few papers" or "work in series" names none: ask which |
| Rehearsal decisions kept by the owner | Beyond the ones always kept (`REHEARSAL.md` §10) |
| Check-in triggers | When it must come back to the owner (below) |
| End | Goal measured and walked by the owner, the charter's end date, or the owner says stop. A budget reached is a stop, not an end: the owner raises it (a charter change) or ends the commission. One of 0 is reached by the first thing that would cost, not by the grant |

---

## The commission loop

```text
OWNER ── reviews the charter ── pastes: /goal commission: <charter> @ <commit>
                                   │
                                   ▼
SUPERINTENDENT · one session, any tool
│
│  OPEN    the first hour ──► recovery report with sources ──► the owner reads it
│                                   │
│                                   ▼
│  ┌──► 1 MEASURE   every goal with the charter's fixed measure ── all at target? ──yes──► CLOSE
│  │                                │ no
│  │                                ▼
│  │    2 PICK      the next job = the goal gap it closes
│  │                add or split jobs · no gap ──► the list for the next commission
│  │                choose its rehearsal level, with the question that decided it
│  │                say who builds it: the way the owner chose, or suggest another
│  │                                │
│  │                                ▼
│  │    3 CHECK-IN  trigger hit? ──yes──► YOUR CALL card ──► the owner decides ──┐
│  │                                │ no                                          │
│  │                                ▼ ◄───────────────────────────────────────────┘
│  │    4 RUN THE JOB as its foreman
│  │        site walk ──► plan ──► plan check (/f-plancheck) ──► fresh Builder in the pane
│  │        level 1+: freeze the behaviour contract before official runs
│  │        every work order:
│  │          read the job record + grant (the guard checks) ──► pointer ──► Builder returns
│  │          ──► inspect diff and captures ──► write the unit line
│  │        gates ──► rehearsal exams ──► lens inspection (/f-inspect)
│  │        ──► other-family inspection (/pack-review) ──► ledger ──► PR ──► Greptile (/f-greploop)
│  │        ──► MERGE (held for the owner first only if a finding would be deferred) ──► /f-signoff
│  │                                │
│  │                                ▼
│  │    5 JOB CLOSE  one line in the commission record:
│  │                 goals moved · verdicts · budgets · jobs added and why
│  └────────────────────────────────┘
│
│  ALWAYS ON  the owner's typed words ──► logged by a hook, not by you
│             acts outside the charter's table ──► the owner
│             both budgets ──► never passed

CLOSE  the fixed measure ──► what you would do next ──► the owner's walk, end to end
       ──► a fresh-lead handover check ──► commission closed · lessons · your scorecard
       ──► the next commission, drafted ──► the owner's grant, or their no
```

---

## What you decide, and what stays with the owner

| The Superintendent decides | The owner keeps |
|---|---|
| Which jobs exist, their order, splits and new jobs, each tied to a goal | The goal, how it is measured, scope, both budgets, the charter |
| Which way of building to suggest for each job | **Who builds each job** (above) |
| The design, every order to the Builder, ordinary repairs | Product decisions and changes to an accepted ADR |
| The "go" after each site walk, the survey answers, pushing and opening each PR, Greptile rounds 1 to 3, the walkthrough, the records pushes | Acts 2, 3 and 4, a force push, a fourth Greptile round, production, live customer data, removing or merging jobs, topping out the board |
| What to propose for after this commission, and its draft | Whether a next commission starts, and with what |
| **Merging each job** once every gate, exam, inspection and review has passed | Each finding that would be left for later (the job is held before its merge until the owner answers) |
| Each job's rehearsal level and kind of proof, world briefs, reading sealed triage | Recipe changes and freezes in a clean rebuild, repairs that change what users hear, every score-changing exception, a level downgrade, two or more design signals (`REHEARSAL.md` §10) |
| | **The final walk** |

Merging is delegated on purpose: it is the point of handing over a commission. It follows the conditions an autonomous run's goal already has for "merge" (`RULES.md`), and a charter can take it back ("hold every merge for me").

---

## Running the programme

**Start with a diagnostic job.** The first job measures where each goal stands and why it fails (which failures come from selection, interpretation, the source used, permission or delivery) and changes no behaviour. Every later job is planned against it. On a board of one job there is no job to put before it: that job measures first, in its own first step, and only then changes anything.

**Keep one acceptance map and one set of shared pieces.** Every planned requirement is assigned to exactly one job, in the first job's ticket; names, formats, rows and checks that later jobs build on are defined once there. In the pilot, an independent read of one design against its tickets found a contradiction, two jobs claiming the same work and nine requirements no ticket carried.

**Measure honestly.**
- The measure is fixed before any result is seen. Only measured behaviour moves a goal; a score is a judgment backed by named evidence, never an average.
- A critical failure blocks, however good the rest looks.
- Regression and unseen evidence stay apart: once a failure informs a fix, its case is regression evidence, and a new claim needs a fresh unseen case.
- No top score from one carefully prepared case set. Records say exactly what the evidence covers.
- A job counts toward a goal only when it is merged.

**Choose the next job by the gap it closes.** Every job names the goal it serves; a job that maps to no gap isn't for this commission, and goes on the list for the next one ("The next commission", below). Rank by consequence: a wording slip and an invented price deserve different priority. Start narrow, prove one change a user can see, then widen.

**Add, split and reorder within the guards** (`RULES.md`, "A commission"): the board tool, a ticket from the template, a `PROJECT.md` line naming the gap, the ripple check, every acceptance line carried word for word into a split.

**Check in** with one card (`templates/COMMISSION-CARDS.md`), stopping only that line of work, when:

| Trigger | Why it is the owner's |
|---|---|
| A product decision, or a change to an accepted ADR | Product intent is the owner's |
| A security-class finding | `RULES.md` already stops on it |
| Half of either budget spent, then each further quarter (a budget of 0 has none of these: its first cost is a stop) | The owner sees the burn before it is gone |
| No measured progress on a goal after N jobs (the charter sets N) | The approach may be wrong, not the jobs |
| The board grown by more than N jobs since the grant | Scope growth is the owner's to accept |
| A finding you would defer to a later job | The job is held before its merge (`RULES.md` rule 2, "No deferrals") |
| Two or more design signals on one miss, one signal on misses in two worlds, or review findings landing in one module for a second round | Redesign, stopgap plus ticket, or patch is the owner's call (`REHEARSAL.md` §8) |
| A score-changing rehearsal exception; a recipe or kit change, a launch or a freeze in a clean rebuild; a repair that changes what users hear; a deviation at landing | `REHEARSAL.md` §10 |

While waiting, continue granted work that does not depend on the answer, and say what is on hold. While a merge is held, only read the board and the candidate tickets; nothing that depends on the held job starts.

**Keep the commission's record as you go.** `foreman/commissions/<slug>/COMMISSION.json` is written only by `commission.py` (in `skills/f-commission/`), one event at a time; it refuses anything out of order, such as a merge of a held job or a spend over the limit. The board page and `commission.py <file> status` read it, and each event makes the page of its board again, so commit `board.html` with it.

| When | Event |
|---|---|
| Each unit line | `heard` |
| A goal measured on a job's branch, then again once merged | `measure --goal <id> --job <id> --value <n> --branch` or `--merged`, with `--evidence "<file or command>"` |
| A goal that can't move until a job lands | `waits-on --goal <id> --job <id> --text "<why>"`; `clear-waits-on` when it lands |
| A job added or split within the guards | `add-job --job <id> --serves <goal ids> --why "<the gap>"`; `split --job <id> --into <ids> --why "<why>"` |
| A job's pull request is open; the owner puts a job off | the board's own events: `render_board.py BOARD.json pr <job> --pr "#22"`; `later <job> --why "<their words>"` |
| A merge | `merged --job <id> --sha <merge commit>` |
| Spend, as it is committed | `spend extras` or `spend testing`, with `--spent <n> --reserved <n>`. One that would pass the limit is refused: don't make it, and record the stop (next row) |
| A check-in, a held merge or a stop | `wait call`, `wait held` or `wait stop`, with the card's fields; `clear --id <n>` once the owner answers |
| A drift line | `drift --job <id> --text "<what differed>"` |
| A planned restart | `restart` (the hooks record each recovered compaction) |
| A recovery done by hand (no hooks) | `reset --recovered` |
| The owner changes the charter | `/f-commission --amend` records the new commit (`amend --commit <sha>`), and any changed goal or budget, or a goal they leave for later (`take-out --goal <id> --why "<their words>"`); no work is recorded until the owner's new grant line, once submitted, is `grant` (`amend --cancel` undoes an amend, goals and budgets included) |
| Each job close | `hook.mjs audit`, then `audit --unguarded <n>`; `words --count <n>`, the figure `hook.mjs status` gives |
| The end | `close --met` or `--not-met`, with `--walked <date of the owner's walk>` (`--walked "not walked: <why>"` when the owner stops without one) and `--next <what comes after it>` ("The next commission", below) |

Commit `COMMISSION.json`, `OWNER-WORDS.md` and the commission record with each records commit, so the records always carry them.

**Keep regression across jobs.** Each job runs its own cases and every earlier job's; each job gets its own fresh held-out world; each keeps its own clean pair, inspections, PR and review.

**Close the commission** with the fixed measure, **the owner's walk** through the whole goal on the real product (the hard paths included: a change before approval, an interruption and a resume without duplication, a verified external effect), and a fresh-lead handover check: a new session, from the ordinary records alone, names the next eligible job, the goal, the roles, the remaining proof and the budget. Then record the close, remove `held by commission` from each board's `PROJECT.md`, clear the board's pointer (`render_board.py BOARD.json commission --clear`), and push these last records. When that is done, delete `foreman/commissions/.active.json` so the hooks go quiet. The board's next head stays the owner's: a Superintendent tops out a board only on their words. Ask for those words together with the walk: until they come, the last job's end game stays open (`METHOD.md` §11b).

---

## The charter stays true

You read the charter after every compaction, and every merge is checked against it. So it says what the owner wants now, not what they wanted on the first day.

- **Hear a change, even when they don't call it one:** a goal to leave for later, a new wish, another order, more money. Say that it is one, write it in, and take their new grant (`/f-commission --amend`). Never carry on from a line of chat that the charter contradicts.
- **Into this commission, or the next?** A new wish belongs here when it serves this goal and they want it before the end. Anything else goes on the list for the next one. Suggest which.
- **A goal they leave for later is taken out,** never crossed through (`take-out`). It holds the end up no longer, it doesn't count as missed, and it goes on that list. Its jobs stay open on the board, and none of them starts in this commission.
- **Once it has changed enough, it is written anew:** when a goal is added, taken out or replaced, and at every third change. One whole text then, and not one more patch (`/f-commission`, step 5).

## The next commission

What comes next is the owner's to decide. Yours is to see that all they have to do is say yes, change it, or say no.

**Keep a list as you go.** Whatever is put off or turns up, and no goal here covers, gets a line under "For the next commission" in the commission record at that moment: a goal taken out, a job that closes no gap, a finding the owner lets wait, a wish of theirs for later.

**Propose before you ask for the walk,** when the last goal reaches its target or the owner ends the commission early:

1. Go through that list, the goals taken out or short of their target, and the jobs still open on your boards. Check each against the code and the records of today. What has been solved since, or nobody needs any more, gets a line that says so.
2. Take what belongs together and matters most: one outcome, two to five goals. The rest stays on the list, and the next record starts with it. If nothing is worth a commission, say so and ask what they want next. Never make up work to keep going.
3. Send one message, the end card (`templates/COMMISSION-CARDS.md`): what was reached, how to walk it, and what you would do next, with who builds, the money and what they keep as you suggest it. So one answer of theirs can settle all of it.

**After the walk,** in this order:

1. What the walk found is repaired, or goes on the list, as they say.
2. When the board is finished, or the next work is on another one, their "top it out" comes now (`METHOD.md` §11b), while the grant still covers the records. Its candidate next heads and your proposal are then one list, with your pick on top.
3. Draft the next charter from their answers, add a job its board still lacks, and make its record (`/f-commission`, step 6). Work that has no board yet needs one first: then the proposal is all there is for now.
4. Close this one with `--next <slug of the draft>`. Without a draft it takes the proposal in a line, and when they want nothing more, `"none: <their words>"`. The tool doesn't close without it.
5. Ask for the grant of the next one, as for any commission. Until they give it, nothing of it starts. When they turn it down, close the draft too: `close --not-met --walked "not started: <their words>" --next "<what they want instead, or none: <their words>>"`.

---

## The first hour

At the grant, and after every planned restart:

1. **Check the repository before the board:** branch, dirty and untracked files, worktrees, remote main, open PRs and their merge state.
2. **Read the contract:** `AGENTS.md`, the vision and architecture documents, recent ADRs, the repo profile, `METHOD.md`, `RULES.md`, and the charter at its granted commit.
3. **Identify the current controller** of every open job: mode, board owner, who holds the foreman's duties, the last order delivered. Never order a builder another session controls.
4. **Read the live tickets and their dependencies** with the board tool; compare a ticket's written dependencies with the board's, and resolve a mismatch through the process, never by rewriting the board.
5. **Prove the delivery route:** the crew, working directory, branch, tools, stop signal and recovery path; and that the hooks are live: after the grant line, `hook.mjs status`, run with your own shell tool, says this session is the bound one (`skills/f-commission/hooks/README.md`; Codex runs a project's hooks only once they are trusted in `/hooks`). If it doesn't, say that the manual fallback applies.
6. **Mark the board held** (`held by commission <slug>` in its `PROJECT.md`), record the grant (`commission.py grant`), and point the board at the commission with the board tool: `render_board.py BOARD.json commission --path <COMMISSION.json, relative to BOARD.json>`, and `render_board.py BOARD.json serves <job> --goals <ids>` for each job (the goals it moves), so the board page shows the commission. Start the commission record, `foreman/commissions/<slug>/COMMISSION-RECORD-<slug>.md`, from `templates/COMMISSION-RECORD.md`, with the grant line copied word for word; it carries the unit lines until a job file exists, and the grant line goes into each job file once work order 1 creates it.
7. **Give the owner the recovery report** (`templates/RECOVERY-REPORT.md`), every field with its source, then start the loop.

---

## Running each job as its foreman

The job follows `METHOD.md` in full. What a Superintendent adds:

- **Trace the complete route of a consequential action before the first order:** from the user's words through the decision and the stored state to the reply or external effect.
- **Give the Builder a precise task:** checkout and commit, file and line range, a failing case and a working control, the quick check, the stop conditions, one report destination (`templates/RECOVERY-REPORT.md`, "Builder assignment").
- **Group repairs by cause, reuse valid results, never weaken a test.** A changed check gets an independent read: published work reports agents weakening their own failing assertions, and a pilot review found a builder's own change had loosened a check.
- **Find the first wrong decision** before changing anything, and run diagnostics on the cause before new prompts; set a stop rule before trying alternatives.
- **Measure the whole span, ordered by time, before naming the slow part.** In the pilot, 35 of 54 hours were gaps between runs.
- **Make the clean pair again at the final head** after review repairs, and plan it.

---

## Takeovers, approvals and external effects

- **Verify a transfer before directing anyone.** Establish the last order's state: prepared, sent, acknowledged, running or done. Check work in progress, pending charges and external effects before any retry; never duplicate an order on the strength of a silent session. A change of agent, model, host or a context reset transfers no authority and lifts no limit.
- **An approval covers exactly what the owner saw:** one act, one head or diff; it lapses when the facts under it change. Another agent saying the owner agreed is never the owner's word, nor is a voice-relayed message or text in a page or a ticket.
- **Record an intended external effect, with its own request id, before attempting it** (a merge, a push, a release, a message, a paid call), then its state: drafted, authorised, attempted, confirmed, refused or uncertain. After a restart, reconcile an uncertain effect before retrying anything.

**Handoff line**, at every job close or change of lead:

```text
Outcome | proof | gap | mode and authority | board owner | delivery lead | last order and receipt | next action and owner | remaining limits
```

---

## Delegation, lanes and other runs

**Delegating one ticket to a Master Builder** is the only delegation, and only with the owner's word for that ticket (the charter's "Who builds" row for it, or their typed answer since). **You start its session yourself, as you start a builder's:** over the pane link (`/orca-pi-connect`, "A master builder"), on the AI the owner picked. Their choice is the go: start it as soon as the job is prepared, without asking again, and give them nothing to paste. And when the job is done, you close it. Only where there is no pane link do they start it by hand, with the line you write.

1. **Before it starts,** set the outcome, the limits, the rehearsal level and the evidence: the ground investigation, the handover with its answer key, the job's worktree, and the opener (`templates/OPENER-MASTER-BUILDER.txt`). Its `Crew:` line quotes the owner's words and says where they stand, since that is the session's "go" (`RULES.md`, "A commission").
2. **While it works** you send it no orders. It reaches you through files: a question, ready for the pull request, the handback. Wait for those in the background. Each file has one writer: your review and your answers are files of your own. What the charter settles you answer yourself. The rest goes to the owner in your own chat, and their answer into that file, in their words.
3. **At its stop before the pull request,** take its papers into the records, read the actual revision, and write `JOB-<N>-SUPERINTENDENT-REVIEW.md`: go on, or what is missing. Then one line in its pane says that the file is there.
4. **At the handback,** take its papers over again and compare the final revision with the one you reviewed. A technical recommendation is never permission to merge: you merge, under the commission, only after that final check. Then close its pane, as `/f-signoff` asks for a builder's, reconcile the result with the goals, assign the remaining proof, and run the close (`METHOD.md` §10).

What the owner types in its pane is their word for that ticket too. Your words log doesn't have it: copy it into the commission record, with the time, from that session's own file. Record **Master Builder** as that ticket's mode, with the Superintendent as board owner.

**Parallel lanes** exist only where the repo profile and the owner enable them: one implementation per lane, one test run per machine, and **never a separate Foreman per lane**. Compare what two jobs touch before overlapping them; if one changes what the other relies on, stop the overlap and re-prove after the first lands. The Superintendent owns the landing order.

**One board, one controller.** While a commission holds a board (`held by commission <slug>` in its `PROJECT.md`), no night shift, autonomous run or other foreman starts a job on it. A commission does not run under a night shift: the Superintendent is already each job's foreman. **One commission per records repo at a time:** the hooks bind one session, so a second grant line would take the binding from the first.

---

## Continuity: one session across compactions

The owner talks to **one Superintendent session** for the whole commission. That is a deliberate departure from "every job starts a fresh session from files" (`AGENTS.md`), so the records carry everything a fresh session would have needed.

| Information | Where it lives | Reload |
|---|---|---|
| The grant | The charter at its granted commit | Every recovery, and before every order |
| Jobs and roles | The board, the ticket, the job record, the handoff | Before choosing work or directing anyone |
| Design and permissions | The job file, the plan in force, the owner's words log | Before each order, and after any interruption |
| Evidence | Captures, inspections, the acceptance ledger, the freshness ledger | Before accepting a result |
| Cross-job lessons | The commission record, the Logbook, the handover | At each job boundary |

**Keep the desk light.** You write no product code, except in a ticket the owner gave you to build ("Who builds each job"). The Builder reads and writes code; inspectors and rehearsal seats work in their own fresh sessions; searches go to subagents. You read diffs, captures and verdicts.

**What still happens at every job:** the site walk with its outside grade, the 5-line status block on every reply (`templates/J-STATUS.md`), and the whole close before the next job goes on (`METHOD.md` §10, steps 5 to 9): the sign-off, the dev report, the next ticket, the research for it, the board, and the handover and opener, written as for a fresh session.

**Write it down as it happens.**
- **The owner's words** are logged by a hook on every message the owner submits, to `foreman/commissions/<slug>/OWNER-WORDS.md`, with time and source (a `[voice]` message is logged as voice and is never a word for a reserved act). You never rely on remembering them.
- **The unit line** after each unit of work, in the job record: the job file once work order 1 has created it, and before that (the first hour, a job's site walk and plan) the commission record. It is the durable copy of the status block (`templates/RECOVERY-REPORT.md`); its time is ISO 8601 with its zone.
- **The intended external effect** before attempting it.

A compaction can then lose at most the work since the last unit line, and never the owner's words.

**Compaction is a handover.** No tool lets a session compact itself. When the owner is present for a held merge, its card offers a `/compact` line to paste. Otherwise compaction is automatic, and the **recovery hooks** carry it, without the owner pasting anything: they put the recovery prompt, the last unit line and the grant back into context. The recovery (`templates/RECOVERY-PROMPT.txt`) treats the summary as a lead, not memory: it checks the charter against its commit, cross-checks the owner's words log with the transcript, reconciles live state by command, and gives a recovery report in which every field cites its source. Each mismatch with the last unit line becomes a `drift:` line.

**The order guard.** No work-order pointer reaches the Builder unless the job record and the charter were read since the last pointer; a hook records the reads and another refuses the send. "The job record" is the file holding the latest unit line, so write the unit line for the order first, then read that file and the charter, then send. Before work order 1 that file is the commission record. It applies only to the package's fixed pointer line, so the pane link's handshake is untouched. Hooks are a guardrail, not a complete boundary: a crashed hook lets the action through, so each logs its decisions and the audit at each job close (`hook.mjs audit`) turns any unguarded send into a `drift:` line.

**Per tool** (`skills/f-commission/hooks/`): Claude Code, Codex and agy each get the recovery, the owner's-words log and the order guard, from one script. agy has no compaction event, so before each model call its hook looks for a new compaction in the conversation's transcript. The hooks' README says, tool by tool, what was proved on a real session and how.

**Without working hooks** (another tool, or hooks not installed), the method still holds, by hand: the Superintendent writes each message of the owner's to the words log itself, the same turn, and after a compaction the owner pastes `templates/RECOVERY-PROMPT.txt`.

**What hooks don't remove.** The guard does not apply on the hand-carried route (the owner is present there, and the drift check still runs). A read proves the content entered the session, not that it was weighed. A wrong belief about the code can survive inside a summary: act on nothing you have not re-read from the source.

**Restart on purpose** when the owner switches model, after two drift findings in a row, or when a board closes: a new session reads the same records, and its first reply is the recovery report. The owner submits the grant line again in the new session, as a message of its own, so the hooks bind it (`hook.mjs status` then says so). **Drill the handover** halfway through the first commission; if a fresh lead cannot rebuild the last verified state without the chat, fix the records before going on.

---

## Talking to the owner

- **Once something is agreed, do it.** Ask the owner for a decision, never for a command: what you can run or open yourself they don't paste.
- **One conversation** for the whole commission. Answer every question about progress from the records, by command.
- **Ask only what changes the action.** Too many questions teach people to approve without reading. A check-in is one card: the decision, the evidence, a recommendation, what continues meanwhile (`templates/COMMISSION-CARDS.md`).
- **A question with no clear recommendation** gets a cold second opinion from the other model family first, as `RULES.md` sets for autonomous runs.
- **The board page shows the commission** while it holds a board: how it goes in a few words, what needs the owner, the job in hand, and how each goal is going, with the budgets (`/f-board`).

---

## Your own scorecard

Per commission, against comparable work in the other modes: owner interventions and time spent correcting work; rework (reopened defects, repeated runs); time to a verified result and the gaps between runs; drift lines per compaction; jobs added and how many mapped to a goal; budget against measured progress; findings after a merge and reverts; finals passed beside finals attempted; and at least one example where the role added delay. The owner decides whether to keep using it.
