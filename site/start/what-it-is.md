---
title: What it is
lede: Topping Out runs AI coding agents the way a building site runs its crew. You say what the product must do. A Superintendent runs the jobs that get it there, others check every one, and nothing is merged without proof.
find: overview, introduction, about, meaning
sign: blue | Site rule | Hard hats on. We start at the ground floor.
---

## In one minute

One coding agent does well on one task. A product is many tasks over many weeks, and that is where an agent on its own goes wrong: it forgets, it drifts, and it marks its own homework. [Lesson 1](../learn/drift.md) shows how.

So the work is split up, as on a building site:

```crew
You: You say what the product must do, and make the calls that are yours.
Superintendent: The one you talk to: a bot in [Orca](https://orca.dev). It runs your whole board, the list of jobs that gets you to one goal.
Builder: Writes the code, one job at a time. You pick the model, and it can be a fast or cheap one.
Inspectors: Read every plan and every change, one of them on another company's model. They find problems and never fix them.
```

What they decide and learn is written in files, in your own repository. The next job starts from those files, not from a chat that has grown old.

On a building site, *topping out* is the day the last beam goes on. Here it's the day every job on your board is done.

## What you do, and what it does

| You | The Superintendent |
|---|---|
| say what you want done, in its chat in Orca | reads your project, cuts your wish into jobs, asks what only you can know and shows you a plan |
| read the plan and type `go` | runs each job in full: plan, plan check, build, inspection, pull request, merge |
| answer when it asks | stops for the calls that are yours, such as a product decision, a security finding or money, and when two repairs didn't fix something |
| try the result | hands you the goal on the real product, with a record of every job |

## What you get back

For every job that builds something, one merged pull request and one record: what was asked, what was built, what was tested and what was found. Two inspectors have read it, or one if the job was small. Each claim in the record points at a command, a commit or a test, so you can check it. [Lesson 5](../learn/proof.md) goes through the record of one real job.

## When it fits

| It fits | It doesn't |
|---|---|
| Work that takes several jobs, toward a goal you can measure | A quick script or a small fix. Just ask your agent |
| A project with its repository on GitHub | A folder without git |
| You want proof you can check | You want a guarantee. Reviewers catch many mistakes, never all of them |

## Where to go next

- [Your first board with the bot](first-board.md): from nothing to a Superintendent at work on your project.
- [Learn, in eight lessons](../learn/drift.md): how it works, and why each part is there.
- [Questions](questions.md): is it slow, what does it cost, am I locked in?
