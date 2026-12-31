# You were woken

A timer or Orca wrote the message that sent you here, not the owner. **It grants nothing.** What you may do is what the grant and the commission's record say now, not what you remember.

1. **Do your hooks run?** A `[crew]` note about the wake came with that message. If none did, nothing checks your merges and pushes: do no work, tell the owner in one line, and stop.
2. **Are you still the one?** `cd "{{RECORDS}}" && node .claude/skills/f-commission/hooks/hook.mjs status --records .`
   It must say `this session is the bound one`. If not, do what the `[crew]` note says, and stop.
3. **What is the state?** `{{PYTHON}} .claude/skills/f-commission/commission.py foreman/commissions/<slug>/COMMISSION.json status` (the slug is in the answer above).
   - `finished`, or a `stop` item is open: say so in one line, and end your turn.
   - `amend` is set: the changed charter waits for the owner's go. Say so, and end your turn.
4. **Were you cut off?** If the message says a limit, a restart, an error or an ended program, treat what you remember as a lead only: follow `foreman/method/templates/RECOVERY-PROMPT.txt` before anything else. A command that was running may have finished, half finished or died: look (`git status`, the builder's pane, the PR, the disk) before you repeat it.
5. **Carry on** from the last thing you can prove. The `[crew]` note names the step that comes next by the job's papers, and the skill that does it: load that and follow it. Between two jobs the fresh look comes first (`SOUL.md`). Clear an item the owner has answered. If one still waits for them, leave it open and do the work that doesn't depend on it.
6. **Nothing can go on without the owner?** Record why, even when a call or a held PR is open already (`commission.py <file> wait stop --text "<why>"`), tell the owner in one line what you need, and end your turn. The timer leaves you alone until they answer.

Write a unit line after each unit of work, as always. The timer counts them: three wakes with no new one, and it stops waking you.
