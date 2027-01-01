# The crew

Three seats on every job, and one Superintendent for the whole board. Whoever builds never inspects.

- The crew Three seats on every job
- Builds it Pick one per job Master builder One strong model plans and builds.
- or Foreman + builder One plans and checks. A fast or cheap model builds.
- Checks it Inspectors Fresh reviewers, one from another model family. They find, never fix.
- Gives the word You One word, up front: go. Nothing merges without it.

## One for the whole board

The **Superintendent** is the one you talk to. You give it a goal, and it runs the jobs that get there, one after the other, in one chat. On every job with a builder it is the foreman as well: it makes the plan, writes the builder's orders and checks what comes back.

It doesn't write the code, except a small repair you ask it for. Whoever holds the plan has to be free to say no to the code.

## Three ways to build a job

| Who builds | When it fits | What to know |
|---|---|---|
| **A builder**, on exact orders | Most jobs. This is what happens when you don't choose | It can be a fast or a cheap model. Every order it finishes is read before the next one goes out |
| **A master builder**: one strong model plans the job and builds it | You want your strong model to build too, on any job. The Superintendent suggests it for a big one that hangs together, so cutting it up would do harm | You only choose it, and which AI. The Superintendent opens it in a session of its own, and closes that when the job is done. Nobody checks it order by order. The plan check and both inspections stay, and the Superintendent looks at the result before it's merged |
| **The Superintendent itself** | A small repair, and only when you ask | Never a new feature, a database change, permissions, money or messages to customers |

The Superintendent suggests one for each job, and you say. Without an answer from you, a builder does it.

## Why one inspector comes from another company

A second chat with the same model has the same blind spots. The first inspectors are fresh agents that know nothing of the job, but they may run on the same model as whoever built it. So the plan is read, and the finished job inspected once more, by a model from another company. When Claude is in charge, that is Codex, and without it nothing is merged.

On one job that last inspection had a single thing to say. It was a real race condition, and every review before it had missed it.

## What stays yours

- What the product must do, and how you'll know it does.
- The calls about the product, the money and your customers.
- The word that starts it. [Lesson 7](https://toppingout.dev/learn/commission.html) shows exactly what it covers.

## Who does what, in full

Press "Master builder" to see what changes, and what doesn't.

- Crew
- The foreman plans, writes each work order and checks every change. It never writes product code. The builder builds.
- Your yes
- You type go to the Superintendent’s plan. That is your yes at every mark, for every job on the board. A stop holds that line of work and asks you.
- On every job One plans and checks. One builds. Others inspect. You give the word.
- Builds it one crew or the other, your pick Foreman
- Plans, writes, reviews
- Does Plans each job and settles every design question
- Writes every work order
- Reviews every change, and checks the test runs on disk
- Runs the lens inspection and keeps the records
- Never Writes product code while the builder is building
- Out Work orders Exact tasks, each with its tests.
- Work order
- Report
- Builder
- Builds what is written
- Does Sets up its own copy of the code
- Writes the code and its tests, and commits
- Runs the checks and saves their results
- Fixes what the foreman accepts from each inspection
- Never Makes design decisions
- Pushes or merges on its own
- Out Commits, one per task A test that breaks stops the work.
- Checks it Inspectors
- Find, never fix
- Does Read the plan cold, before any code
- Read every change: up to nine fresh lens agents, one angle each
- Read it again from outside: a fresh session of another model family
- Never Fix what they find
- Decide what gets fixed
- Out Findings, never fixes Each one checked before it is accepted.
- Gives the word You
- Give the word
- You do Start the work with one word: go
- Answer the calls that are yours
- Try the result yourself at the end
- Never have to Choose between technical options
- Yes given go Your word only
- Your pick Pick who builds. It is about the model, not how hard the job is.
- Foreman and builder A fast or cheap model codes
- Use it when
- You want a very fast model, or a cheaper and less capable one, doing the coding
- Why
- A strong foreman plans, writes exact work orders and reviews every step, so the builder can't drift or make design calls
- The model
- A strong foreman; the builder on anything
- Master builder Your strong model plans and builds
- Use it when
- You want your strong model to build too: a frontier model can plan and build a job of any difficulty itself
- Why
- No handoffs and no work orders; every check stays the same
- The model
- One strong model doing both, in Claude Code, codex or agy
- The Superintendent suggests one for each job and asks you. Until you answer, a builder does it. By hand, your first job asks, and your answer holds until you say another.
- The same checks The plan check and the last inspection come from another model family.
- A foreman and builder job, seat by seat. The plan check and the independent inspection always go to a model family that is not the foreman’s.
- Plan Foreman every decision, before any code
- Plan check Other model families never the foreman’s own
- Build Builder work order by work order, test-first
- Lens inspection Up to 9 inspectors fresh agents, run by the foreman
- Independent inspection Another model family in a fresh session
- Greptile, CI on every PR
- Merge Yes given go The Superintendent does it, unless you kept the merge for yourself.
- plan-check findings go back to the plan
- every accepted fix goes back to the builder, as a test-first work order
- Greptile: three rounds, a fourth asks you
- What each of them does, step by step: One job, start to end →

## In one line

**It stops an agent from marking its own homework.**
