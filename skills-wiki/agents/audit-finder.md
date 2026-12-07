---
title: audit-finder
id: agents/audit-finder
type: agent
status: confirmed
relates:
  - index
  - f-audit
updated: 2026-09-25
---

# audit-finder

Agent: `agents/audit-finder.md`.

Read one part of the codebase and report what is wrong, with the file, the line and the code quoted.

**On site:** Used by [[f-audit]], one finder per component, from two AI companies. It finds and never rates: the foreman sets the severity after the finding has been checked.

**When to use it:** You don't call it yourself: `/f-audit` seats one per part of the codebase.

## Links

- used by [[f-audit]]

## See also

- [[index]]
