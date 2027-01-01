---
title: Glossary
lede: The words of the site, in plain language.
find: meaning, words, terms, definition, dictionary, jargon, vocabulary, what is
sign: blue | Site rule | Say what you mean. Then say it to the builder.
---

## The people on site

| Word | What it means |
|---|---|
| **You**, the owner | The one who says what gets built, and gives the word |
| **Superintendent** | The one you talk to, a bot in Orca. It runs a whole board and is the foreman of every job on it |
| **Foreman** | Plans one job, writes the orders and checks the work. Never writes product code |
| **Builder** | Writes the code, on exact orders, one piece at a time |
| **Master builder** | One strong model that plans and builds a job itself. Others inspect it |
| **Inspectors** | Whoever checks a job and didn't build it: nine agents with one angle each, then a model from another company |
| **Lens** | One of those nine angles, such as errors, types or tests |
| **Model family** | The models of one company. Another family has other blind spots |

## The work

| Word | What it means |
|---|---|
| **Board** | The list of jobs that gets you to one goal, in order |
| **Head** | That goal: what works when the board is done |
| **Job** | One piece of the board, from its plan to its merge. It gets a number: J1, J2. A decision only you can make is a job too, and your answer finishes it |
| **Ticket** | What the job has to do. One job, one ticket |
| **Blueprint** | The plan for the whole board, written before any code |
| **Plan check** | Models from other companies read the plan cold, and look for holes |
| **Work order** | One exact instruction to the builder: the task, the tests, the commands |
| **Working copy** | A second copy of your repository, so that a half-finished job never touches yours. Git calls it a worktree |
| **Pull request** | The request to merge a job's branch. It is reviewed there once more |
| **Greptile** | A service that reviews pull requests |
| **Topping out** | Closing a board once its last job is merged or settled. Named after the last beam of a building |

## Your say

| Word | What it means |
|---|---|
| **Commission** | A whole board, handed to one Superintendent |
| **Charter** | What you agreed on for it: the goal, how it's measured, the limits, what stays yours |
| **Go** | The word that starts it. It covers the charter as you saw it |
| **Grant line** | The same yes, as a line you paste, for when you work without the bot |
| **Check-in** | It stops that line of work and asks you, because the call is yours |
| **Left for later** | A finding that would be put off. It holds the merge until you say yes or no |
| **Hold** | The timer stops waking the bot until you lift it. Work that is already running goes on |
| **Night shift** | A few jobs in a row while you sleep, without a commission |

## The proof

| Word | What it means |
|---|---|
| **Before and after** | Every test the job can affect runs on the code before it, and again on the code after it. In the records it's called base against head |
| **Probe** | Breaking the new code on purpose, to see whether a test notices |
| **Ledger** | The list of everything that was asked, each with its evidence. Every requirement has to pass |
| **Certificate** | How this site draws the proof of one real job, in [lesson 5](../learn/proof.md). In your project it's the ledger |
| **Gate** | A point where a job has to pass before it goes on |
| **Rehearsal** | Trying the product the way a user would, before the merge |
| **Blind exam** | A rehearsal whose answers are sealed, so nobody can build for them. One more exam is kept back until the very end |
| **Security finding** | A hole that somebody could use. It is never waved through, and always comes to you |

## The memory

| Word | What it means |
|---|---|
| **Records** | Everything that is written down about the jobs, in the `foreman` folder and the day folders |
| **Logbook** | What was learned, one card for each lesson |
| **Handover** | What the next job has to know, each fact with its file and line |
| **Opener** | The short text that starts a job in a fresh session. In Orca the session before it sends it, and without Orca you paste it |
| **Squeeze** | A long chat gets a summary in place of its older part. Usually called compaction |
| **Drift** | The work slides away from what was agreed, in small steps that each look fine |
| **Day folder** | One job's papers for that day: orders, reports, reviews, test runs |

## The tools

| Word | What it means |
|---|---|
| **Orca** | The app the bot lives in. It runs coding agents side by side |
| **Bot** | A chat in Orca that keeps its place. It is woken by a timer, and you can switch the program behind it |
| **Skill** | A set of instructions for one task, with a name like `/f-plancheck`. You can type it, or let the agents use it |
| **Hook** | A small script that runs by itself at a fixed moment, for example before a merge |
| **Guard** | The hook that compares a merge or a push with your go |
| **Repo profile** | One file with the facts of your project: how the tests run, what the branches are called |
| **Pi**, **OpenRouter** | A program and a service that put other companies' models to work |
| **Burst** | An add-on that runs a slow test suite on many rented machines at once |
