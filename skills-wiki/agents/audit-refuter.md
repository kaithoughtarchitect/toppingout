---
title: audit-refuter
id: agents/audit-refuter
type: agent
status: confirmed
relates:
  - index
  - f-audit
updated: 2026-09-25
---

# audit-refuter

Agent: `agents/audit-refuter.md`.

Try to disprove one audit finding: is it there, does it ship, can it be reached, does it do harm.

**On site:** Used by [[f-audit]], always from a different AI company than the one that raised the finding. A refutation needs a cited defence, or it counts as unverifiable.

**When to use it:** You don't call it yourself: `/f-audit` seats it on every serious finding and on a random sample of the rest.

## Links

- used by [[f-audit]]

## See also

- [[index]]
