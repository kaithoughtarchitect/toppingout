---
title: f-audit
id: f-audit
type: skill
status: confirmed
relates:
  - index
  - agents/audit-finder
  - agents/audit-refuter
  - f-board
  - f-signoff
updated: 2026-09-25
---

# f-audit

Slash: `/f-audit`. Folder: `skills/f-audit/SKILL.md`.

Audit the whole codebase between two boards, and turn the findings you keep into their own board.

**On site:** Between boards, only when you pick it: a topping out offers it once 100 jobs have merged since the last audit, and "next head: audit" starts it in a fresh foreman session. Never in the middle of a board, never by itself.

It reads main at one pinned commit: the repo's own tools first, then finders from two AI companies, then a script that checks every cited file, line and quote is real, then a skeptic from the other company who tries to disprove each serious finding. What survives is rated against your threat model and written to a run record. You strike or add in one reply, and the kept findings become an audit board, one job per root cause. No reader can write, and a finder's suggested check runs only when it is on a short list of git reads.

**When to use it:** After a topping out says the audit is due and you say "next head: audit". Never in the middle of a board.

## Links

- uses [[agents/audit-finder]]
- uses [[agents/audit-refuter]]
- uses [[f-board]]
- used after [[f-signoff]]

## See also

- [[index]]
