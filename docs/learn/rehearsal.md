# Rehearsal

Reviews check the code against the plan. A rehearsal checks what the product does, in the situations a user will meet, before it is merged.

## One feature, built twice

In our pilot project a feature passed every review there was. Then the owner tried it, and it failed.

- The first build
- A feature in the pilot
- Passed the plan check
- Passed the lens inspectors
- Passed the cross-family review
- Passed Greptile
- Then failed the owner’s live walk
- Built by rehearsal
- The same feature
- Built again, this time by rehearsal
- Two clean runs in a row on blind exams

The reviews weren't wrong. The code did match the plan. But nobody had asked the product to do its job, with the kind of sentences a real person types.

It works the other way round too. A plain reading of code from a rehearsal found a privacy leak that sixteen exam runs had never touched. So the rehearsal comes on top of the inspections, not in their place.

## One question decides it

**If this went live and failed, would we only find out by using it?**

For a button, the answer is no: a test can prove it. For anything where a model has to understand somebody, it's almost always yes. The plan of every job says which level it takes, and why.

- The deciding question If this went live and failed, would we only find out by using it? No: level 0. Yes: the level whose question fits. The plan records it, with the question that decided it.
- 0 · normal checks A deterministic check proves the whole requirement. The proof plan you already write, plus any required real-model, browser or cutover checks: it costs nothing extra, and it needs a reason.
- 1 · focused blind exam Plausible wording could hide a wrong reading, source or action: a blind exam on the product path, with neighbouring cases that need different behaviour.
- 2 · multi-turn rehearsal Approval, time, identity, interruption or other systems change what is allowed: multi-turn cases across the services, with recorded state changes, controlled failures and the required live checks.
- 3 · design experiment The architecture is still being chosen: a short, disposable experiment with a fixed starting point and scoring contract, then the chosen design is proved in the real app at level 1 or 2. Never release evidence.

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
