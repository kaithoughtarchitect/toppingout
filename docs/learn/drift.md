# Why agents drift

Give an agent one small task and it does well. Give it weeks of work and it moves away from what you asked, a little at a time, and never says so. Here are the five ways that happens, and what a building site does about each.

## A little off, every time

Nobody builds a crooked tower on purpose. It happens when each floor is measured from the floor below. Every floor is only a little off, every floor looks fine, and the eighth hangs over the street.

- Measured from the floor below Every job trusts the one before it.
- Measured from a line that doesn’t move Every job goes back to your words.
- Jobs done 8 Every floor on the left was only a little off the one below.

An agent in a long chat works like the tower on the left. It measures each step from the step before: its own summary, its own last answer. A builder measures every floor from a line that doesn't move. In Topping Out that line is a set of files.

Three of them come back in every lesson. The **board** is the list of jobs that gets you to one goal. Each job has a **ticket**, which says what it must do. And when a job is finished it leaves a **handover**, notes for the job after it.

## Five ways it happens

### 1. The chat gets squeezed

An agent can hold only so much text at once. When the chat is full, the tool puts a summary in its place. That is called *compaction*. Your exact words become the agent's version of them, and the next summary is a summary of that. "Refunds by card only" can end up as "refunds".

### 2. A new chat knows nothing

Open a new chat and it's all gone: what you decided, what was tried, why that odd line is there. So you explain it again, a little differently each time.

### 3. It marks its own homework

The agent that made the mistake is the one looking for it, with the same idea in its head that caused it. In one of our jobs, a model from another company found a race condition, a bug that only shows when two things happen at the same moment. The reviews of the agent in charge had let it through.

### 4. "Done" is only a word

"All fixed, everything works" costs an agent nothing to write. Without a command, a test or a commit beside it, it's a claim, not a result.

### 5. Every ticket is done, and the goal isn't

In our pilot project, the part that sorts commands got all 39 of its test cases right. The app itself gave the right answer to "undo" once in six tries. Ticket by ticket, it was finished. The product didn't work.

## What Topping Out does about it

| It drifts because | The rule here | More in |
|---|---|---|
| the chat gets squeezed | The goal in your words, the plan and every decision are files. After a squeeze they are put back in front of the agent, and it has to read them again before it gives the builder an order | [Lesson 8](https://toppingout.dev/learn/memory.html) |
| a new chat knows nothing | Every job starts from the same files: the board, the handover of the job before, and what earlier jobs learned | [Lesson 8](https://toppingout.dev/learn/memory.html) |
| it marks its own homework | Whoever builds never inspects. One inspector runs on another company's model | [Lesson 5](https://toppingout.dev/learn/proof.html) |
| "done" is only a word | A claim without evidence counts as not done | [Lesson 5](https://toppingout.dev/learn/proof.html) |
| every ticket is done, and the goal isn't | One Superintendent owns the goal and measures it, and you try it yourself at the end | [Lesson 7](https://toppingout.dev/learn/commission.html) |

## Try it on your own agent

At the end of a long chat, paste this:

```paste
What did I ask you for in my first message? Quote my exact words. Then list everything you changed since that I didn't ask for.
```

Scroll up and compare. If the quote is wrong, or the list surprises you, that's drift.

> [!NOTE]
> This doesn't make drift impossible. An agent can read the right file and still weigh it wrongly, so inspectors come after the files. And how much better this works than other ways hasn't been measured yet.

## In one line

**Files remember and chats don't, and whoever builds it never signs it off.**
