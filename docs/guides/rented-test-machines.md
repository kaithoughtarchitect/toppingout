# Rented test machines

Burst runs a slow Python test suite on many rented machines at once, and gives you back one answer. Nothing leaves your computer before you have said yes twice.

- One job, timed 9,672 tests · drawn to scale · a line a minute
- Here One 4-core machine
- 9 min 23 s
- Burst 25 machines at once
- 1 min 33 s
- 0 3 6 9 min
- Measured on one project’s job, with the same failing tests both ways. Each of the 25 stripes is a machine with its share of the tests; the answer comes when the last one finishes.

One project, 9,672 tests, the same failing tests both ways. It cost about 0.16 dollars of machine time.

## When it's worth it

Your suite runs on pytest, and still takes more than five minutes with all of your own computer's workers on. Those are free, so they come first. The setup measures it, and offers Burst only then.

## What leaves your computer

The machines belong to [Daytona](https://www.daytona.io), and your account there pays for them. They run in the EU. Daytona's papers don't say where the uploaded copy is kept.

Your code goes along, and the files your tests need.

| Stays here | Exception |
|---|---|
| Anything git ignores | none |
| `.env` files, keys, certificates and logins | none |
| Local databases, media and caches | one that you name in `allow_data`, because a test needs it |
| Your job records | a file that a test names, or that a page in `docs/` links to |

The rules go by a file's name, so **a key typed inside a code file would go along.** The list names files that look as if they hold one.

Your yes is for later runs too. Each run sends what has changed since the last upload, new files included, by the same rules. When you add something private, look at the list again.

## Set it up

### Say yes to the add-on

Type `/f-setup` in your coding agent, and say that you want Burst. Or say yes when it offers it. That's your first yes: it copies Burst into your project, and sends nothing.

Burst needs Python 3.10 or later on your computer.

### Look at the list

It shows you how many files would go, how big they are and from which folders. Ask it for the whole list, or print that yourself. This sends nothing:

```sh
python foreman/burst/burst_snapshot.py files --all
```

Your second yes is to the upload. Without it nothing leaves your computer.

### Put in your key

Make a key at Daytona that can manage machines and their images, and nothing else. Save it yourself in `~/.daytona_api_key`. Don't paste it into a chat.

### Let it prove itself

The suite runs once on your computer and twice on the rented machines. Only when the same tests fail in both places, and it's at least twice as fast, does it switch itself on.

## What it costs

These are the numbers of 15 December 2026.

| | |
|---|---|
| The run above, on 25 machines | 1,712 seconds of machine time, about 0.16 dollars |
| A new Daytona account | Has room for five small machines. On the same project they took 4 min 22 s |
| The room for 25 | A card on file, and 25 dollars paid in |

## Day to day

- **A few test files stay on your computer.** They would be done before the machines had started. So do tests that need your own database.
- **When the machines can't give a whole answer,** the tests run here, and the first line says why. A run with a part missing never counts.
- **Tests that lean on each other show up.** One that only passes after another has run will fail out there. That's a real fault in the test.
- **Your checks on GitHub stay as they are.** Burst takes the runs on your computer, never the one on the pull request.

To stop it on this computer, delete `foreman/.burst`.

To delete the copy of your code, run this. Daytona bills you for as long as that copy is there, so wait for the line that says it's deleted.

```sh On Windows
.venv-burst/Scripts/python foreman/burst/burst_snapshot.py remove
```

```sh On macOS and Linux
.venv-burst/bin/python foreman/burst/burst_snapshot.py remove
```
