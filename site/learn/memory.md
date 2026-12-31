---
title: What it remembers
line: Where decisions are kept, for the next job to find.
lede: Chats forget, so nothing important lives in one. Follow a lesson from the job that learned it to the job that uses it.
find: logbook, handover, compaction, context, card, lesson, archive, dream, recovery, drift, session
sign: green | Site record | Lessons forgotten on this site {000}
---

Press "Follow one lesson", or any part of the drawing with an outline.

<!-- part: memory -->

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
