// `/f-setup` brings the project's bot up to date as well (setup.mjs update), in the one order that works: the project's own
// files, on main, then the bot. The package here is one with a history, so that there are versions to go from and to.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { codexStandIn, shipped, slash } from './helpers.mjs'

const t = shipped()
after(() => t.done())
const SOUL = 'addons/superintendent-bot/bot/SOUL.md', GUARD = 'addons/superintendent-bot/engine/guard.mjs', TOOL = 'skills/f-commission/commission.py'
const verbs = () => t.orca.calls().map((c) => c.slice(0, 2).join(' ')), soul = () => readFileSync(join(t.bot, 'SOUL.md'), 'utf8')

test('with nothing new, nobody hears of it and nothing is written', () => {
  assert.match(t.check().out, /^f-setup: UP TO DATE at \w{7}\n$/)
  const before = t.shot(t.bot), r = t.update(['--apply']); assert.deepEqual([r.code, r.out], [0, 'Superintendent is up to date.\n']); assert.deepEqual(t.shot(t.bot), before)
})
test('when only the bot is behind, the check says so, with what is new', () => {
  t.release({ [SOUL]: (s) => `${s}\nA new line for the bot.\n`, [GUARD]: (s) => `${s}// newer\n` }, 'the bot learned something')
  const { code, out } = t.check(); assert.equal(code, 0); assert.match(out, /^f-setup: UPDATE AVAILABLE for this project's Orca bot, Superintendent; the project's own files have all of it already\. Upgrade between jobs: \/f-setup\n== what's new\n {3}- the bot learned something\n$/); assert.doesNotMatch(out, /UP TO DATE/)
})
test('the plan ends with the bot\'s step, which says what changes and writes nothing', () => {
  const plan = t.upgrade('--pull'); assert.equal(plan.code, 0, plan.out); assert.match(plan.out, /== add \(new in the package\): 0\n== replace \(unchanged here since the receipt\): 0/); assert.match(plan.out, /this project's own files have all of it already, so there is nothing to apply here\n$/); assert.doesNotMatch(plan.out, /add --apply|own text is newer/)
  const step = /== then this project's Orca bot: Superintendent\n.*\n {3}node "(.*)" update --repo "(.*)"\n/.exec(plan.out); assert.deepEqual(step?.slice(1), [slash(join(t.pkg, 'addons/superintendent-bot/setup/setup.mjs')), slash(t.app)])
  assert.match(t.setup(['status']).out, /; this checkout is newer: type \/f-setup in the project, between two jobs\n/)
  const before = [t.shot(t.bot), t.shot(t.app)], r = t.update(); assert.equal(r.code, 0)
  assert.equal(r.out, 'An update is ready for Superintendent. What changes: its instructions (SOUL.md); 1 of its 11 scripts. It keeps its chat and its work. Nothing was written: add --apply to do it.\n'); assert.deepEqual([t.shot(t.bot), t.shot(t.app)], before)
})
test('it updates the bot, which keeps its chat and its timer, and the project isn\'t written', () => {
  const before = t.shot(t.app), n = verbs().length, r = t.update(['--apply']); assert.equal(r.code, 0, r.out)
  assert.equal(r.out, 'Superintendent is updated. What changed: its instructions (SOUL.md); 1 of its 11 scripts. It keeps its chat and its work. If it stopped for this, type in its chat: go on\n')
  assert.match(soul(), /A new line for the bot\.\n$/); assert.match(readFileSync(join(t.home, 'engine', 'guard.mjs'), 'utf8'), /\/\/ newer\n$/); assert.deepEqual(verbs().slice(n), ['automations show'], 'no second timer and no new chat')
  assert.deepEqual(t.shot(t.app), before); assert.match(t.check().out, /^f-setup: UP TO DATE: /); assert.equal(t.update().out, 'Superintendent is up to date.\n')
})
test('a change for the add-on\'s makers is no news; one to its scripts is, from the bot\'s own version on', () => {
  t.release({ 'addons/superintendent-bot/README.md': 'x\n', 'addons/superintendent-bot/test/x.test.mjs': '// x\n' }, 'for its makers'); assert.match(t.check().out, /^f-setup: UP TO DATE: the package's 2 newer commit\(s\) change nothing here \(.*\)\n$/)
  t.release({ [GUARD]: (s) => `${s}// newer still\n` }, 'a script changed'); assert.match(t.check().out, /^f-setup: UPDATE AVAILABLE for this project's Orca bot, Superintendent; .*\n== what's new\n {3}- a script changed\n {3}- for its makers\n$/)
  assert.equal(t.upgrade('--pull').code, 0); assert.match(t.update(['--apply']).out, /What changed: 1 of its 11 scripts\. /)
})
test('with both behind, the project comes first, and it has to be on main', () => {
  t.release({ [SOUL]: (s) => `${s}\nAnd another.\n`, [TOOL]: (s) => `${s}# newer\n`, 'skills/f-new/SKILL.md': '---\nname: f-new\n---\n', 'skills/f-setup/SKILL.md': (s) => `${s}\nA new step.\n` }, 'both changed')
  const { out } = t.check(); assert.match(out, /UPDATE AVAILABLE: this repo is at.*\nf-setup: this project's Orca bot, Superintendent, is behind too: \/f-setup updates it after the project's files\n== what's new\n {3}- both changed\n/)
  const plan = t.upgrade('--pull'), newer = `== this skill's own text is newer in the package: read ${slash(join(t.pkg, 'skills/f-setup/SKILL.md'))} and go on by it from here\n== then this project's Orca bot: Superintendent\n`
  assert.equal(plan.code, 0); assert.ok(plan.out.includes(newer), plan.out); assert.match(plan.out, /; nothing written \(add --apply\)\n$/); let r = t.update(['--apply']); assert.equal(r.code, 1); assert.equal(r.out, 'Superintendent can\'t be updated yet: the project\'s own Topping Out comes first: type /f-setup in the project.\n')
  const done = t.upgrade('--apply'); assert.ok(done.out.includes(newer), done.out); assert.match(done.out, /== to commit: 4 path\(s\)[\s\S]*\n== then this project's Orca bot: Superintendent\n.*once the project's files are committed and on main.*\n {3}node .*\n== what's new\n[\s\S]*\nf-setup: upgraded to/)
  // its guard lets only records go to main, so an update that isn't there would stop its next push
  for (const step of [() => {}, () => t.commit(t.app, 'Topping Out update')]) { step(); r = t.update(['--apply']); assert.equal(r.code, 1); assert.match(r.out, /can't be updated yet: the project's update isn't on origin\/main yet\. Commit and push it, or merge its pull request, and run this again\.\n$/) }
  assert.doesNotMatch(soul(), /And another/); t.git(t.app, 'push', '-q', 'origin', 'HEAD:main')
  r = t.update(['--apply']); assert.equal(r.code, 0, r.out); assert.match(r.out, /What changed: its instructions \(SOUL\.md\); 1 of its links to the project's skills\. /); assert.ok(existsSync(join(t.bot, 'skills', 'f-new', 'SKILL.md'))); assert.match(soul(), /And another\.\n$/); assert.match(t.check().out, /UP TO DATE/)
})
test('never in the middle of a job, and it says what to type', () => {
  t.release({ [SOUL]: (s) => `${s}\nA third.\n`, [TOOL]: (s) => `${s}# newer still\n` }, 'a third')
  const both = (re) => { for (const r of [t.upgrade('--pull'), t.update(['--apply'])]) { assert.equal(r.code, 1, r.out); assert.match(r.out, re) } assert.doesNotMatch(soul(), /A third/) }
  const job = join(t.app, 'foreman', 'jobs', 'JOB_2026-01-02_x.md'), lock = join(t.app, 'foreman', 'ENDGAME-PENDING.md')
  writeFileSync(job, 'open\n'); both(/Superintendent,? can't be updated yet: it isn't between two jobs: a job is open \(foreman\/jobs\/JOB_2026-01-02_x\.md\)\. If another session does that job, finish it there\. If it is the bot's, type in its chat: "Stop when this job is done and its records are pushed\. I want to update Topping Out\." When it says that it has stopped, type \/f-setup again/); rmSync(job)
  writeFileSync(lock, 'job: 1\n'); both(/can't be updated yet: foreman\/ENDGAME-PENDING\.md exists \(an end game is still owed\)\. Let it finish that\. When its whole board is finished, type in its chat: top it out/); rmSync(lock)
})
test('nor while it is at work, or from its own chat', () => {
  const commissions = join(t.app, 'foreman', 'commissions'), record = join(commissions, 'demo', 'COMMISSION.json'); mkdirSync(join(commissions, 'demo'), { recursive: true })
  writeFileSync(record, JSON.stringify({ version: 1, slug: 'demo', state: 'working', waiting: [], charter: { path: 'x', commit: 'abc1234' } })); writeFileSync(join(commissions, '.active.json'), JSON.stringify({ slug: 'demo', tool: 'claude', session: 's1', commit: 'abc1234', bound: new Date().toISOString() }))
  const refused = (re, env) => { const r = t.update(['--apply'], env); assert.equal(r.code, 1, r.out); assert.match(r.out, re) }
  t.session({ phase: 'busy', pid: process.pid }); refused(/it isn't between two jobs: it is working\. Type in its chat/); for (const from of ['chat-2', 'chat-9']) refused(/it is working/, { ORCA_AGENT_SESSION_ID: from }); assert.match(t.upgrade('--pull').out, /REFUSED, this project's Orca bot, Superintendent, can't be updated yet: it isn't between two jobs: it is working/)
  t.session({ background: 1 }); refused(/it isn't between two jobs: it waits for 1 piece of background work/)
  t.session(); const own = { ORCA_AGENT_SESSION_ID: 'chat-1' }; refused(/this is its own chat, and an update changes its instructions and its hooks\. Open a normal session in the project's main folder, .*[\\/]app, and type \/f-setup there\.\n/, own)
  // at rest between two jobs, with a commission open and in another chat than the bot's: that is the moment for it
  rmSync(join(commissions, 'demo'), { recursive: true }); rmSync(join(commissions, '.active.json')); t.land(); assert.equal(t.update(['--apply'], { ORCA_AGENT_SESSION_ID: 'chat-9' }).code, 0); assert.match(soul(), /A third/)
})
test('what the owner wrote in its instructions is put away, and a hook of theirs stays', () => {
  writeFileSync(join(t.bot, 'SOUL.md'), 'my own words\n'); const f = join(t.bot, '.claude', 'settings.local.json'), s = JSON.parse(readFileSync(f, 'utf8')); s.hooks.Stop.unshift({ hooks: [{ type: 'command', command: 'say done' }] }); writeFileSync(f, JSON.stringify(s))
  const r = t.update(['--apply']); assert.match(r.out, /its instructions \(SOUL\.md\)\. /); assert.equal(readFileSync(join(t.home, 'SOUL.before.md'), 'utf8'), 'my own words\n'); assert.match(readFileSync(f, 'utf8'), /say done/); assert.equal(t.update().out, 'Superintendent is up to date.\n')
})
test('hooks that Codex skips until they are approved again are named, and not approved', () => {
  const cx = codexStandIn(t.top), env = { CREW_CODEX: JSON.stringify(cx.program) }; assert.equal(t.setup(['approve', '--apply'], env).code, 0); const given = cx.settings()
  t.release({ 'addons/superintendent-bot/setup/setup.mjs': (s) => s.replace("gate.mjs')}\" codex`, { timeout: 120 })", "gate.mjs')}\" codex`, { timeout: 121 })") }, 'a hook changed'); t.git(t.pkg, 'pull', '-q')
  const r = t.update(['--apply'], env); assert.equal(r.code, 0, r.out); assert.match(r.out, /What changed: its hooks for Codex \(GPT\)\. .*\n1 of its hooks for Codex changed\. Codex skips those until its owner approves them, which changes their own Codex settings: node ".*setup\.mjs" approve --bot "Superintendent" --apply\n$/); assert.deepEqual(cx.settings(), given)
})
test('what Orca couldn\'t do is still to do, and the next run does it', () => {
  t.release({ [SOUL]: (s) => `${s}\nA fourth.\n` }, 'a fourth'); t.git(t.pkg, 'pull', '-q'); const receipt = join(t.home, 'receipt.json'), was = JSON.parse(readFileSync(receipt, 'utf8'))
  writeFileSync(receipt, JSON.stringify({ ...was, automation: null })); let r = t.update(['--apply'], { CREW_ORCA: '[]' }); assert.equal(r.code, 1); assert.match(r.out, /its timer, which is missing\. [\s\S]*Still to do:\n {2}- No `orca(-ide)?` command was found/)
  r = t.update(['--apply']); assert.equal(r.code, 0, r.out); assert.match(r.out, /What changed: its settings \(orca\); its timer, which is missing/); assert.equal(JSON.parse(readFileSync(receipt, 'utf8')).automation.id, 'auto-1')
})
test('a copy of Topping Out that is older than the project puts nothing back', () => {
  const now = t.git(t.pkg, 'rev-parse', 'HEAD'), before = t.shot(t.bot); t.git(t.pkg, 'reset', '-q', '--hard', t.git(t.pkg, 'rev-list', '--max-parents=0', 'HEAD'))
  const r = t.update(['--apply']); assert.equal(r.code, 1); assert.match(r.out, /this copy of Topping Out is older than the project's\. Bring it up to date: git -C ".*package" pull --ff-only\.\n$/); assert.deepEqual(t.shot(t.bot), before); t.git(t.pkg, 'reset', '-q', '--hard', now)
})
test('a bot that can\'t be updated doesn\'t hold up another, and one of another project is left alone', () => {
  const bots = (name) => join(t.root, name), make = (name, records) => { mkdirSync(bots(name)); writeFileSync(join(bots(name), 'bot.json'), JSON.stringify({ id: name, name, agent: 'claude' })); return records && t.setup(['install', '--records', records, '--bot', name, '--apply']) }
  assert.equal(make('A second', t.app).code, 0); const other = join(t.top, 'other'); t.git(t.top, 'clone', '-q', t.origin, other); assert.equal(make('Elsewhere', other).code, 0); make('Bare')
  t.release({ [SOUL]: (s) => `${s}\nA fifth.\n` }, 'a fifth'); t.git(t.pkg, 'pull', '-q'); assert.match(t.check().out, /for this project's Orca bot, A second, Superintendent;/)
  rmSync(join(bots('A second'), 'skills', 'f-new'), { recursive: true }); mkdirSync(join(bots('A second'), 'skills', 'f-new'))
  writeFileSync(join(bots('A second'), 'bot.json'), JSON.stringify({ id: 'b-2', name: 'Superintendent', agent: 'claude' }))        // nothing stops an owner from giving two bots one name
  const r = t.update(['--apply']); assert.equal(r.code, 1); assert.match(r.out, /^Superintendent can't be updated yet: .*f-new is already there, and this setup didn't make it\. Move it away first; nothing was written\.\nSuperintendent is updated\. .*\n$/); assert.match(soul(), /A fifth/)
  for (const n of ['A second', 'Elsewhere']) { assert.doesNotMatch(readFileSync(join(bots(n), 'SOUL.md'), 'utf8'), /A fifth/, n); rmSync(bots(n), { recursive: true }) }
  // a second project in the same repository has its own
  mkdirSync(join(t.app, 'part')); assert.equal(t.setup(['update', '--repo', join(t.app, 'part')]).out, 'No Orca bot on this computer is set up for this project.\n')
})
test('a bot from a copy of Topping Out with another history is compared by its scripts', () => {
  const f = join(t.home, 'receipt.json'), r = JSON.parse(readFileSync(f, 'utf8')); writeFileSync(f, JSON.stringify({ ...r, crew_commit: '0123abc' })); assert.match(t.check().out, /UP TO DATE/)
  writeFileSync(f, JSON.stringify({ ...r, crew_commit: '0123abc', engine: { ...r.engine, 'guard.mjs': 'another' } })); assert.match(t.check().out, /UPDATE AVAILABLE for this project's Orca bot, Superintendent;/); writeFileSync(f, JSON.stringify(r))
})
test('the project\'s rules: the setup keeps a copy in the bot\'s folder, says so, brings it up to date and takes it away', () => {
  const copy = join(t.bot, '.claude', 'rules', 'project-rules.md'), rules = (text) => { t.put(t.app, 'AGENTS.md', text); t.commit(t.app, 'rules'); t.git(t.app, 'push', '-q', 'origin', 'HEAD:main') }, install = (...a) => t.setup(['install', '--records', t.records, '--project', 'app', ...a]).out
  assert.match(t.setup(['status']).out, /^rules: +the project has none \(no AGENTS\.md or CLAUDE\.md\)$/m); rules('# Rules\n\nLoad /deep first.\n')
  assert.match(install(), /would keep the project's rules in front of it, as every session in the project has them \(AGENTS\.md\)/); assert.ok(!existsSync(copy)); assert.match(install('--apply'), /\n +keep the project's rules in front of it/); assert.match(readFileSync(copy, 'utf8'), /Load \/deep first\./)
  assert.match(t.setup(['status']).out, /^rules: +AGENTS\.md$/m); assert.equal(t.update().out, 'Superintendent is up to date.\n'); rules('# Rules\n\nAnother rule.\n')
  assert.match(t.update().out, /What changes: its copy of the project's rules\. /); assert.match(t.update(['--apply']).out, /What changed: its copy of the project's rules\. /); assert.match(readFileSync(copy, 'utf8'), /Another rule\./); assert.equal(t.update().out, 'Superintendent is up to date.\n')
  assert.equal(t.setup(['remove', '--apply']).code, 0); assert.ok(!existsSync(join(copy, '..')), 'and the folder it made'); assert.equal(readFileSync(join(t.app, 'AGENTS.md'), 'utf8'), '# Rules\n\nAnother rule.\n')
})
test('it wants to know which project', () => {
  for (const a of [['update'], ['update', '--repo', join(t.top, 'nowhere')]]) { const r = t.setup(a); assert.equal(r.code, 2); assert.match(r.out, /Say which project: --repo <its folder>/) }
  assert.deepEqual(readdirSync(t.root).sort(), ['Bare', 'superintendent'])
})
