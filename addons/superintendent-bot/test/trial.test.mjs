// The throwaway project somebody tries the bot in: it is made in one go, and the bot can be set up for it and ask for the go.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { install } from '../setup/setup.mjs'
import { REPO, TOPPING, script, slash } from './helpers.mjs'

const top = mkdtempSync(join(tmpdir(), 'crew trial ')), folder = join(top, 'my trial'), root = join(top, 'bots'), bot = join(root, 'practice')
after(() => rmSync(top, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }))
const git = (...a) => spawnSync('git', ['-C', folder, ...a], { encoding: 'utf8' }).stdout.trim()

// Topping Out's installer refuses a checkout with changes that aren't committed, and rightly
const skip = spawnSync('git', ['-C', TOPPING, 'status', '--porcelain', '--untracked-files=no'], { encoding: 'utf8' }).stdout.trim() ? 'commit your changes first: Topping Out\'s installer refuses a checkout with changes in it' : false

test('a new folder becomes a project with a commission that is ready for the go', { skip }, async () => {
  const made = script('setup/trial.mjs', [folder]); assert.equal(made.code, 0, made.err)
  // the lines to copy work from any folder: they name this checkout and the new project in full
  assert.ok(made.out.includes(`node "${slash(join(REPO, 'setup', 'setup.mjs'))}" install --records "${slash(folder)}" --apply`), made.out)
  assert.equal(git('status', '--porcelain'), ''); assert.equal(git('rev-parse', 'main'), git('ls-remote', 'origin', 'refs/heads/main').split(/\s/)[0])

  mkdirSync(bot, { recursive: true }); writeFileSync(join(bot, 'bot.json'), JSON.stringify({ id: 'b-9', name: 'Practice', agent: 'claude' }))
  const given = process.env.CREW_ORCA; process.env.CREW_ORCA = '[]'
  try { await install({ bot: 'Practice', records: folder, root, apply: true, say: () => {} }) } finally { if (given === undefined) delete process.env.CREW_ORCA; else process.env.CREW_ORCA = given }
  const ready = script('engine/ready.mjs', ['trial', '--home', join(bot, 'crew')]); assert.equal(ready.code, 0, ready.err)
  assert.match(ready.out, /^Ready\. Nothing is granted yet\.[\s\S]*Bot trial \(trial\)[\s\S]*spend cap 1, rehearsals 1[\s\S]*Say "go" to start\.$/m)
})
test('it never writes into a folder that is there already', { skip }, () => {
  const file = join(folder, 'README.md'), was = readFileSync(file, 'utf8'), again = script('setup/trial.mjs', [folder])
  assert.equal(again.code, 2); assert.match(again.err, /already exists/); assert.equal(readFileSync(file, 'utf8'), was)
  const other = join(top, 'other'); mkdirSync(`${other}-remote.git`); assert.equal(script('setup/trial.mjs', [other]).code, 2); assert.equal(existsSync(other), false)
  assert.match(script('setup/trial.mjs', []).err, /say where/)
})
