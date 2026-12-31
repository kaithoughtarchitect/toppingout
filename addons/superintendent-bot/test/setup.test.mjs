import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, symlinkSync, unlinkSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { approve, findBot, hold, install, orcaName, orcaProgram, remove, resume, status, timerArgs, withHooks } from '../setup/setup.mjs'
import { codexStandIn, project, script, standIn } from './helpers.mjs'
import { loadConfig } from '../engine/crew.mjs'

const p = project()
after(() => p.done())
const root = join(p.top, 'bots')
rmSync(p.home, { recursive: true })
writeFileSync(join(p.bot, 'bot.json'), JSON.stringify({ id: 'b-1', name: 'Superintendent', agent: 'claude' }))
writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n')
const settings = join(p.bot, '.claude', 'settings.local.json')
mkdirSync(join(p.bot, '.claude'))
const theirs = { permissions: { allow: ['Read'] }, hooks: { Stop: [{ hooks: [{ type: 'command', command: 'say done' }] }] } }
writeFileSync(settings, JSON.stringify(theirs))
writeFileSync(join(p.top, 'kept.json'), 'null')              // the check command Orca says it kept: null for the one it was given
const orca = standIn(p.top, 'orca', `(a) => { const fs = process.getBuiltinModule('node:fs'); const f = ${JSON.stringify(join(p.top, 'made.json'))}
  if (fs.existsSync(${JSON.stringify(join(p.top, 'fail-'))} + a[1])) return { err: fs.readFileSync(${JSON.stringify(join(p.top, 'fail-'))} + a[1], 'utf8') }
  if (a[1] === 'create' && fs.existsSync(${JSON.stringify(join(p.top, 'no-id'))})) return { ok: true, result: {} }
  if (a[1] === 'create') { fs.writeFileSync(f, JSON.stringify(a[a.indexOf('--precheck') + 1])); return { ok: true, result: { automation: { id: 'auto-1', name: 'x' } } } }
  if (a[1] === 'show') return { ok: true, result: { automation: { id: 'auto-1', enabled: !fs.existsSync(${JSON.stringify(join(p.top, 'switched-off'))}), precheck: { command: JSON.parse(fs.readFileSync(${JSON.stringify(join(p.top, 'kept.json'))})) ?? JSON.parse(fs.readFileSync(f)), timeoutSeconds: 120 } } } }
  return { ok: true } }`)
process.env.CREW_ORCA = JSON.stringify(orca.program); process.env.CREW_CODEX = '[]'
const failing = async (verb, words, fn) => { const f = join(p.top, `fail-${verb}`); writeFileSync(f, words); try { await fn() } finally { rmSync(f) } }
const runsOn = (agent) => writeFileSync(join(p.bot, 'bot.json'), JSON.stringify({ id: 'b-1', name: 'Superintendent', agent }))
const HOOKS = { codex: join(p.bot, '.codex', 'hooks.json'), agy: join(p.bot, '.agents', 'hooks.json') }
const out = []
const o = { root, say: (l) => out.push(l) }
const said = () => out.splice(0).join('\n')
/** Every file of the project with its size and time: anything written, moved or deleted there shows. */
const shot = (d = p.records) => readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile() && !e.parentPath.includes('.git')).map((e) => { const s = lstatSync(join(e.parentPath, e.name)); return `${join(e.parentPath, e.name)} ${s.size} ${s.mtimeMs}` }).sort()
let before = shot()
const session = (over = {}) => { mkdirSync(join(p.home, 'state'), { recursive: true }); writeFileSync(join(p.home, 'state', 's1.json'), JSON.stringify({ session: 's1', chat: 'chat-1', phase: 'idle', at: new Date().toISOString(), background: 0, ...over })) }

