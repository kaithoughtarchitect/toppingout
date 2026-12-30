---
title: Questions
lede: Seven honest ones, on the site office door. Pick one, and the answer goes up beside it with where to check it.
find: faq, slow, expensive, lock-in, alternative, trust, privacy, code upload, open source, licence, license
sign: green | Site office | Door's open. Bring the awkward one.
---

<!-- office -->

### One agent for the lot? | Why not one agent for everything?

The agent that made a mistake would be the one judging it. Here whoever builds never inspects, and one inspector runs on another company's model. In one of our jobs that inspector found a race condition the reviews of the agent in charge had let through.

[The seven site rules](../reference/rules.md#the-seven-site-rules), 2 and 7; `Foreman-Playbook.md`, "The one idea"

### Why not just better prompts? | Why not just write better prompts?

A prompt asks. A check proves. Each order to the builder names the tests that must fail before the code is written, and a job can't close until every requirement has its evidence.

`METHOD.md`, sections 7 and 10

### Why does it need my go? | Why does it need my go?

A merge or a push leaves your machine. One go covers the goal in the plan you read, within its limits. The bot may add or split a job to get there, and anything bigger comes back to you. A guard reads its merges and pushes, and refuses what your go doesn't cover, and a merge while one of the job's reviews is missing. In an ordinary session it's a rule the agents follow, not a lock.

`RULES.md`, "A commission"; `README.md`, "What software enforces"

### Isn't it slow and costly? | Isn't it slow and costly?

More steps for each job, and less of your time. It runs on the Claude and ChatGPT plans you already have. Extra calls that cost money stay under a limit you name, and that can be zero. A builder that you pay by use sends its own bill. A small fix doesn't need any of this: just ask your agent.

[What it costs](what-you-need.md#what-it-costs)

### Am I locked in? | Am I locked in?

No. It's plain files in your own repository, under the MIT licence. A receipt lists every file the install added. To remove it, delete those you haven't changed for yourself. Your job records, your lessons and your board stay.

`SETUP.md`, section 9, "Removing it"

### What if the builder cuts corners? | What if the builder cuts corners?

Its report is never taken on its word. The commits and the saved test runs are read first, then the report. And guards in the code are broken on purpose, to see whether a test notices.

`METHOD.md`, section 7; [the seven site rules](../reference/rules.md#the-seven-site-rules), 4 and 5

### Will it fit my project? | Will it fit my project?

It reads your repository first, adds its own files and overwrites none of yours. What it can't find out it asks you, with a suggestion each time.

`SETUP.md`, section 1

<!-- /office -->

## Before you start

### Do I have to read code?

No. You say what the product must do, and you make the calls about the product and the money. How it's built is decided on evidence and written down, so anyone who does read code can check it.

### Does it send my code anywhere?

Topping Out has no server and no account, and it doesn't report home. Your code goes where your agents already send it: to the companies whose models you use, and to GitHub. Greptile reads your pull requests if you add it. The [rented machines](../guides/rented-test-machines.md) get a copy of what the tests need, only after your yes to that.

What you type to the bot while a board runs is kept too: word for word, in your own repository, so everyone who can read that can read it. Text that looks like a key is blacked out, but not everything can be recognised. Keep private things out of that chat.

### Is it only for new projects?

No. It starts by reading what your project already has: its tests, its commands and its rules. A file you have is never overwritten.

### What does it look like when it works?

A pull request that is already checked, with a record beside it. [Lesson 5](../learn/proof.md) reads one from a real job.

## While it runs

### Can I change my mind?

Yes, at any time, in its chat. It shows you what changes in the plan, and goes on when you say go again.

### What happens when my plan is used up?

It waits for the reset, then goes on by itself. Or you [switch the same chat to GPT or Gemini](../superintendent/switch-program.md).

### Can I run it on two projects?

Yes, with [a second bot](../superintendent/set-up-the-bot.md#a-second-project). Each project has one commission at a time.

### What if it does something I don't want?

Press Stop in its chat, or write to it. Pressing Stop also keeps the timer from waking it until you write again. Each job is one pull request, so it can be undone on its own.
