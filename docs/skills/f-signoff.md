# f-signoff

Close a merged job: check every requirement passed, save the lessons, file the job away.

Command: `/f-signoff` (old name `/f-close`)

Stage: Merge, close and Logbook · Close · step 11 of 11 in the order of works (Close)
Source: `skills/f-signoff/SKILL.md`

## On site

After the merge: closes the job only when every requirement has passed, with nothing put off for later. Then come the dev report, the choice of the next job, the board update and the handover, in that order. At the board's head it tops the project out instead: a topping out report, the frozen board, and candidate next heads for you to pick from.

## Say it

- "close this job"
- "we're done, wrap it up"

## When to use it

Right after a job's pull request is merged and the merge is confirmed.

## Not for

Committing or pushing (the owner's word).

## It's working if

- On a build job that isn't merged, it refuses and points to the PR instead.
- Every requirement and verification row of the acceptance ledger is PASS. One that isn't stops the close: there is no "close anyway". A rehearsal row may read owed, listed for you.
- It shows a drift audit, planned but not built against built but not planned. An empty table is the normal result.
- The job file has moved to `foreman/completed-jobs/<YYYY-MM>/` and is gone from `foreman/jobs/`.
- The last line reads `F-SIGNOFF: SIGNED OFF <archive path>`, followed by the end-game checklist.
- It staged, committed and pushed nothing, and the blueprint is untouched.
- When the end game is done, its last message ends with the card **🚧 YOUR CALL · how does job <N> run?**: with you, an autonomous run, a night shift or a commission, ★ on the recommended one, each with its line to paste. After a topping out there is no card, and none under a commission (below).
- A plan with a Rehearsal section but no level is refused before anything else (`HALTED rehearsal level missing`); an older plan without the section is noted, not refused.
- Under a commission there is no card: the Superintendent decides the next job, and at the board's head it never tops out; the commission's close follows instead.

## How every close ends

The close report ends with this checklist, exactly as the skill prints it, so the next steps are read, not remembered.

```
END-GAME OWED for job <NN> (foreman/ENDGAME-PENDING.md; in lane mode foreman/ENDGAME-PENDING-<X>.md), in this order:
1. dev report            -> endgame.mjs tick dev-report --file <path>
   (lane mode, before the decision: render_board.py BOARD.json reserve <next job> --run J<next> --lane <X>, through snippets/board_push.sh;
    every board event below goes through board_push.sh; after merging <remote>/<main> into the records branch,
    python foreman/logbook/rebuild_index.py && python foreman/logbook/rebuild_index.py --check rebuilds
    the Logbook index and links from the cards (it refuses on a summary the two sides wrote differently); the records push refreshes
    main's copy of BOARD.json and the board page from foreman-lanes first)
2. next-ticket decision  -> endgame.mjs tick next-ticket-decision --file <path>
   then the owner confirms (or, under a /goal, the foreman records the goal): the file's
   "Owner confirmed:" line must be filled before step 2b
2b. ground investigation -> endgame.mjs tick ground-investigation --file <day folder>/JOB-<next>-GROUND-INVESTIGATION.md
   (METHOD.md §10 step 7b: four read-only research agents, one per angle, plus the profile's framework check;
   the handover and the opener point to it)
3. board close event     -> endgame.mjs tick board --file <project>/BOARD.json   (every project has one; none yet: render_board.py … init)
4. shift handover + opener -> endgame.mjs tick handover --file <handover> --opener foreman/handovers/OPENER-JOB-<next>.txt, then endgame.mjs clear
   (the opener's Crew: line is this job's crew with its source, the owner's crew word quoted and the job it was said in, unless the owner named another for the next job; no owner's word on record: foreman and builder: METHOD.md, "The crew carries over")
   (the session brief's "Last key's mistakes" is filled from this job's dev report: the KEY-WRONG items of its own site walk's outside grade, so the new key doesn't repeat them)
   (then the **Topping Out version**, read-only: `node <package>/skills/f-setup/install.mjs --repo <repo> --pkg <package> --check`, the package as `/f-setup` finds it; `UPDATE AVAILABLE` goes on the card's ⬆️ line with the first one to three headlines of the changelog lines it prints, and under a goal into the final status block's `owed:` line as `/f-setup before the next job (Topping Out update: <headline>)`; never applied here, since an upgrade commits method files on the owner's word)
   (then the **audit count**, read-only: `node <skills>/f-audit/audit-due.mjs --records <records repo> --repo <target repo> --threshold <the profile's "Audit every", 100 when the row is missing> --main <remote>/<main>`, in lane mode after `snippets/board_pull.sh`; when it prints `AUDIT OVERDUE <n> jobs` (one and a half times the threshold: 150 at the default), the card gains its 🔎 line; an error is reported as `Audit: not checked: <why>`, never read as "not due"; the audit itself is only ever offered at a topping out)
   (then the **speed line**: when the dev report's "Test time" row carries a `TEST TIME:` line from `run_times.py --suggest`, the card gains its ⏱️ line. Offered here only, between jobs, never in the middle of one. A no is recorded at once, in the owner's words, in the profile's "Burst" row with the date and the whole suite's minutes, so it isn't asked again until the suite takes twice as long)
   (then give the owner the opener's path and the **"how does the next job run" card** below, as the last thing on screen)
5. records push         -> names check over everything staged (names-check.mjs --staged, METHOD.md §10 step 9; a hit is rewritten first), merge <remote>/<main> into
                           the records branch (never a rebase), check only records differ, push; then check CI on main
                           (gh run list -R <target repo> -b <main> -L 1): red is reported, never called green

TOPPING OUT (the decision says "Topping out: yes": every job merged or resolved, or the owner's words; METHOD.md §11b; never under a commission, see below):
    first the board events (not locked): an in-progress build job: close <job> --pr ... --merge <M> [--no-next --reason "topping out"];
    a decision job: decided <job> --note "<the owner's decision>"; already merged or resolved: nothing; then
    render_board.py <project>/BOARD.json topout --report <day folder>/TOPPING-OUT-REPORT.md [--quote "<the owner's words>"]
2b. topping out report  -> write it from the topped-out board's check output, then
                           endgame.mjs tick ground-investigation --file <day folder>/TOPPING-OUT-REPORT.md
3.  board               -> endgame.mjs tick board --file <project>/BOARD.json   (must be topped out)
4.  next heads          -> first run audit-due.mjs (as in step 4 above) and paste its "Audit: ..." line into NEXT-HEADS.md's fixed Audit: line
                           ("Audit: not checked: <why>" when it stops on an error); when it says due, add the extra row
                           "Run the audit (<n> jobs since the last one)", shape "audit (/f-audit, then its own board)", not one of the 3 to 5;
                           then endgame.mjs tick handover --file <day folder>/NEXT-HEADS.md (no opener; refused while the Audit: line is unfilled), then endgame.mjs clear
    (when the audit is due, say so with the heads: "The audit is due (<n> jobs since <date>). To run it, say: next head: audit". It is offered, never started: the audit runs only on that pick, in a fresh foreman session, /f-audit)
    (then tell the owner the project topped out, and give the candidate heads, the evidence's pick first, with how each starts; then the same ⬆️ Topping Out line as the next-job card, from the same read-only check, since a new head is the best moment to upgrade; and the crew line: the crew the owner last chose, quoted; the next board's first job asks the staffing question again, naming it)
```

## Common questions

### Can I close a job that isn't quite finished?

No. Finish it, or record your own scope decision in the acceptance ledger. A job that can't finish is halted on the board, not closed.

### What if the close is interrupted halfway?

Each stage is recorded in the job file with the hash of what it wrote. A retry resumes from the first unfinished stage and never repeats a completed write. If a file doesn't match its recorded hash, it stops and reports every stage's state.

### Does it commit or push?

No. File moves are plain moves; you commit them when you choose.

### Why doesn't it retire the blueprint?

A job builds one ticket of a project. The blueprint is archived only after its board tops out, and only on your word. If you top out with jobs carried over, the carried work lives on in the topping out report.

### What comes after it?

The dev report, then the next-ticket decision, which you confirm. Then the board's close event, and the shift handover with the next session's opener beside it (`foreman/handovers/OPENER-JOB-<N>.txt`, which you get to paste). Nothing new starts until those are done; then the records are pushed.

### What happens at the board's head?

The last job closes with no next job, the board tops out (`topout`), and in place of the handover you get a topping out report and three to five candidate next heads. There is no opener: you pick the next head when you're ready.

### It used to be called something else?

Yes: `/f-close` still works.

## Connections

- Leads to: f-audit, f-board, f-commission, f-night-shift
- Uses: spec-validator-fixer
- Used by: f-setup
