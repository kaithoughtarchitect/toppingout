# Checks and proof

A finished job leaves its proof behind. Here is one from a real job, drawn as a certificate, and what each number on it means.

- The proof · one real job What the crew handed over
- Run on its own from ticket to merge. The project’s name and feature are left out.
- Merged
- 5 plan-check findings, 4 applied before building
- 18 fixes from lens inspectors, all accepted
- 0 findings from another model family’s review
- 848 tests passing (up from 831), none newly red
- 18/18 mutation probes caught
- 5/5 Greptile review score
- $1.34 at most in paid calls ($3 cap)
- ticket
- one feature, one branch, one PR
- build
- work orders written by the foreman, built test-first by the builder you chose
- merge
- merged tree identical to the reviewed tree
- On file acceptance ledger
- both inspections
- base-vs-head runs
- lessons saved as cards

## Read it from left to right

| On the certificate | What happened |
|---|---|
| **5** plan-check findings | Strangers read the plan before any code and found five things. Four led to a change. Every finding gets an answer: put right, or turned down with the reason |
| **18** fixes from the inspectors | The first inspection found 18 things. All 18 were real, and all were fixed |
| **0** from another company | Then the second inspection, by another company's model, found nothing more. A zero here means something because of the 18 before it |
| **848** tests, up from 831 | 17 more than before the job, and nothing that was green went red |
| **18 of 18** probes caught | 18 guards were broken on purpose, and a test noticed every time |
| **5 of 5** from Greptile | The review on GitHub |
| **1.34** dollars, at most | What it cost on top of the usual plans, under a limit of 3 |

## Before and after

"All tests pass" isn't the question. The question is: **is anything red now that was green before?**

So every test the job can affect runs on the old code and on the new. A test that's red only on the new code stops the job. One that was red already is written down as that, so nobody "fixes" it by accident and nobody hides behind it.

The whole suite runs once at the end, and once more on GitHub, on a machine nobody in the job controls. Where GitHub doesn't run all of it, it runs here before the job as well.

And a red test is never run again and again until it turns green. The reason has to be found.

## Break it on purpose

A green test can be green because it checks nothing. So for every guard in the code there's a **probe**: take the guard out, run the tests, put it back.

| The tests | It means |
|---|---|
| go red | Somebody notices when the guard is gone. The first error is read too, to see that it's about the guard |
| stay green | A test is missing. The job isn't done |

## The ledger

One table with every requirement, in the words of the ticket, and beside each its evidence: a command and what it printed, a commit, a test. Whoever reads it can run the same command.

No evidence, no pass. One requirement without a pass, and there's no merge. A requirement can't be made easier to get it through either: that takes your word.

Below the requirements stand a few other checks, such as a look at the changed page in a real browser, or a rehearsal. When your project has no tool for one of them yet, it's marked as **owed**, and the pull request says so.

## What this can't promise

Tests check what somebody thought of. Reviewers catch many mistakes, never all of them. And the certificate says that the job does what the ticket asked. Whether it feels right to use is another question, and [lesson 6](https://toppingout.dev/learn/rehearsal.html) is about that.

## In one line

**It stops "done" from being only a word.**
