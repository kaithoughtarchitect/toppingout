# The status block

(Not the bundled `f-status` skill: that's a longer catch-up summary for the owner. This block is the fixed 5-line footer.)

Every reply from the foreman ends with this. It is how the owner finds their place after a break.

```
f-status
where: <J-number and board number (e.g. J21, board 01 on the <board slug> board; in lane mode the lane too: J21, Lane B), the progress line as `progress.mjs` printed it, with its "as of" time (build: task 5 of 8 (+1 repair) · 47% as of 14:02 (verified 4, recorded 2)), ticket, which stage (work order m running / gate 1 / PR open ...)>
done:  <what this reply did>
state: <branch commits, pushed or not, captures, anything uncommitted>
owed:  <every decision or word the owner owes, and every pending act that needs the owner's word>
next:  <the next 2-3 steps, arrows between them>
```

Rules:
- `owed` never drops an item until it's done or the owner says drop it.
- `state` is measured (git, files), not remembered.
- Keep it to the heading plus five lines.
- **The progress figure in `where:` is quoted, never estimated.** While a build job runs, `where:` carries the first line that `node <skills>/f-board/progress.mjs J<N> --root <records repo>` last printed, word for word, "as of" time included (the script prints the whole `where:` start: `where: J122, board 17 · build: task 5 of 8 (+1 repair) · 47% as of 14:02 (verified 4, recorded 2)`). It is the share of the job's steps that are done, from evidence on disk; it is not a forecast, and it gives no time left. Run the script when a step lands (`METHOD.md` §7, "The progress bar"), not on every reply: between steps the last line stands, with its time. Never write a percentage of your own, and never change the script's. A decision job has no figure. An install from before the script keeps the old line until `/f-setup` brings it.
- **`next:` starts with the step the script names.** Its second line says what comes next by the job's papers, and the skill or the part of `METHOD.md` that does it (`next: the lens inspection, with /f-inspect`). It goes by papers alone, so what the owner decided comes before it: a stop, a merge they hold, a step they left out.
- At the end of a job, with the next opener written, `next:` is the card's recommended pick (`next: answer A, and I open J54's session`). Without Orca it is the line that starts the next job, ready to paste (the next-job card's recommended line, `skills/f-signoff`), never only "start J<N> from <path>" (when A is recommended: "paste the opener printed above into a fresh session"). With a Topping Out update available, it starts `/f-setup ->` before that line.

The pointer line the owner pastes into the builder:

```
Read the file <absolute path>, lines <A> to <B> only, and carry it out exactly as written.
```
