# J<N>: <the lens inspection (f-inspect) | the independent inspection (xreview) | Greptile round <n> (f-greploop, on the open PR) | Cubic round <n> (f-cubicloop, on the open PR)>: adjudication

**File:** `<day folder>/JOB-<N>-LENS-ADJUDICATION.md` (the lens inspection), `JOB-<N>-XREVIEW-ADJUDICATION.md` (the independent inspection) or, for the PR review bot, `JOB-<N>-GREPTILE-<n>-ADJUDICATION.md` (Greptile round n) or `JOB-<N>-CUBIC-<n>-ADJUDICATION.md` (cubic round n); a fix review is `JOB-<N>-FIX-REVIEW-<k>.md` with the same result line. These names exactly (`skills/f-board/progress.mjs` finds them by name).

**result:** <pass | fail> · **head:** `<the full head sha once this round's accepted fixes are in and reviewed>`

(That line is filled when the round closes, on one line. `pass`: every claim has its verdict, and every accepted fix is made, proved and reviewed; for a Greptile round, this is the loop's exit: 5/5, or only routed findings left open, or the owner's word after round 3, quoted under it; for a cubic round, the loop's exit too: a clean round (every blocking thread rejected, routed or fixed at a named commit; `skills/f-cubicloop`, "When a round is clean"), or the owner's word after round 3, quoted under it. `fail`: the round can't close, for example a finding needs a locked decision changed, with the reason. While repairs are still out, leave it unfilled: the round counts as open. A round with no findings is still this file: the heading, the round line and the result line.)

**Round:** <who reviewed what: the range `base..head`, the reviewer's independence (a separate session with no prior contact / fresh lens agents in the foreman's session)>. **Status:** <the lens inspection: not independent of the foreman | Greptile or cubic: an outside reader of the PR, reads code only, runs nothing | the independent inspection: independent, reviewer's Independence section says <...>>. For the independent inspection, `/adjudicate` produces this.
**Adjudicated by:** the foreman, claim by claim. **Every claim reproduced before judgement.** For a "missing test" or "unpinned guard" claim, first name the input that **only this line** refuses: if the same reset or check repeats elsewhere unconditionally, no test can pin this one alone, so the claim is rejected with that evidence (a probe would stay GREEN and cost a stop).

| ID | Claim | Reproduction (command and its output, or the new failing test) | Verdict |
|---|---|---|---|
| C1 | <the claim, in one sentence> | <at `<sha>` -> exact output> | **ACCEPT, fixed as the reviewer specified** / **ACCEPT, fixed in this job (work order <m>)** / **PARTIAL: <which part>** / **REJECT: <reason, with evidence>** (a cubic round: a false positive only, and the thread replied with the evidence) / **FIXED at `<sha>`: <the test that proves it>; thread replied** (cubic rounds only: a finding accepted in an earlier round whose thread is still open at the head that holds its repair) / **ROUTED to <board id>: outside the ticket (act 8), not a security or concurrency defect in this diff; thread replied** (review bot rounds only) |

"Ship with follow-ups" verdicts are rewritten: every accepted item is fixed in this job; there are no follow-ups. A ROUTED finding (review bot rounds only, `skills/f-greploop` or `skills/f-cubicloop`, step 5) is not a follow-up: its fix lies outside this ticket's files and is recorded on the board.

**The fixes:** <for each accepted claim: the commit, the regression test, the probe added>.

**Reviewer acknowledgment** (security or concurrency repairs, and converged-case fixes, `METHOD.md` §9): the changed-since-review diff `<reviewed sha>..<final sha>` sent back to the same reviewer; its answer: <ACK at `<final sha>` | objections> | not needed: <why>.
**Proved in both states:** the regression test fails at `<before>` and passes at `<after>`; the probe BITES.
**Existing tests run BEFORE the commit:** <which suites, results, FAILED/ERROR identical to the work order's BEFORE run>.
**Review status of each repair:** <reviewer-specified, implemented as specified, proved in both states | reviewed in <file>>.
**The reviewer's "keep" list and unknowns:** <noted; anything the reviewer did not run, and who ran it instead>.
