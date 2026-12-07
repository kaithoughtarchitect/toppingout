# audit-refuter

Try to disprove one audit finding: is it there, does it ship, can it be reached, does it do harm.

Stage: Kit · Agents used only inside f-audit
Source: `agents/audit-refuter.md`

## On site

Used by f-audit, always from a different AI company than the one that raised the finding. A refutation needs a cited defence, or it counts as unverifiable.

## When to use it

You don't call it yourself: /f-audit seats it on every serious finding and on a random sample of the rest.

## Not for

Not a finder (audit-finder), not a reviewer of diffs (the lens-* agents), not for git.

## It's working if

- Each answer starts with a `VERDICT <id>:` line that says CONFIRMED, REFUTED or UNVERIFIABLE.
- It answers four questions, each with a file and a line it read: is it present, does it ship, can it be reached, is it harmful.
- A REFUTED verdict names its defence at a `file:line`: the guard, the unreachable path, or the dev-only use.
- A CONFIRMED verdict has four yes answers, each with its `file:line`, and one severity word.
- When it could not tell from the code, it says UNVERIFIABLE and what it would need.
- It wrote no file and ran no build, test or install.

## Common questions

### Do I call it directly?

No. `/f-audit` seats it on every finding rated HIGH or CRITICAL, every low-confidence one, every contradiction between finders, and a random sample of the rest.

### Why must it come from another model family?

A model tends to agree with findings from its own family. The dispatcher refuses a skeptic of the finder's family before anything runs. With only one family available, every finding is marked "single family: not independently checked".

### What does it see of the finding?

The claim, the place and how to check it. Not the finder's reasoning, its confidence or the foreman's rating, so that it reads the code for itself.

### What happens to a refutation with no evidence?

The checker turns it into UNVERIFIABLE. Saying there is probably a guard upstream is not a defence, and neither is a comment in the code that claims safety.

### Can it overrule the foreman?

No. On a HIGH or CRITICAL finding, the foreman reproduces each refutation from its cited defence. One it cannot reproduce, and any split between CRITICAL and HIGH, is listed as disputed for you to decide.

## Connections

- Used by: f-audit
