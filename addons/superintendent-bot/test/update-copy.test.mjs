// The update of a bot that has a working copy of its own, beside the main folder where `/f-setup` runs: main, with the
// project's update on it, is merged into that copy, as the bot does itself before it pushes records.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { shipped, slash } from './helpers.mjs'

const t = shipped({ copy: true })
after(() => t.done())
const SOUL = 'addons/superintendent-bot/bot/SOUL.md', TOOL = 'skills/f-commission/commission.py', at = (...f) => join(t.records, ...f)
const soul = () => readFileSync(join(t.bot, 'SOUL.md'), 'utf8'), head = () => t.git(t.records, 'rev-parse', 'HEAD'), dirty = () => t.git(t.records, 'status', '--porcelain')
const record = (text) => { mkdirSync(at('foreman', 'commissions'), { recursive: true }); writeFileSync(at('foreman', 'commissions', 'note.md'), text); t.git(t.records, 'add', 'foreman/commissions/note.md') }

test('a job that is open in the copy holds the project\'s update as well', () => {
  assert.match(t.check().out, /^f-setup: UP TO DATE/); assert.equal(t.update().out, 'Superintendent is up to date.\n')
  t.release({ [SOUL]: (s) => `${s}\nA new line for the bot.\n`, [TOOL]: (s) => `${s}# newer\n`, 'skills/f-new/SKILL.md': '---\nname: f-new\n---\n' }, 'both changed')
  const job = at('foreman', 'jobs', 'JOB_2026-01-02_x.md'); mkdirSync(at('foreman', 'jobs'), { recursive: true }); writeFileSync(job, 'open\n'); assert.equal(existsSync(join(t.app, 'foreman', 'jobs', 'JOB_2026-01-02_x.md')), false)
  const r = t.upgrade('--pull'); assert.equal(r.code, 1); assert.match(r.out, /REFUSED, this project's Orca bot, Superintendent, can't be updated yet: it isn't between two jobs: a job is open \(foreman\/jobs\/JOB_2026-01-02_x\.md\)\. Type in its chat: "Stop/); rmSync(job)
})
test('the plan names the copy, so that nobody takes it for a job\'s', () => {
  const r = t.upgrade('--pull'); assert.equal(r.code, 0, r.out); assert.ok(r.out.includes(`== then this project's Orca bot: Superintendent (in a working copy of its own, which isn't a job's: ${slash(t.git(t.records, 'rev-parse', '--show-toplevel'))})\n`), r.out)
})
test('it waits until the project\'s update is on main', () => {
  const was = [head(), t.shot(t.bot)], refused = (re) => { for (const a of [[], ['--apply']]) { const r = t.update(a); assert.equal(r.code, 1); assert.match(r.out, re) } assert.deepEqual([head(), t.shot(t.bot)], was) }
  refused(/the project's own Topping Out comes first: type \/f-setup in the project\.\n$/)
  assert.equal(t.upgrade('--apply').code, 0); refused(/the project's update isn't on origin\/main yet\. Commit and push it, or merge its pull request, and run this again/); t.commit(t.app, 'Topping Out update'); refused(/isn't on origin\/main yet/)
  // merged on GitHub: nothing here has heard of that yet
  t.git(t.app, 'push', '-q', 'origin', 'HEAD:refs/heads/update'); t.git(t.origin, 'update-ref', 'refs/heads/main', t.git(t.app, 'rev-parse', 'HEAD'))
})
test('then it is merged into the copy, with what the bot has not pushed yet left in place', () => {
  // the bot stopped for this: a record it committed and couldn't push, and one it hasn't committed
  record('stopped\n'); t.git(t.records, 'commit', '-qm', 'Records: stopped'); const mine = head(); appendFileSync(at('foreman', 'commissions', 'note.md'), 'more\n')
  const was = t.shot(t.bot), plan = t.update(); assert.equal(plan.code, 0, plan.out); assert.match(plan.out, /^An update is ready for Superintendent\. What changes: origin\/main is merged into its working copy, for the project's update; its instructions \(SOUL\.md\)\. /); assert.deepEqual([head(), t.shot(t.bot)], [mine, was])
  const main = t.shot(t.app), r = t.update(['--apply']); assert.equal(r.code, 0, r.out); assert.match(r.out, /^Superintendent is updated\. /)
  assert.match(readFileSync(at('.claude', 'skills', 'f-commission', 'commission.py'), 'utf8'), /# newer\n$/); assert.match(soul(), /A new line for the bot\.\n$/); assert.ok(existsSync(join(t.bot, 'skills', 'f-new', 'SKILL.md')), 'a skill that came with it is linked')
  assert.equal(t.git(t.records, 'merge-base', mine, 'HEAD'), mine); assert.equal(readFileSync(at('foreman', 'commissions', 'note.md'), 'utf8'), 'stopped\nmore\n'); assert.equal(dirty(), 'M foreman/commissions/note.md'); assert.deepEqual(t.shot(t.app), main, 'the main folder is not written')
  // what its next push would put on main is its records alone
  t.git(t.records, 'commit', '-qam', 'Records: more'); assert.equal(t.git(t.records, 'diff', '--name-only', 'origin/main', 'HEAD'), 'foreman/commissions/note.md'); t.git(t.records, 'push', '-q', 'origin', 'HEAD:main'); t.git(t.app, 'pull', '-q', '--ff-only', 'origin', 'main')
  assert.equal(t.update().out, 'Superintendent is up to date.\n'); assert.match(t.check().out, /^f-setup: UP TO DATE/)
  // a main folder that is behind doesn't hold up a copy that isn't
  const now = t.git(t.app, 'rev-parse', 'HEAD'); t.git(t.app, 'reset', '-q', '--hard', t.git(t.app, 'rev-list', '--max-parents=0', 'HEAD')); assert.equal(t.update().out, 'Superintendent is up to date.\n'); t.git(t.app, 'reset', '-q', '--hard', now)
})
test('a merge that can\'t be made leaves the copy as it was', () => {
  t.release({ [SOUL]: (s) => `${s}\nA second.\n`, [TOOL]: (s) => `${s}# newer still\n` }, 'a second'); t.land()
  const tool = '.claude/skills/f-commission/commission.py', change = (text) => { appendFileSync(at(...tool.split('/')), text) }, refused = (re) => { const was = [head(), dirty()], r = t.update(['--apply']); assert.equal(r.code, 1, r.out); assert.match(r.out, re); assert.deepEqual([head(), dirty()], was); assert.doesNotMatch(soul(), /A second/) }
  change('# mine\n'); refused(/can't be updated yet: origin\/main couldn't be merged into its working copy, .*the copy, which is as it was\. Git said: error: Your local changes .*commission\.py/)
  t.git(t.records, 'commit', '-qam', 'a change of its own'); refused(/couldn't be merged .* Git said: CONFLICT \(content\): .*commission\.py/); assert.equal(spawnSync('git', ['-C', t.records, 'rev-parse', '-q', '--verify', 'MERGE_HEAD']).status, 1)
  // a merge the bot itself hasn't finished is not undone
  spawnSync('git', ['-C', t.records, 'merge', '-q', 'origin/main']); const half = t.git(t.records, 'rev-parse', 'MERGE_HEAD'); refused(/a merge is unfinished in .*the copy, so its files are half one version and half another\. Ask it in its chat to finish that\.\n$/); assert.equal(t.git(t.records, 'rev-parse', 'MERGE_HEAD'), half)
  t.git(t.records, 'merge', '--abort'); t.git(t.records, 'reset', '-q', '--hard', 'HEAD~1'); assert.equal(t.update(['--apply']).code, 0); assert.match(soul(), /A second/)
})
test('main goes by the name the remote gives it', () => {
  t.git(t.origin, 'branch', '-m', 'main', 'trunk'); t.git(t.app, 'fetch', '-q', '--prune', 'origin'); t.release({ [SOUL]: (s) => `${s}\nA third.\n`, [TOOL]: (s) => `${s}# the newest\n` }, 'a third')
  t.git(t.pkg, 'pull', '-q'); assert.equal(t.upgrade('--apply').code, 0); t.commit(t.app, 'Topping Out update'); assert.match(t.update().out, /isn't on origin\/trunk yet/); t.git(t.app, 'push', '-q', 'origin', 'HEAD:trunk')
  assert.match(t.update(['--apply']).out, /What changed: origin\/trunk is merged into its working copy/); assert.match(soul(), /A third/)
})
