# What it remembers

Chats forget, so nothing important lives in one. Follow a lesson from the job that learned it to the job that uses it.

Press "Follow one lesson", or any part of the drawing with an outline.

- Click any outlined part to see inside Tap any part · swipe for more
- in 7 steps, from the job that learns it to a firm rule or tap any part of the drawing to see what it keeps and who reads it
- Lasts: the job 1 / 12
- J12, being built
- the job file The plan, the decisions and the work orders, kept current as the job runs.
- Written by
- The foreman (or the master builder), all through the job.
- Read by
- /f-signoff , to write the cards and the handover.
- Lasts: one session 2 / 12
- The handover
- foreman/handovers/ Where the job ended, what is owed, and a short quiz.
- Written by
- /f-signoff , every job.
- Read by
- The next foreman, which answers the quiz cold.
- Lasts: one session 3 / 12
- The next opener
- foreman/handovers/OPENER-JOB-<N>.txt Six lines that start the next job.
- Written by
- /f-signoff , every job.
- Read by
- A fresh session: you paste it, or the night shift does.
- Lasts: the project 4 / 12
- The board
- foreman/projects/<slug>/BOARD.json Every job's state, and which job comes next.
- Written by
- /f-board , one event at a time.
- Read by
- You, on board.html ; each close, to pick the next job.
- How a card is made 5 / 12
- From lesson to card
- skills/f-card/ and /f-signoff step 3.2 A lesson is found and checked for a twin. /f-card shows it to you before filing; at a close, /f-signoff files the job's cards itself.
- Who
- /f-card any time; /f-signoff at the close.
- Never
- Filed without its evidence.
- 1 Mine The job's key discoveries, its work-order reviews, its inspections and the dev report's learnings. Or one lesson, mid-job.
- 2 Type it INSIGHT for a gotcha or principle, METHOD for a repeatable procedure, BUILD for a record of what was built. Each has its template.
- 3 Check for a twin Search the Logbook for the same lesson. Over 80% overlap: the evidence goes on the old card instead.
- 4 Score it Every section filled, the evidence, a concrete example. Confidence from evidence: one instance 75%, two or more 85%, measured 95%. Under 75 of 100, it goes back.
- 5 Show you The whole card as a preview. Nothing is written until you say yes.
- 6 File it The card file, a row in the index, its links, and the counts recounted from the files.
- Lasts: the project 6 / 12
- The Logbook
- foreman/logbook/ Every lasting lesson as a card, with its evidence. Each job checks the cards it loads against the repo, unless that was done in the last seven days.
- Written by
- /f-card any time; /f-signoff at the close.
- Read by
- /f-shift at every job start; /f-search any time.
- logbook_index.md every live card: its type, summary, impact and cluster logbook_links.md the typed links between them
- Past 250 cards, /f-archive keeps the best-linked and most recent cards live, so the faded ones go first. An example, not a real Logbook.
- A Logbook tool 7 / 12
- /f-search
- skills/f-search/ Finds the cards on a topic.
- When
- Any time.
- Note
- Current cards only. For older ones: /f-archive-search .
- A Logbook tool 8 / 12
- /f-context
- skills/f-context/ A cold read of a repo, with its matching cards.
- When
- New to a repo, or before re-planning.
- Note
- /f-shift already does this for each job.
- A Logbook tool 9 / 12
- /f-catchup
- skills/f-catchup/ Writes cards for past jobs that never got any.
- When
- By itself at every close, up to three past jobs; by hand to seed many.
- Note
- By hand: waits for your yes.
- A Logbook tool 10 / 12
- /f-dream
- skills/f-dream/ Merges repeated lessons, spots repeat mistakes and updates stale cards.
- When
- By itself every 10th close, or the number you set; by hand any time.
- Note
- Only safe changes by itself, never a critical card. Retiring a stale card is yours to say.
- Lasts: for good 11 / 12
- The foundations
- AGENTS.md or CLAUDE.md, and RULES.md Lessons that keep coming back, made firm rules.
- Written by
- /f-distill , with your approval: a preview waits for you every 10th close.
- Read by
- Every session, before any work.
- Lasts: for good, out of the way 12 / 12
- The archive
- foreman/logbook/archived/ Old cards moved aside, with an index to find them.
- Written by
- /f-archive , by itself past 250 cards.
- Read by
- /f-archive-search , when a search finds nothing.
- Follow one lesson

## Four places

| Where | What is in it | Who reads it |
|---|---|---|
| **The board** | Which jobs are done, which one is running, what waits for you | Every job, and you |
| **The job's folder** | What was asked, built, tested and found | Whoever wants the proof |
| **The handover** | What the next job has to know, each fact with its file and line | The next job, before it starts |
| **The Logbook** | Lessons that are worth more than one job, one card each | Every job that touches the same part |

All of them are plain files in your repository. You can open them, and so can any agent.

## When the chat is squeezed

The Superintendent stays in one chat for a whole board. That chat will be squeezed, more than once: its older part is replaced by a summary. It was built with that in mind.

1. **Your words are kept.** From your go on, a hook, a small script that runs by itself, writes down each message the moment you send it. Only what looks like a key is blacked out. They don't depend on the agent remembering. What you agreed before the go is in the charter.
2. **After each piece of work it writes one line:** what's done, what the proof is, what comes next.
3. **After a squeeze, a hook puts them back in front of it:** your go, the goal and the last line. The Orca bot also gets your project's rules back, and the name of the next step with the skill that does it.
4. **It treats the summary as a rumour.** It checks the plan, the repository and your words again, looks for a message that's missing, and writes down what doesn't match as drift.

So a squeeze can cost it the work since the last line. What you told it is on file.

## Before each order

An agent can have the right file and not read it. So before each order to the builder it has to read the job's record and the charter again. A hook watches for that, and holds an order that goes out without it.

## Lessons get old

A lesson was true on the day it was written. Then the code moves on.

| When | What happens to it |
|---|---|
| A job starts | The cards for its part of the project are looked up and checked against the code. If one no longer holds, the job follows the code. A card that was checked in the last week isn't checked again |
| Every tenth job, unless you set another number | The Logbook is tidied: doubles are joined, and an old card is brought up to date when there's evidence for it. Taking one out is yours to say |
| Past 250 cards | The older ones move to the archive, where they can still be found |
| A card proves itself | It's suggested as a rule for the whole project. It becomes one only when you say so |

> [!NOTE]
> Hooks are a guard rail, not a wall. A read proves that the text was in front of the agent, not that it was weighed. That's one more reason why somebody else inspects.

## In one line

**It stops the same mistake from being made twice.**
