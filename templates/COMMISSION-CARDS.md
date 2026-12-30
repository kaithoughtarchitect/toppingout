# Commission cards: talking to the owner

Ask only what changes the action. Too many questions teach people to approve without reading.

## Update (at a job close, or when the owner asks)

```text
Delivered        [what changed in the real product]
Goals            [each goal touched: before → now, with evidence]
Verified         [what ran, where it ran, what it proved]
Still open       [which risk or decision remains, and why it matters]
Budgets          [spend cap and rehearsal budget: used plus booked, of each]
Recommendation   [one next action and its reason]
Your word needed [only the reserved act or check-in, or none]
```

## Check-in card (one per decision)

```text
🚧 YOUR CALL · <the decision, in one line>
Trigger          [which check-in trigger, from the charter or the Superintendent Playbook's check-in triggers]
Evidence         [what was found, with paths]
Options          [only the real ones, each with its consequence]
Recommendation   [one, with its reason; or "none: second opinion from the other family attached"]
Meanwhile        [the granted work that continues, and what is on hold]
```

## Who-builds card (when another way of building looks better than the one set)

```text
🏗️ WHO BUILDS J<n> · <the job, in one line>
Set now          [the way the owner chose for it, with their words, or "a builder: nothing chosen yet"]
Suggestion       [a builder | a master builder | the Superintendent itself, and which AI, with the reason]
It skips         [only for "the Superintendent itself": the separate builder, so nobody who runs the job reads the code with fresh eyes]
Meanwhile        [the way set now holds until you answer]
```

## Held-merge card (only when a job is held before its merge)

The Superintendent merges each job itself. It holds one for the owner only when a finding would be left for later, or a stop applies.

```text
🚧 YOUR CALL · J<n> is held before its merge: PR <#>
Proof            [gates, rehearsal verdicts, inspections, Greptile score, at head <sha>]
Findings         [each finding it would leave for later, one per line, with its reason; the owner accepts or sends back each one, then it merges]
Jobs added       [since the last merge, with the gap each closes, or none]
Goals            [each goal touched: before → now]
Budgets          [spend cap and rehearsal budget: used plus booked]
Next             [the next-ticket recommendation, prepared read-only]
If you're here   [paste into its session to free its memory: /compact <keep the commission core and J<n+1>; drop J<n>'s detail>]
```

Every answer the owner types is logged by the prompt hook (the Superintendent Playbook, "Continuity"), with its time and source.
