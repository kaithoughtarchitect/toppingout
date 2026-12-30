---
title: Rehearsal
line: Trying the product the way a user will, before the merge.
lede: Reviews check the code against the plan. A rehearsal checks what the product does, in the situations a user will meet, before it is merged.
find: exam, eval, blind, test, behaviour, ai feature, user test, level
sign: blue | Site rule | Fire drill at three. Don't tell the builder.
---

## One feature, built twice

In our pilot project a feature passed every review there was. Then the owner tried it, and it failed.

<!-- part: built-twice -->

The reviews weren't wrong. The code did match the plan. But nobody had asked the product to do its job, with the kind of sentences a real person types.

It works the other way round too. A plain reading of code from a rehearsal found a privacy leak that sixteen exam runs had never touched. So the rehearsal comes on top of the inspections, not in their place.

## One question decides it

**If this went live and failed, would we only find out by using it?**

For a button, the answer is no: a test can prove it. For anything where a model has to understand somebody, it's almost always yes. The plan of every job says which level it takes, and why.

<!-- part: levels -->

A button, a style or a small repair is level 0. That costs nothing extra, but it needs a reason: a test proves the whole requirement. And a job never drops a level quietly. That takes your word.

## How a blind exam works

| Step | What happens | Why |
|---|---|---|
| A made-up business | A model from another company writes one, with traps in it, and seals the answers | Whoever builds never sees the answers, so it can't build for them |
| The real product | It runs against that business, with the real model behind it | Pretend parts hide real mistakes |
| A judge | A model from a third company marks it. What was written and sent is counted in the database, not taken from the product's own report | "I've sent it" isn't proof that it was sent |
| Twice in a row | It has to be clean two times, with nothing changed in between | A mistake that comes once in twenty tries slips through one run easily |
| One last exam | Then one more, run once, that nobody on the job has seen | The others were used to find mistakes, so by now the code has been repaired to pass them |

That is for code you keep. Sometimes the question is another one: could somebody else build it again from the instructions? Then every run starts from nothing, and each gets a different exam.

A good exam has pairs: one case where the answer must change, and its neighbour where it must not. And refusing when there was no need counts as a mistake, too.

## Three marks, never averaged

| Mark | The question |
|---|---|
| **The talk** | Did it ask only what mattered, and tell the truth about where things stand? |
| **The effect** | What was really written, sent or paid? |
| **The feel** | Was it natural and useful to the person it's for? |

The right sentence with the wrong change in the database is a failure. A good mark elsewhere doesn't make up for it.

> [!NOTE]
> Topping Out brings the method and the forms. It doesn't bring an exam: each project builds its own, usually as its first job. Until then the job's record says that the exam is owed. This part has been used on four rehearsals, and how much it helps hasn't been measured.

## In one line

**It stops you from being the first one to try it.**
