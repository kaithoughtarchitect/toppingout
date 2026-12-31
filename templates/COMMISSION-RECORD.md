# Commission record: <title>

Saved as `foreman/commissions/<slug>/COMMISSION-RECORD-<slug>.md`, started by the Superintendent at the first hour. Appended, never rewritten. Board status lives on the board, and the figures (goals, budgets, merges) in `COMMISSION.json`, written by `commission.py`: this file is the narrative beside them.

## Charter

`<path to the charter>` · granted <date> · board(s) <list>

The grant line, word for word:

```text
/goal commission: <charter path> @ <commit>, until done or stopped
```

## Unit lines before a job file exists

The first hour, and each job's site walk and plan before work order 1 creates the job file. Once it exists, unit lines go there. The order guard reads whichever file holds the latest one.

```text
UNIT <time: ISO 8601 with its zone> | commit <sha> | changed: <what, why> | next: <the next unit>
```

## The owner's words

Not here: the owner's-words hook writes them to `foreman/commissions/<slug>/OWNER-WORDS.md`, one line per message, `- <ISO time> [typed|voice] <the words>`. Only when the hooks aren't running does the Superintendent write that line itself, the same turn.

## Job closes (one line each)

```text
<date> J<n> closed · mode <mode> · goals: <goal: before → after, evidence> · verdicts: interaction <…> effect <…> experience <…> · level <0-3> · spend <used>/<cap> · jobs added <n> (<why>) · merged <sha, or "held: <why>">
```

## Jobs added or split

```text
<date> added J<n>: <title> · serves: <goal and the gap it closes> · because: <evidence> · est: <size>
<date> split J<n> into J<a>, J<b> · every acceptance line carried word for word
```

## Check-ins

```text
<date> asked: <the decision> · trigger: <which> · recommendation: <…> · answer: "<owner's words>" · continued meanwhile: <what>
```

## For the next commission

What is put off or turns up, and no goal here covers: a line each, when it comes up. At the end the proposal is made from it (`Superintendent-Playbook.md`, "The next commission"). The next commission's record starts with what that one doesn't take up.

```text
<date> <what> · from: <the goal, job or finding, with its file; or "<the owner's words>"> · why not now: <…>
```

## Drift

```text
<date> drift: <field> · summary said <…> · records say <…> · source <file:line or command> · corrected <how>
```

## Compactions and restarts

```text
<date> compaction <planned|automatic> · recovery ran <yes|no> · drift lines <n>
<date> planned restart · reason <model switch | two drift findings | board close> · new session's recovery report matched <yes|no: what differed>
```

## Lessons

```text
<date> <what happened, with actual times and outcomes> · try next: <…> · how to tell: <…>
```
