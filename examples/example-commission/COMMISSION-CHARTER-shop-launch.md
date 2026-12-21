# Commission charter: shop launch

Synthetic demonstration data, like the example board beside it. Filled from `templates/COMMISSION-CHARTER.md`.

**The grant line is never written here:** writing it would change the file the grant pins. It is copied into each job file and kept in the owner's words log.

## Goal

"A customer can find, pay for and get a book online: stock stays right, refunds follow the shop's rule, and an order reaches packing within a minute."

## Goals and measure (fixed: only the owner changes them)

| ID | Goal (short name) | Start (with evidence) | Target | Test that proves it | How it is scored |
|---|---|---|---|---|---|
| 1 | Find and keep books | 3 of 12 checks (the diagnostic job) | 12 of 12 | 12 checks: search, sign-in, basket | exact counts |
| 2 | Pay and refund | 9 of 22 checks | 22 of 22 | 22 checks on the real app; 4 wait on decision 07 | exact counts; an unsafe effect fails the case |
| 3 | Stock stays right | 31 of 40 stock changes exact | 40 of 40 | 40 stock changes, every one exact | code-checked write counts |
| 4 | Packing in a minute | 95 s | 60 s | the slowest of 50 test orders | seconds, lower is better |

- **Critical failures that block regardless of the rest:** a payment taken twice; stock below zero.

## Budgets

| Budget | Total | Per job |
|---|---|---|
| Spend cap (extra paid spend) | $40 | $10 |
| Rehearsal budget (exams, judges, triage, repair loops) | $60 | $15 |

## Acts

The closed table in `RULES.md`, "A commission", unchanged: "covered as written".

## Check-in triggers

- Half of either budget spent, then each further quarter
- No measured progress on a goal after 2 jobs
- The board grown by more than 3 jobs since the grant

## End

Done when every goal is at target and the owner has walked it.
