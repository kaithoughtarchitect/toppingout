---
title: spec-validator-fixer
id: agents/spec-validator-fixer
type: agent
status: confirmed
relates:
  - index
  - f-signoff
updated: 2026-09-25
---

# spec-validator-fixer

Agent: `agents/spec-validator-fixer.md`.

Correct statements in a plan that are provably wrong.

**On site:** Used at close: [[f-signoff]] hands it the job file to correct anything the record says that the code doesn't.

**When to use it:** In `/f-blueprint`'s accuracy pass, and at close when the job file needs more than a line or two corrected.

## Links

- used by [[f-signoff]]

## See also

- [[index]]
