---
title: f-cubicloop
id: f-cubicloop
type: skill
status: confirmed
relates:
  - index
  - f-inspect
updated: 2026-09-25
---

# f-cubicloop

Slash: `/f-cubicloop`. Folder: `skills/f-cubicloop/SKILL.md`.

Run an open pull request through cubic's review, up to three rounds.

**On site:** On every pull request of a repo whose PR review bot is cubic, right after it opens and before you say "merge"; a fourth round is your word, "cubicloop". Then the pull request's description is checked, on every job.

The same loop as [[f-greploop]], for the other review bot. Each finding is checked, the builder makes the fixes, the tests run again every round, and the fixes are pushed with your permission. A round is clean when cubic's check on the commit succeeded and no open thread rated P0, P1 or P2 is left without a recorded outcome: rejected with evidence, routed to another job, or fixed at a named commit. It never resolves a thread and never asks cubic to write a fix.

**When to use it:** On every pull request, right after it opens, when the repo's review bot is cubic.

## Links

- used after [[f-inspect]]

## See also

- [[index]]
