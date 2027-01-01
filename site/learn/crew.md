---
title: The crew
line: Who plans, who builds, who inspects, and what's yours.
lede: Three seats on every job, and one Superintendent for the whole board. Whoever builds never inspects.
find: role, foreman, builder, master builder, inspector, team, superintendent, hat
sign: blue | Site rule | One hat per head. Nobody builds and inspects.
---

<!-- part: seats -->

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
- The word that starts it. [Lesson 7](commission.md) shows exactly what it covers.

## Who does what, in full

Press "Master builder" to see what changes, and what doesn't.

<!-- part: crews -->

## In one line

**It stops an agent from marking its own homework.**
