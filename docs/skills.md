# Skills and agents

The 32 skills and 16 agents, grouped by when you reach for them. In the bot's chat you need none of them by name: say what you want.

## Running a job

The steps every job goes through, in order.

- [/f-sketch](https://toppingout.dev/skills/f-sketch.md): Write down a rough idea and its open questions, before anything is decided
- [/f-survey](https://toppingout.dev/skills/f-survey.md): Turn a rough request into clear decisions, one round of questions at a time
- [/f-blueprint](https://toppingout.dev/skills/f-blueprint.md): Write the full plan once every decision is made
- [/f-plancheck](https://toppingout.dev/skills/f-plancheck.md): Have AI models from other companies read the plan fresh and point out problems
- [/f-schedule](https://toppingout.dev/skills/f-schedule.md): Split a big plan into jobs, in order, and draw the project board
- [/f-shift](https://toppingout.dev/skills/f-shift.md): Start a session as the foreman: read the role, the rules and the playbook first
- [/f-inspect](https://toppingout.dev/skills/f-inspect.md): Have specialist reviewers check the finished job's changes and report only problems
- [/pack-review](https://toppingout.dev/skills/pack-review.md): Bundle the goal, the rules and the changes into one brief for an outside reviewer
- [/xreview](https://toppingout.dev/skills/xreview.md): Review another session's work with fresh eyes: list each claim, never rewrite it
- [/adjudicate](https://toppingout.dev/skills/adjudicate.md): Go through a review point by point: accept, reject, partly accept, or can't verify
- [/f-greploop](https://toppingout.dev/skills/f-greploop.md): Run an open pull request through Greptile's review, up to three rounds
- [/f-board](https://toppingout.dev/skills/f-board.md): Update the project board when a job starts, merges, gets stuck or is added
- [/f-signoff](https://toppingout.dev/skills/f-signoff.md): Close a merged job: check every requirement passed, save the lessons, file the job away

## Remembering

What keeps one session's work for the next.

- [/f-card](https://toppingout.dev/skills/f-card.md): Save one lesson worth keeping as a Logbook card
- [/f-search](https://toppingout.dev/skills/f-search.md): Find Logbook cards about a topic
- [/f-archive](https://toppingout.dev/skills/f-archive.md): Move old Logbook cards to the archive past 250 live cards, keeping 50 index cards and every ruled-out card
- [/f-archive-search](https://toppingout.dev/skills/f-archive-search.md): Search the archived Logbook cards
- [/f-catchup](https://toppingout.dev/skills/f-catchup.md): Write Logbook cards for past jobs that never got any
- [/f-context](https://toppingout.dev/skills/f-context.md): Get a full picture of a repo you arrive at cold, before working in it
- [/f-distill](https://toppingout.dev/skills/f-distill.md): Turn the most important lessons into firm rules, with your approval
- [/f-dream](https://toppingout.dev/skills/f-dream.md): Look back over past jobs: merge repeated lessons, update stale ones and spot mistakes that keep happening

## When you need it

The rest of the kit, for a board, a check or a tidy-up.

- [/f-setup](https://toppingout.dev/skills/f-setup.md): Install the method into a repo or upgrade it, write the repo profile, and prove the install
- [/model-council](https://toppingout.dev/skills/model-council.md): Ask a panel of AI models, each answering on its own, to help settle a design choice
- [/agent-council](https://toppingout.dev/skills/agent-council.md): Ask AI agents that can read the code to help settle a design choice
- [/orca-pi-connect](https://toppingout.dev/skills/orca-pi-connect.md): Link the foreman to a Pi, Claude Code or agy builder in the Orca pane beside it, and know when it finishes
- [/f-night-shift](https://toppingout.dev/skills/f-night-shift.md): Run several jobs one after another without you: a shift boss opens a fresh foreman for each
- [/f-commission](https://toppingout.dev/skills/f-commission.md): Start a commission: one Superintendent runs the rest of a board toward a goal you set
- [/f-audit](https://toppingout.dev/skills/f-audit.md): Audit the whole codebase between two boards, and turn the findings you keep into their own board
- [/f-status](https://toppingout.dev/skills/f-status.md): Tell you in plain words where things stand and what's next
- [/f-comply](https://toppingout.dev/skills/f-comply.md): Check whether the agent really follows a rule when it's tempted to break it
- [/speak](https://toppingout.dev/skills/speak.md): Read one reply out loud as a short spoken summary
- [/converse](https://toppingout.dev/skills/converse.md): Speak a short summary of every reply until you turn it off

## Who it calls in

Inspectors and helpers. You never call these yourself: the skills do.

- [simplicity-critic](https://toppingout.dev/agents/simplicity-critic.md): Find the overbuilt parts of a plan and suggest the simplest version
- [handoff-builder](https://toppingout.dev/agents/handoff-builder.md): Write the handover notes so the next session can pick up the work
- [spec-validator-fixer](https://toppingout.dev/agents/spec-validator-fixer.md): Correct statements in a plan that are provably wrong
- [plan-validator](https://toppingout.dev/agents/plan-validator.md): Check a plan against the real code before it's built (used inside f-plancheck)
- [lens-code](https://toppingout.dev/agents/lens-code.md): Look for bugs and broken project rules in the changed code
- [lens-errors](https://toppingout.dev/agents/lens-errors.md): Find errors that get silently ignored, and risky fallbacks
- [lens-types](https://toppingout.dev/agents/lens-types.md): Check that the data types can't hold invalid values
- [lens-tests](https://toppingout.dev/agents/lens-tests.md): Find changes that aren't properly tested
- [lens-comments](https://toppingout.dev/agents/lens-comments.md): Check that comments and docs still match the code
- [lens-instructions](https://toppingout.dev/agents/lens-instructions.md): Check prompts, skills and templates for contradictions and broken references
- [lens-migrations](https://toppingout.dev/agents/lens-migrations.md): Review database changes: migrations, queries and access rules
- [lens-loose-ends](https://toppingout.dev/agents/lens-loose-ends.md): Find what a change should also have touched: an untouched copy, a sibling line, a companion piece, an existing function
- [lens-simplify](https://toppingout.dev/agents/lens-simplify.md): Spot code that could be simpler, without changing what it does
- [audit-finder](https://toppingout.dev/agents/audit-finder.md): Read one part of the codebase and report what is wrong, with the file, the line and the code quoted
- [audit-refuter](https://toppingout.dev/agents/audit-refuter.md): Try to disprove one audit finding: is it there, does it ship, can it be reached, does it do harm
- [code-explorer](https://toppingout.dev/agents/code-explorer.md): Trace how an existing feature works through the code
