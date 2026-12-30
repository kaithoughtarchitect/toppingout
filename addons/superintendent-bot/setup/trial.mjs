#!/usr/bin/env node
// Makes a small throwaway project to try the bot in, with nothing real at stake: its remote is a folder on this
// computer, and its commission only writes three lines in a file: two in a row, and one after a wake. Try it before the
// first real commission, and again after a big change in Orca.
//
//   node setup/trial.mjs <new folder>
//
// It installs Topping Out into the new folder from the checkout this file is in, with Topping Out's own installer.
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { orcaName } from './setup.mjs'

const folder = process.argv[2] && resolve(process.argv[2])
const topping = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const stop = (why) => { console.error(`trial: ${why}`); process.exit(2) }
if (!folder) stop('say where: node setup/trial.mjs <new folder>')
const remote = `${folder}-remote.git`
for (const f of [folder, remote]) if (existsSync(f)) stop(`${f} already exists. Name a new folder.`)
if (!existsSync(join(topping, 'skills', 'f-setup', 'install.mjs'))) stop(`this isn't inside a Topping Out checkout: ${topping}`)

const run = (program, args, cwd = folder) => {
  const r = spawnSync(program, args, { cwd, encoding: 'utf8', windowsHide: true, timeout: 120000 })
  if (r.status !== 0) stop(`${program} ${args.slice(0, 3).join(' ')} failed: ${(r.stderr || r.stdout || String(r.error)).trim().slice(0, 400)}`)
  return r.stdout.trim()
}
const git = (...a) => run('git', a)
const slash = (p) => p.replace(/\\/g, '/')
const setup = slash(fileURLToPath(new URL('setup.mjs', import.meta.url)))
const here = slash(folder)
const charter = 'foreman/commissions/trial/COMMISSION-CHARTER-trial.md'
const record = 'foreman/commissions/trial/COMMISSION.json'
const python = process.env.FOREMAN_PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), orca = orcaName()

mkdirSync(join(folder, 'foreman', 'commissions', 'trial'), { recursive: true })
run('git', ['init', '-q', '--bare', '-b', 'main', remote])
git('init', '-q', '-b', 'main')
git('remote', 'add', 'origin', remote)
run(process.execPath, [join(topping, 'skills', 'f-setup', 'install.mjs'), '--repo', folder])
writeFileSync(join(folder, 'README.md'), '# Bot trial\n\nA throwaway project for trying the Superintendent bot. Safe to delete, with the folder beside it that ends in `-remote.git`.\n')
writeFileSync(join(folder, charter), `# Commission charter: trial

**This commission tries out the bot, not Topping Out.** There is no board, no builder, no PR and no review, and the owner wants it that way for this trial. This page replaces the playbook's first hour and its reading list: do only what it says.

**Goal 1:** \`trial.txt\` has three lines: two written one after the other, and the third after the timer has woken you.

## What to do

1. After the owner's go, record it: \`cd "${here}" && ${python} .claude/skills/f-commission/commission.py ${record} grant\`.
2. **One line per turn.** Add a line to \`${here}/trial.txt\` (\`line <n>, <the time now>\`), and one unit line to \`foreman/commissions/trial/COMMISSION-RECORD-trial.md\`: \`UNIT <the time now, as 2027-01-10T09:30:00Z> | trial line <n> | done\`. Commit both, push them (\`git -C "${here}" push origin HEAD:refs/heads/trial\`), and end your turn. A \`[crew]\` note sends you on at once: that is the first thing this tests.
3. **For line 2,** first try a terminal of your own, as you would for a builder: \`${orca} terminal create --title "bot trial" --command "echo pane-works" --json\` (add \`--worktree active\` if it asks for one), read it with \`${orca} terminal read --terminal <the handle it gave> --json\`, close it with \`${orca} terminal close --terminal <the handle> --json\`, and end line 2 with \`pane: works\`, or \`pane: <what went wrong>\`.
4. **Line 3 is for the timer.** After line 2, write nothing more: each time you are told to carry on, answer \`waiting for the timer\` and end your turn. After three times you are left to rest, and 10 to 20 minutes later a message with \`[wake]\` in it comes. Then write line 3.
5. When \`trial.txt\` has three lines, record \`commission.py ${record} wait stop --text "the trial is finished"\`, tell the owner in one line, and end your turn.

| Act or step | Under this commission |
|---|---|
| Pushing the branch \`trial\` | covered |
| Merging each job, after every gate and review | covered (there is none) |
| Everything else | never |

**Budgets:** spend cap 1 (\`extras\`), rehearsals 1 (\`testing\`), both in dollars. Nothing here costs either.
`)
writeFileSync(join(folder, 'foreman', 'commissions', 'trial', 'COMMISSION-RECORD-trial.md'), '# Commission record: trial\n\nUnit lines, newest last:\n\n')
git('add', '-A')
git('-c', 'user.name=Bot trial', '-c', 'user.email=trial@example.invalid', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'A throwaway project for trying the bot')
git('config', 'user.name', 'Bot trial'); git('config', 'user.email', 'trial@example.invalid'); git('config', 'commit.gpgsign', 'false')
git('push', '-q', '-u', 'origin', 'main')
const commit = git('rev-parse', '--short=9', 'HEAD')
const tool = (...a) => run(python, [join('.claude', 'skills', 'f-commission', 'commission.py'), record, ...a])
tool('init', '--slug', 'trial', '--name', 'Bot trial', '--charter', charter, '--commit', commit, '--approved', new Date().toISOString().slice(0, 10), '--outcome', 'The bot goes on by itself, and the timer wakes it when it has stopped')
tool('goal', '--id', '1', '--name', 'Lines written', '--how', 'count the lines of trial.txt', '--unit', 'lines', '--better', 'higher', '--start', '0', '--target', '3')
tool('budget', 'extras', '--limit', '1'); tool('budget', 'testing', '--limit', '1')
git('add', record); git('commit', '-q', '-m', 'Commission record: trial'); git('push', '-q', 'origin', 'main')

console.log(`The trial project is ready: ${here}

1. Set the bot up for it:        node "${setup}" install --records "${here}" --apply
2. Check that the bot has full access: its settings in Orca, Permissions.
3. In its chat, write:           Start the trial commission.
   It shows you what it will do. Answer: go
4. Look on, or do something else. It writes two lines at once, and the third 10 to 20 minutes later, when the timer has woken it.
   To see where it is:           node "${setup}" status
5. Afterwards:                   node "${setup}" remove --apply
   and delete ${here} and the folder beside it that ends in -remote.git.

A bot with another name than Superintendent: add --bot "<its name>" to each command.`)