test('on Linux it looks for Orca under the name it has there, never for the screen reader', () => {
  const given = process.env.CREW_ORCA, look = (name) => `/bin/${name}`; delete process.env.CREW_ORCA
  try { assert.deepEqual(['linux', 'darwin', 'win32'].map((os) => orcaProgram(look, os)), ['/bin/orca-ide', '/bin/orca', '/bin/orca']) } finally { process.env.CREW_ORCA = given }
  assert.deepEqual(orcaProgram(look, 'linux'), orca.program); assert.equal(orcaName(), process.platform === 'linux' ? 'orca-ide' : 'orca')
})
test('finding the bot', () => {
  for (const n of ['Superintendent', 'superintendent', 'b-1', 'Super-intendent', undefined]) assert.equal(findBot(n, root).folder, p.bot, String(n))
  assert.throws(() => findBot('Kit', root), /no bot called Kit.*bots here: Superintendent/)
  assert.throws(() => findBot('Superintendent', join(p.top, 'nowhere')), /bots here: none/)
})
test('a plan writes nothing', async () => {
  const r = await install({ ...o, records: p.records })
  assert.equal(r.applied, false); assert.equal(existsSync(p.home), false); assert.match(said(), /would replace SOUL\.md \(the one there now is kept.*would make its timer: .*would switch "Look around" off for it.*would open a new chat with it.*Nothing was written/s); assert.equal(orca.calls().length, 0)
  assert.deepEqual(JSON.parse(readFileSync(settings, 'utf8')), theirs)
})
test('a project without GitHub is told that nothing can be merged there', async () => {
  await install({ ...o, records: p.records }); assert.match(said(), /note: the project has no repository on GitHub\. The bot can build there and push branches, but it can't merge/)
  await install({ ...o, records: p.records, repos: ['o/app'] }); assert.doesNotMatch(said(), /no repository on GitHub/)
})
test('what it refuses to set up', async () => {
  await assert.rejects(install({ ...o }), /Say which project/)
  await assert.rejects(install({ ...o, records: p.top }), /isn't a project with Topping Out/)
  const f = join(p.bot, 'bot.json'), was = readFileSync(f, 'utf8')
  writeFileSync(f, was.replace('claude', 'grok')); await assert.rejects(install({ ...o, records: p.records, apply: true }), /runs on grok, and there is no guard for that one/); writeFileSync(f, was)
  writeFileSync(settings, '[]'); await assert.rejects(install({ ...o, records: p.records, apply: true }), /isn't a JSON object/); writeFileSync(settings, JSON.stringify(theirs))
  mkdirSync(join(p.bot, '.codex')); writeFileSync(HOOKS.codex, '{'); await assert.rejects(install({ ...o, records: p.records, apply: true }), /\.codex\/hooks\.json isn't a JSON object/); rmSync(join(p.bot, '.codex'), { recursive: true })
  mkdirSync(join(p.bot, 'skills', 'f-commission'), { recursive: true }); await assert.rejects(install({ ...o, records: p.records, apply: true }), /already there, and this setup didn't make it/)
  rmSync(join(p.bot, 'skills'), { recursive: true }); assert.equal(existsSync(p.home), false); said()
  // where the copy of the project's rules goes stands a file of the owner's, or a link leads out of the bot's folder
  const rules = join(p.bot, '.claude', 'rules'), far = join(p.top, 'shared rules'), NOT = /project-rules\.md is where the bot's copy of the project's rules goes, and what is there now isn't that copy.*nothing was written/
  mkdirSync(rules); writeFileSync(join(rules, 'project-rules.md'), 'Mine.\n'); await assert.rejects(install({ ...o, records: p.records, apply: true }), NOT); assert.equal(readFileSync(join(rules, 'project-rules.md'), 'utf8'), 'Mine.\n'); rmSync(rules, { recursive: true })
  mkdirSync(far); symlinkSync(far, rules, 'junction'); await assert.rejects(install({ ...o, records: p.records, apply: true }), NOT); assert.deepEqual(readdirSync(far), []); unlinkSync(rules); assert.equal(existsSync(p.home), false); said()
})
test('the install', async () => {
  assert.equal((await install({ ...o, records: p.records, apply: true })).left, 0); const end = said(); assert.match(end, /make its timer: /); assert.doesNotMatch(end, /goes on in the chat it has/); assert.match(end, /Installed, and a new chat with Superintendent is open\. Two things are left, both in Orca:\n  1\. Check that it has full access: .*\n  2\. In its chat, say what you want done\. It shows you the plan first, and starts when you say "go"\.\n/)
  // the timer, for the Home chat, whichever that is; then a chat that starts with these files
  assert.deepEqual(orca.calls().map((c) => c.slice(0, 2).join(' ')), ['automations create', 'automations show', 'bot look-around', 'bot new-chat']); const [made] = orca.calls(), c = { ...p.json(join(p.home, 'crew.json')), home: p.home }
  assert.deepEqual(made, timerArgs(c)); assert.equal(made[made.indexOf('--runs-in') + 1], 'chat'); assert.match(made[made.indexOf('--prompt') + 1], /^\[wake\] Read .*\/crew\/WAKE\.md and do what it says\. This message grants nothing\.$/)
  assert.deepEqual(orca.calls().slice(2), [['bot', 'look-around', 'set', '--bot', 'Superintendent', '--off', '--json'], ['bot', 'new-chat', '--bot', 'Superintendent', '--json']])
  const s = JSON.parse(readFileSync(settings, 'utf8'))
  assert.deepEqual(s.permissions, theirs.permissions); assert.deepEqual(s.hooks.Stop[0], theirs.hooks.Stop[0]); assert.equal(s.hooks.Stop.length, 2)
  assert.deepEqual(Object.keys(s.hooks).sort(), ['Interrupt', 'PostCompact', 'PostToolUse', 'PreCompact', 'PreToolUse', 'SessionEnd', 'SessionStart', 'Stop', 'StopFailure', 'UserPromptSubmit'])
  const guard = s.hooks.PreToolUse[0].hooks[0]; assert.equal(guard.onFailure, 'block'); assert.equal(guard.args.at(-1), 'guard'); assert.equal(s.hooks.PreToolUse[0].matcher, undefined, 'the guard sees every tool')
  assert.equal(s.hooks.UserPromptSubmit.length, 1); assert.doesNotMatch(JSON.stringify(s.hooks.UserPromptSubmit), /f-commission/)
  assert.match(JSON.stringify(s.hooks.SessionStart), /f-commission\/hooks\/hook\.mjs.*session --tool claude --records/)
  assert.equal(realpathSync(join(p.bot, 'skills', 'f-commission')), realpathSync(join(p.records, '.claude/skills/f-commission')))
  assert.ok(existsSync(join(p.bot, '.claude', 'agents', 'lens-code.md')))
  const soul = readFileSync(join(p.bot, 'SOUL.md'), 'utf8'); assert.doesNotMatch(soul, /\{\{/); assert.ok(soul.includes(`Your project is \`${realpathSync(p.records).replace(/\\/g, '/')}\``)); assert.ok(soul.split('\n').length < 160); assert.ok(soul.includes(`\`${orcaName()} terminal create --title`))
  for (const f of ['WAKE.md', 'FRESH-LOOK.md']) { const t = readFileSync(join(p.home, f), 'utf8'); assert.doesNotMatch(t, /\{\{/, f); assert.ok(t.includes(p.records.split(/[\\/]/).at(-1)), f) }
  assert.ok(soul.includes(`Read ${p.home.replace(/\\/g, '/')}/FRESH-LOOK.md and do what it says.`), 'the prompt for the fresh look names its file')
  assert.equal(readFileSync(join(p.home, 'SOUL.before.md'), 'utf8'), 'the first soul\n')
  assert.deepEqual(p.json(join(p.home, 'crew.json')).repos, [p.cfg.repos[0]])
  assert.equal((await status(o)).ok, true); assert.match(said(), /files: +as installed.*commission: +none bound.*timer: +auto-1\n/s)
})
test('its exit code says whether something is left to do', async () => {
  const run = (...a) => script('setup/setup.mjs', a, { env: { CREW_BOTS_ROOT: root } }), f = join(p.home, 'engine', 'wake.mjs'), was = readFileSync(f)
  assert.equal(run('status').code, 0); writeFileSync(f, `${was}\n`); assert.equal(run('status').code, 1); writeFileSync(f, was)
  const again = ['install', '--records', p.records]; assert.equal(run(...again).code, 0, 'a plan'); let r = run(...again, '--apply'); assert.equal(r.code, 0, r.err); assert.doesNotMatch(r.out, /make its timer/, 'it has one')
  await failing('show', 'runtime unavailable', () => { r = run(...again, '--apply') }); assert.equal(r.code, 1); assert.match(r.out, /Installed|Updated, but for this:/); assert.equal(run('install').code, 2); assert.equal(run('arm').code, 2); assert.equal(run('hold').code, 0); assert.equal(run('resume').code, 0)
})
test('and the hooks of the other two programs', async () => {
  const text = (v) => JSON.stringify(v), cx = p.json(HOOKS.codex).hooks, ag = p.json(HOOKS.agy); assert.deepEqual(Object.keys(ag), ['topping-out-crew']); const g = ag['topping-out-crew']
  assert.deepEqual(Object.keys(cx).sort(), ['PostToolUse', 'PreToolUse', 'SessionStart', 'Stop', 'UserPromptSubmit']); assert.deepEqual(Object.keys(g).sort(), ['PostToolUse', 'PreInvocation', 'PreToolUse', 'SessionStart', 'Stop'])
  // the guard is first, sees every tool, and is reached through the gate, with less time for the guard than for the hook
  assert.match(cx.PreToolUse[0].hooks[0].command, /^node ".*\/crew\/engine\/gate\.mjs" codex$/); assert.equal(cx.PreToolUse[0].matcher, undefined); assert.match(g.PreToolUse[0].hooks[0].command, /^node ".*\/crew\/engine\/gate\.mjs" agy$/); assert.equal(g.PreToolUse[0].matcher, '.*'); for (const h of [cx, g]) assert.equal(h.PreToolUse[0].hooks[0].timeout, 120)
  // Topping Out's own, but for its words hooks: the crew's stand in for those
  assert.match(text(cx), /hook\.mjs\\" session --tool codex/); assert.match(text(cx), /pretool --tool codex/); assert.match(text(g), /posttool --tool agy/); assert.doesNotMatch(text(cx.UserPromptSubmit), /f-commission/); assert.doesNotMatch(text(g.PreInvocation), /f-commission/)
  assert.match(cx.UserPromptSubmit[0].hooks[0].command, /hook\.mjs" prompt --tool codex$/); assert.match(g.PreInvocation[0].command, /hook\.mjs" invocation --tool agy$/)
  for (const h of Object.values(cx).flat().flatMap((e) => e.hooks)) assert.equal(h.commandWindows, h.command)
  // each one runs as written, from a shell
  const at = (command, input) => spawnSync(command, { shell: true, input: text(input), encoding: 'utf8' }); assert.equal(at(cx.PreToolUse[0].hooks[0].command, { session_id: 's', cwd: p.bot, tool_name: 'Bash', tool_input: { command: 'ls' } }).stdout, ''); assert.equal(at(g.PreToolUse[0].hooks[0].command, { conversationId: 's', cwd: p.bot, toolCall: { name: 'run_command', args: { CommandLine: 'ls' } } }).stdout, '{}\n')
  // another group and another hook of the owner's stay
  writeFileSync(HOOKS.agy, text({ mine: { Stop: [] }, ...ag })); const more = p.json(HOOKS.codex); more.hooks.Stop.unshift({ hooks: [{ type: 'command', command: 'say done' }] }); writeFileSync(HOOKS.codex, text(more)); await install({ ...o, records: p.records, apply: true }); said()
  assert.deepEqual(Object.keys(p.json(HOOKS.agy)), ['mine', 'topping-out-crew']); assert.deepEqual(p.json(HOOKS.codex).hooks.Stop.map((e) => e.hooks[0].command.slice(0, 8)), ['say done', cx.Stop[0].hooks[0].command.slice(0, 8)])
  writeFileSync(HOOKS.agy, text(ag)); writeFileSync(HOOKS.codex, text({ hooks: cx }))
})
test('the installed copy works by itself, from its own folder', () => {
  const r = script('../nothing', []); assert.notEqual(r.code, 0)
  const s = JSON.parse(readFileSync(settings, 'utf8')).hooks.PreToolUse[0].hooks[0]
  assert.equal(s.command, 'node'); assert.ok(existsSync(s.args[0]))
})
test('Codex runs them once its owner has approved them', async () => {
  const none = async () => { await assert.rejects(approve(o), /No codex program was found/); await status(o); assert.match(said(), /runs on: +Claude, and can be switched to Antigravity \(agy\)\. Not to Codex \(GPT\) yet: it isn't on this computer/) }
  await none(); const cx = codexStandIn(p.top), n = Object.values(p.json(HOOKS.codex).hooks).flat().length; process.env.CREW_CODEX = JSON.stringify(cx.program); cx.put({ projects: { 'C:/else': { trust_level: 'trusted' } }, state: { other: { enabled: false } } })
  await status(o); assert.match(said(), /Not to Codex \(GPT\) yet: its hooks wait for your approval \(`setup\.mjs approve`\)/)
  const file = readFileSync(HOOKS.codex); rmSync(HOOKS.codex); await assert.rejects(approve(o), /has no hooks for Codex yet: run `setup\.mjs install` again first/); writeFileSync(HOOKS.codex, file)
  const before = cx.settings(); assert.equal((await approve(o)).approved, false); assert.match(said(), new RegExp(`This would approve ${n} of Superintendent's ${n} hooks.*and its folder .*Nothing was approved`, 's')); assert.deepEqual(cx.settings(), before, 'a plan writes nothing')
  writeFileSync(cx.fails, ''); await assert.rejects(approve({ ...o, apply: true }), /Codex said: read-only/); rmSync(cx.fails); assert.deepEqual(cx.settings(), before); said()
  assert.equal((await approve({ ...o, apply: true })).approved, true); said(); assert.deepEqual(Object.keys(cx.settings().projects), ['C:/else', p.bot]); assert.equal(Object.keys(cx.settings().state).length, n + 1)
  await status(o); assert.match(said(), /and can be switched to Codex \(GPT\) and Antigravity \(agy\)\n/); assert.equal((await approve({ ...o, apply: true })).approved, false); assert.match(said(), /already runs Superintendent's/)
  // a hook that changed since has to be approved again, and only the crew's own are
  const f = p.json(HOOKS.codex), was = JSON.stringify(f); f.hooks.Stop[0].hooks[0].timeout = 9; f.hooks.Stop.push({ hooks: [{ type: 'command', command: 'say done' }] }); writeFileSync(HOOKS.codex, JSON.stringify(f)); runsOn('codex')
  assert.equal((await status(o)).ok, false); assert.match(said(), /Codex runs without the guard now: its hooks wait for your approval.*runs on: +Codex \(GPT\), and can be switched to Claude and Antigravity \(agy\)\n/s)
  await approve({ ...o, apply: true }); assert.match(said(), new RegExp(`Approving 1 of Superintendent's ${n} hooks`)); assert.equal(Object.keys(cx.settings().state).length, n + 1); writeFileSync(HOOKS.codex, was); await approve({ ...o, apply: true }); said(); runsOn('claude')
  // installing again says so when that changed a hook, here with a stand-in's word for it
  assert.doesNotMatch(readFileSync(join(p.bot, 'SOUL.md'), 'utf8'), /\{\{/); assert.match(readFileSync(join(p.bot, 'SOUL.md'), 'utf8'), /`node "[^"]+\/setup\/setup\.mjs" approve --apply`/)
  const all = cx.settings(); cx.put({ ...all, state: Object.fromEntries(Object.entries(all.state).slice(0, -2)) }); await install({ ...o, records: p.records, apply: true }); assert.match(said(), /2 of its hooks for Codex changed.*approve --apply` again/); assert.equal(p.json(join(p.home, 'receipt.json')).codex.waiting, 2)
  await approve({ ...o, apply: true }); assert.equal(p.json(join(p.home, 'receipt.json')).codex.waiting, 0); said()
  // approved in Codex itself: that is noted, and there is nothing of it to take back
  const noted = p.json(join(p.home, 'receipt.json')); writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ ...noted, codex: null })); await approve(o); assert.equal(p.json(join(p.home, 'receipt.json')).codex, null)
  await approve({ ...o, apply: true }); assert.deepEqual(p.json(join(p.home, 'receipt.json')).codex, { folder: null, hooks: [], waiting: 0 }); writeFileSync(join(p.home, 'receipt.json'), JSON.stringify(noted)); said(); await install({ ...o, records: p.records, apply: true }); assert.doesNotMatch(said(), /approve/)
  // installing again keeps the note of it, and removing takes it back and leaves the rest
  await install({ ...o, records: p.records, apply: true }); assert.equal(p.json(join(p.home, 'receipt.json')).codex.hooks.length, n); await remove({ ...o }); assert.match(said(), /, its hooks and Codex's approval of them, /)
  await remove({ ...o, apply: true }); assert.match(said(), /Codex: the approval is taken back/); assert.deepEqual(cx.settings(), before); for (const x of Object.values(HOOKS)) assert.equal(existsSync(x), false); assert.equal(existsSync(join(p.bot, '.codex')), false)
  // a folder the owner trusts already stays trusted afterwards; a hook they turned off is theirs to turn on, and what was added is still taken back
  writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n'); await install({ ...o, records: p.records, apply: true }); const key = `${p.bot}/.codex/hooks.json:Stop:0:0`, theirs2 = { projects: { ...before.projects, [p.bot]: { trust_level: 'trusted' } }, state: { ...before.state, [key]: { enabled: false } } }
  cx.put(theirs2); await assert.rejects(approve({ ...o, apply: true }), /Codex still skips 1 of Superintendent's \d+ hooks: turned off/); const note = p.json(join(p.home, 'receipt.json')).codex; assert.deepEqual([note.folder, note.waiting, note.hooks.length], [null, 1, n])
  await status(o); assert.match(said(), /Not to Codex \(GPT\) yet/); await remove({ ...o, apply: true }); assert.deepEqual(cx.settings().projects, theirs2.projects); assert.equal(Object.keys(cx.settings().state).filter((k) => k !== 'other').length, 0); cx.put(before)
  // no codex program, in each way that shows: none by that name, and one that ends at once
  writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n'); await install({ ...o, records: p.records, apply: true }); const path = process.env.PATH, given = process.env.CREW_CODEX
  process.env.CREW_CODEX = '["no-such-program-here"]'; await assert.rejects(approve(o), /No codex program was found/); process.env.CREW_CODEX = JSON.stringify([process.execPath, '-e', 'console.error("bad settings"); process.exit(3)']); await assert.rejects(approve(o), /Codex ended: bad settings/)
  delete process.env.CREW_CODEX; process.env.PATH = process.platform === 'win32' ? join(process.env.SystemRoot, 'System32') : '/nowhere'; try { await assert.rejects(approve(o), /No codex program was found/) } finally { process.env.PATH = path; process.env.CREW_CODEX = given }
  await remove({ ...o, apply: true }); said()
  // Codex gone since: it says so, and removes the rest all the same
  writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n'); await install({ ...o, records: p.records, apply: true }); await approve({ ...o, apply: true }); process.env.CREW_CODEX = '[]'; said(); await remove({ ...o, apply: true }); assert.match(said(), /couldn't be taken back/); assert.equal(existsSync(p.home), false)
  writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n'); await install({ ...o, records: p.records, apply: true }); said()
})
test('installing again changes nothing twice', async () => {
  const link = () => lstatSync(join(p.bot, 'skills', 'f-commission')).birthtimeMs, made = link()
  await install({ ...o, records: p.records, apply: true }); const one = readFileSync(settings, 'utf8'); assert.equal(link(), made, 'a link that is right is left alone, so a running chat never loses it')
  await install({ ...o, records: p.records, apply: true, repos: ['Me/Other'] }); assert.equal(readFileSync(settings, 'utf8'), one)
  assert.equal(readFileSync(join(p.home, 'SOUL.before.md'), 'utf8'), 'the first soul\n')
  await install({ ...o, records: p.records, apply: true }); assert.deepEqual(p.json(join(p.home, 'crew.json')).repos, [p.cfg.repos[0], 'me/other'], 'a repository named by hand is kept'); said()
})
test('an update while the bot works touches only what changed, and leaves no half-written file', async () => {
  const files = [...['shell', 'guard', 'crew', 'hook', 'gate'].map((f) => join(p.home, 'engine', `${f}.mjs`)), join(p.home, 'WAKE.md'), join(p.bot, 'SOUL.md'), settings, ...Object.values(HOOKS)]
  const times = () => files.map((f) => `${f} ${lstatSync(f).mtimeMs}`), before = times(), guard = readFileSync(files[1])
  await install({ ...o, records: p.records, apply: true }); assert.deepEqual(times(), before)
  writeFileSync(files[1], 'old\n'); await install({ ...o, records: p.records, apply: true }); said()
  assert.deepEqual(readFileSync(files[1]), guard); assert.deepEqual(times().filter((_, k) => k !== 1), before.filter((_, k) => k !== 1))
  assert.deepEqual([p.bot, p.home, join(p.home, 'engine')].flatMap((d) => readdirSync(d)).filter((n) => n.endsWith('.tmp')), [])
})
test('the owner\'s own text and hooks are never lost', async () => {
  // their command inside one of the crew's entries stays when the crew's go
  const s = JSON.parse(readFileSync(settings, 'utf8')), mine = s.hooks.PreToolUse[0].hooks[0], own = { type: 'command', command: 'echo mine' }
  const shared = { hooks: { PreToolUse: [{ matcher: 'Bash', hooks: [own, mine] }, { hooks: [mine] }, { matcher: 'Read', hooks: [own] }], Stop: 'not a list'.split(' ') } }
  assert.deepEqual(withHooks(shared, null).hooks, { PreToolUse: [{ matcher: 'Bash', hooks: [own] }, { matcher: 'Read', hooks: [own] }], Stop: ['not', 'a', 'list'] })
  // a SOUL.md they changed is put away under a name of its own, each time
  const soul = join(p.bot, 'SOUL.md'), ours = readFileSync(soul, 'utf8')
  for (const [text, name] of [['my own words\n', 'SOUL.before-2.md'], ['and more\n', 'SOUL.before-3.md']]) { writeFileSync(soul, text); await install({ ...o, records: p.records, apply: true }); assert.ok(said().includes(`kept as crew/${name}`)); assert.equal(readFileSync(join(p.home, name), 'utf8'), text) }
  assert.equal(readFileSync(join(p.home, 'SOUL.before.md'), 'utf8'), 'the first soul\n'); assert.equal(readFileSync(soul, 'utf8'), ours)
})
test('main is what the remote calls it', async () => {
  const at = (...a) => assert.equal(spawnSync('git', ['-C', p.origin, ...a], { encoding: 'utf8' }).status, 0)
  await install({ ...o, records: p.records }); assert.match(said(), /treat a push to main, master as a push to main/)
  at('branch', 'trunk', 'main'); at('symbolic-ref', 'HEAD', 'refs/heads/trunk'); await install({ ...o, records: p.records, apply: true }); assert.match(said(), /treat a push to main, master, trunk as/); assert.deepEqual(p.json(join(p.home, 'crew.json')).main, ['main', 'master', 'trunk'])
  at('symbolic-ref', 'HEAD', 'refs/heads/main'); at('branch', '-D', 'trunk'); await install({ ...o, records: p.records, apply: true, main: ['main', 'master'] }); said()
  p.git('remote', 'add', 'gone', join(p.top, 'no-such.git')); await install({ ...o, records: p.records }); assert.match(said(), /note: gone didn't say what its main branch is called/); p.git('remote', 'remove', 'gone')
})
test('status notices what changed', async () => {
  const f = join(p.home, 'engine', 'guard.mjs'), was = readFileSync(f, 'utf8'), s = readFileSync(settings, 'utf8')
  writeFileSync(f, `${was}\n`); const cut = JSON.parse(s); cut.hooks.PreToolUse.shift(); writeFileSync(settings, JSON.stringify(cut))
  assert.equal((await status(o)).ok, false); assert.match(said(), /changed since the install: guard\.mjs; hooks missing or changed: PreToolUse \(Claude\)/)
  writeFileSync(f, was); writeFileSync(settings, s)
  const g = join(p.records, '.claude', 'skills', 'f-new'); mkdirSync(g); writeFileSync(join(g, 'SKILL.md'), 'x')
  await status(o); assert.match(said(), /1 of the project's skills or inspectors aren't linked/)
  await install({ ...o, records: p.records, apply: true }); assert.ok(existsSync(join(p.bot, 'skills', 'f-new', 'SKILL.md')))
  rmSync(g, { recursive: true }); await install({ ...o, records: p.records, apply: true }); assert.deepEqual(readdirSync(join(p.bot, 'skills')), ['f-commission']); said()
})
test('one timer, looked after by every install', async () => {
  const f = join(p.home, 'receipt.json'), n = (verb) => orca.calls().filter((c) => c[1] === verb).length, again = () => install({ ...o, records: p.records, apply: true }), id = () => p.json(f).automation?.id ?? null, set = (automation) => writeFileSync(f, JSON.stringify({ ...p.json(f), automation }))
  session(); let made = n('create'); assert.equal((await again()).left, 0); assert.equal(n('create'), made); assert.match(said(), /\nUpdated\. Superintendent goes on in the chat it has\./)
  // Orca is asked, not only the crew's own note: switched off, no answer, or deleted there
  writeFileSync(join(p.top, 'switched-off'), ''); assert.equal((await again()).left, 1); assert.match(said(), /timer is switched off in Orca: switch it on there/); rmSync(join(p.top, 'switched-off'))
  await failing('show', 'runtime unavailable', async () => assert.equal((await again()).left, 1)); assert.match(said(), /Orca didn't say whether the timer auto-1 is still there: runtime unavailable.*Run this again/s); assert.deepEqual([id(), n('create')], ['auto-1', made])
  await failing('show', 'Automation not found.', async () => assert.equal((await again()).left, 1)); assert.match(said(), /kept another check command than the one asked for/); assert.equal(id(), null, 'made again, and that couldn\'t be read back'); await again(); assert.equal(id(), 'auto-1'); said()
  writeFileSync(join(p.top, 'kept.json'), '"mangled"'); set(null); await again(); assert.match(said(), /kept another check command.*removed again/s); assert.equal(id(), null)
  await failing('remove', 'runtime unavailable', again); assert.match(said(), /left in place and must be removed by hand \(auto-1\)/); assert.equal(id(), 'auto-1', 'and it is not forgotten'); set(null); writeFileSync(join(p.top, 'kept.json'), 'null')
  await failing('create', 'runtime unavailable', again); assert.match(said(), /Orca didn't make the timer: runtime unavailable.*never a second one/s); assert.equal(id(), null)
  writeFileSync(join(p.top, 'no-id'), ''); assert.equal((await again()).left, 1); assert.match(said(), /Orca didn't make the timer/, 'it said yes, and named none'); assert.equal(id(), null); rmSync(join(p.top, 'no-id'))
  // a check that doesn't run would never wake anyone
  made = n('create'); mkdirSync(join(p.home, 'HOLD')); await again(); assert.match(said(), /The wake check doesn't run/); assert.equal(n('create'), made); rmSync(join(p.home, 'HOLD'), { recursive: true })
  // one an earlier version made for a single chat: right while the commission is bound to that chat, and made anew once it isn't
  set({ id: 'auto-0', chat: 'chat-1' }); p.bind(); session(); await again(); assert.equal(id(), 'auto-0'); said(); session({ chat: 'chat-2' }); await status(o); assert.match(said(), /timer: +auto-0, but it points at another chat: run install again/)
  await failing('remove', 'runtime unavailable', again); assert.equal(id(), 'auto-0', 'one that is still there is not forgotten'); assert.match(said(), /Orca didn't remove the old timer: runtime unavailable/)
  await again(); assert.equal(id(), 'auto-1'); assert.equal(p.json(f).automation.chat, undefined); assert.deepEqual(orca.calls().slice(-4).map((c) => c[1]), ['show', 'remove', 'create', 'show']); said(); session()
})
test('a new chat is opened once, and never under a chat that has the crew already', async () => {
  const st = join(p.home, 'state'), n = () => orca.calls().filter((c) => c[1] === 'new-chat').length, again = () => install({ ...o, records: p.records, apply: true }); let was = n()
  await again(); assert.equal(n(), was); assert.doesNotMatch(said(), /new chat/); rmSync(st, { recursive: true })
  await failing('new-chat', 'bot_chat_close_failed', async () => assert.equal((await again()).left, 1)); assert.match(said(), /Open a new chat with Superintendent yourself, so that it starts with these files \(Orca said: bot_chat_close_failed\)/)
  await failing('look-around', 'nope', async () => assert.equal((await again()).left, 1)); assert.match(said(), /Switch "Look around" off yourself, in its settings under Schedule \(Orca said: nope\)/); was = n(); session(); await again(); assert.equal(n(), was); said()
})
test('status says how merging is read, and what waits for the owner', async () => {
  await status(o); assert.match(said(), /merging: +covered by the grant.*for you: +nothing waits/s)
  p.commission(['wait', 'held', '--job', '7', '--pr', '42', '--deferral', 'x', '--answer-in', 'chat']); await status(o); assert.match(said(), /for you: +1 \(held PR #42\)/)
  const was = readFileSync(p.record, 'utf8'); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(was), waiting: [] })); await status(o); assert.match(said(), /1 \(held PR #42, gone from the record without an answer\)/)
  writeFileSync(p.record, '{'); await status(o); assert.match(said(), /merging: +can't be told.*for you: .*can't be read/s); writeFileSync(p.record, was)
  // one that is closed, and the next one drafted
  const c = JSON.parse(was), dir = join(p.records, 'foreman', 'commissions', 'later'); mkdirSync(dir); writeFileSync(join(dir, 'COMMISSION.json'), JSON.stringify({ ...c, slug: 'later', state: 'ready' })); await status(o); assert.doesNotMatch(said(), /next: /)
  writeFileSync(p.record, JSON.stringify({ ...c, closed: { met: true, at: '2026-01-11T00:00:00Z', next: 'later' } })); await status(o); assert.match(said(), /\nnext: +later is drafted to come after demo, and waits for your go\n/); rmSync(dir, { recursive: true }); writeFileSync(p.record, was)
  p.commission(['clear', '--id', '1']); rmSync(join(p.home, 'open.json')); before = shot().filter((l) => !l.includes('.active.json'))      // this test wrote in the project itself
})
test('without an orca program it still installs, and says what that means', async () => {
  const f = join(p.home, 'crew.json'), r = join(p.home, 'receipt.json'), kept = p.json(r); writeFileSync(r, JSON.stringify({ ...kept, automation: null }))
  process.env.CREW_ORCA = '[]'; try { assert.equal((await install({ ...o, records: p.records, apply: true })).left, 1) } finally { process.env.CREW_ORCA = JSON.stringify(orca.program) }
  assert.match(said(), /no orca program was found, so alerts stay in the log.*No `orca(-ide)?` command was found\. Switch it on in Orca's settings/s); assert.equal(p.json(f).orca, null); await status(o); assert.match(said(), /timer: +not made: run install again/)
  await install({ ...o, records: p.records, apply: true }); assert.equal(p.json(r).automation.id, 'auto-1'); said()
})
test('status says when the check has gone quiet', async () => {
  const f = join(p.home, 'log', 'last-check.json'); mkdirSync(join(p.home, 'log'), { recursive: true }); const line = (min) => writeFileSync(f, JSON.stringify({ at: new Date(Date.now() - min * 60000).toISOString(), outcome: 'busy', why: 'it is working' }))
  line(5); await status(o); assert.doesNotMatch(said(), /over 30 minutes ago/); line(45); await status(o); assert.match(said(), /over 30 minutes ago: is Orca open/); rmSync(f)
})
test('hold and resume', async () => {
  hold({ ...o, why: 'on holiday' }); await status(o); assert.match(said(), /hold: +on: on holiday/); resume(o); await status(o); assert.match(said(), /hold: +off/)
})
test('one bot, one project', async () => {
  const f = join(p.home, 'receipt.json'), r = p.json(f); writeFileSync(f, JSON.stringify({ ...r, records: 'C:/elsewhere' }))
  await assert.rejects(install({ ...o, records: p.records, apply: true }), /is set up for C:\/elsewhere/); writeFileSync(f, JSON.stringify(r))
})
test('a bot renamed in Orca is still found, and goes by its new name', async () => {
  const f = join(p.bot, 'bot.json'), was = readFileSync(f, 'utf8'); writeFileSync(f, JSON.stringify({ ...JSON.parse(was), name: 'Night shift' }))
  assert.equal(findBot(undefined, root).folder, p.bot); await status(o); assert.match(said(), /bot: +Night shift/)
  const c = loadConfig(p.home), a = timerArgs(c); assert.deepEqual([c.bot, a[a.indexOf('--bot') + 1]], ['Night shift', 'Night shift'])
  writeFileSync(f, '{'); assert.equal(loadConfig(p.home).bot, 'Superintendent', 'while Orca writes that file'); writeFileSync(f, was)
  // with no crew in any bot, the name decides
  const other = join(p.top, 'bots-2'); mkdirSync(join(other, 'kit'), { recursive: true }); writeFileSync(join(other, 'kit', 'bot.json'), '{"id":"b-2","name":"Kit"}')
  assert.throws(() => findBot(undefined, other), /no bot called Superintendent.*bots here: Kit/); assert.equal(findBot('kit', other).bot.id, 'b-2')
  mkdirSync(join(other, 'kit', 'crew')); writeFileSync(join(other, 'kit', 'crew', 'receipt.json'), '{}'); assert.equal(findBot(undefined, other).bot.id, 'b-2', 'the one the crew is in, whatever its name')
})
test('installing again keeps the timer, so that there is never a second one', async () => {
  const f = join(p.home, 'receipt.json'), was = p.json(f).automation; assert.equal(was.id, 'auto-1'); await install({ ...o, records: p.records, apply: true }); assert.deepEqual(p.json(f).automation, was); assert.match(said(), /To switch it to Codex \(GPT\) one day, run `setup\.mjs approve --apply` once first/)
})
test('removing it takes away what it made, and nothing else', async () => {
  const mine = join(p.bot, '.claude', 'rules', 'project-rules.md'); mkdirSync(join(mine, '..'), { recursive: true }); writeFileSync(mine, 'Mine, since.\n')
  assert.equal((await remove(o)).removed, false); assert.match(said(), /would remove the timer auto-1.*Nothing was removed/s); assert.ok(existsSync(p.home))
  await failing('remove', 'runtime unavailable', () => assert.rejects(remove({ ...o, apply: true }), /didn't remove the timer \(runtime unavailable\), so nothing was removed/)); assert.ok(existsSync(join(p.bot, 'skills', 'f-commission')))
  said(); assert.equal((await remove({ ...o, apply: true })).removed, true); assert.deepEqual(orca.calls().at(-1).slice(0, 3), ['automations', 'remove', 'auto-1']); assert.doesNotMatch(said(), /Codex/, 'nothing was approved there')
  assert.deepEqual(JSON.parse(readFileSync(settings, 'utf8')), theirs); assert.equal(readFileSync(join(p.bot, 'SOUL.md'), 'utf8'), 'the first soul\n')
  assert.deepEqual(['SOUL.before.md', 'SOUL.before-2.md'].map((f) => readFileSync(join(p.bot, f), 'utf8')), ['my own words\n', 'and more\n'], 'their other texts are kept beside it'); for (const f of ['SOUL.before.md', 'SOUL.before-2.md']) rmSync(join(p.bot, f))
  assert.equal(existsSync(p.home), false); assert.deepEqual(readdirSync(join(p.bot, 'skills')), []); assert.equal(existsSync(join(p.bot, '.claude', 'agents')), false)
  assert.equal(readFileSync(mine, 'utf8'), 'Mine, since.\n', 'a file of theirs where its copy of the rules was'); rmSync(join(mine, '..'), { recursive: true })
  rmSync(p.active, { force: true }); assert.deepEqual(shot(), before, 'the project is as it was'); said()
})
test('a timer already gone from Orca doesn\'t hold up the removal, and a bot with no crew files says so', async () => {
  assert.throws(() => hold(o), /isn't set up yet/)
  await install({ ...o, records: p.records, apply: true }); const f = join(p.home, 'receipt.json'); writeFileSync(f, JSON.stringify({ ...p.json(f), automation: { id: 'auto-9', chat: 'c' } }))
  await failing('remove', 'Automation not found.', async () => assert.equal((await remove({ ...o, apply: true })).removed, true)); said()
  // changed since: it stays as it is, and the one from before the crew is kept beside it
  await install({ ...o, records: p.records, apply: true }); writeFileSync(join(p.bot, 'SOUL.md'), 'changed\n'); said(); await remove({ ...o, apply: true }); assert.match(said(), /stays as it is.*1 other text of yours.*is kept beside it/s)
  assert.deepEqual(['SOUL.md', 'SOUL.before.md'].map((f) => readFileSync(join(p.bot, f), 'utf8')), ['changed\n', 'the first soul\n']); rmSync(join(p.bot, 'SOUL.before.md'))
  // and where there was none, none is left
  rmSync(join(p.bot, 'SOUL.md')); await install({ ...o, records: p.records, apply: true }); said(); await remove({ ...o, apply: true }); assert.match(said(), /SOUL\.md: removed \(Orca writes a fresh one\)/); assert.equal(existsSync(join(p.bot, 'SOUL.md')), false); writeFileSync(join(p.bot, 'SOUL.md'), 'the first soul\n')
})
test('a Topping Out whose hooks have changed shape is refused', async () => {
  const f = join(p.records, '.claude/skills/f-commission/hooks/hook.mjs'), off = `${f}.off`; renameSync(f, off)
  writeFileSync(f, 'export const configFor = () => ({ hooks: { SessionStart: [] } })\n'); const r = script('setup/setup.mjs', ['install', '--records', p.records, '--apply'], { env: { CREW_BOTS_ROOT: root } })
  rmSync(f); renameSync(off, f); assert.equal(r.code, 2); assert.match(r.err, /its hooks have another shape/); assert.equal(existsSync(p.home), false)
})
test('deleting the bot\'s whole folder leaves the project alone', async () => {
  await install({ ...o, records: p.records, apply: true })
  rmSync(p.bot, { recursive: true, force: true }); assert.deepEqual(shot(), before)
})
test('every skill and file the bot is told to use is in the package', () => {
  const top = join(import.meta.dirname, '..', '..', '..'), here = (f) => existsSync(join(top, f)); let seen = 0
  for (const f of ['SOUL.md', 'WAKE.md', 'FRESH-LOOK.md']) {
    const text = readFileSync(join(import.meta.dirname, '..', 'bot', f), 'utf8')
    for (const [, name] of text.matchAll(/`\/(f-[a-z-]+)/g)) { seen++; assert.ok(here(`skills/${name}/SKILL.md`), `${f} names /${name}`) }
    for (const [, name] of text.matchAll(/foreman\/method\/([\w./-]+\.\w+)/g)) { seen++; assert.ok(here(name), `${f} names ${name}`) }
  }
  assert.ok(seen > 8, `only ${seen} names found`)
  assert.match(readFileSync(join(top, 'skills/f-plancheck/SKILL.md'), 'utf8'), /^### Unattended/m)   // SOUL.md sends the bot to that part
  // before the go there is no money limit, so the plan check may use no reader that costs money: the bot is told so, and the option is there
  assert.match(readFileSync(join(import.meta.dirname, '..', 'bot', 'SOUL.md'), 'utf8'), /There is no money limit yet[^\n]*`--no-openrouter-fallback`/)
  assert.match(readFileSync(join(top, 'skills/f-plancheck/plancheck-dispatch.mjs'), 'utf8'), /hasFlag\("no-openrouter-fallback"\)/)
})
test('the command line', () => {
  assert.equal(script('setup/setup.mjs', []).code, 2)
  const r = script('setup/setup.mjs', ['status', '--bot', 'Nobody'], { env: { CREW_BOTS_ROOT: root } }); assert.equal(r.code, 2); assert.match(r.err, /^setup: Orca has no bot called Nobody/)
})
