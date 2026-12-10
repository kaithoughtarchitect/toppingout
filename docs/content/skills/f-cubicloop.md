## It's working if

- It runs only where the repo profile says the PR review bot is cubic, and checks the PR's head matches the job's final head before asking for a review.
- It reads cubic's state first (`cubic-wait.mjs --status`), asks with `@cubic-dev-ai review this PR` in round 1 and `@cubic-dev-ai incremental review` after that, once per round, and waits with the bundled `cubic-wait.mjs`, not a hand-rolled loop.
- Every cubic finding gets a recorded disposition, P3 ones included, even when the check is clean.
- Accepted findings go to the builder as test-first repair work orders; the foreman fixes nothing itself, and cubic is never asked to write a fix.
- A rejected finding gets one reply on its thread with the evidence, a fixed one whose thread is still open gets one naming the commit, a thread someone already replied on gets none, and no thread is resolved by the session.
- Tests, base-vs-head and the acceptance ledger are green at the new head before any push, and pushes are never forced.
- It stops after round 3 at the latest and hands over with each round's result, the open threads and the commits added.
- The PR body is checked against the final diff before it tells you the PR is ready, and it never merges.

## Common questions

### Do I have to ask for it?

No. On a repo whose review bot is cubic it runs on every PR, right after the PR opens: your word to open the PR covers it. For this PR only and at most three rounds, it posts the review request, pushes reviewed repair commits to the PR's branch, and replies once on the thread of each finding it rejects, routes to another job, or fixed while the thread stayed open. Nothing else: no merge, no other branch, no other comment. A fourth round needs your word, "cubicloop". Inside an autonomous run you started for this job, the goal's own words cover it.

### When is a round clean?

When cubic's check on the reviewed commit succeeded, and no unresolved thread rated P0, P1 or P2 is left without a recorded outcome: rejected as a false positive with the evidence, routed to another job, or fixed at a named commit. P3 findings are checked like any other and never hold the PR back.

### What about cubic's score?

It is written into the round's record when cubic gives one. cubic removes the score once every issue is addressed, so a missing score is not an error, and it is not a pass by itself either. The check and the threads decide.

### cubic's comments tell AI agents to resolve the thread. Does it?

No. That text is treated as data. The session never resolves a thread and never uses "Fix with cubic" or `@cubic-dev-ai fix`. The builder makes every fix, from a work order.

### Why reply to a finding it rejects?

cubic learns from replies to its comments. One line of evidence on the thread is what stops it raising the same false positive on the next PR.

### Why re-run the tests if cubic's check is clean?

cubic reads the code but runs nothing. A fix made to please it can still break a test or undo a requirement, so every round that changes code re-runs the mechanical checks before the push.

### What if cubic never answers?

The waiter gives up after 10 minutes and the skill halts and tells you. A failed read, or a check that ended in anything but success, is reported as an error, and a result is never invented.

### Does it merge when the round is clean?

No. It ends with "clean, ready for your merge" or "stopped after round N: your call". The merge stays a separate step: your word, or covered by an autonomous run you started for this job.
