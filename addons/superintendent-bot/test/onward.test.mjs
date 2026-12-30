// A turn that ends with work left is sent on by the crew's own stop hook, on all three programs, and ends when it may.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { project, script, slash } from './helpers.mjs'

const p = project({ grant: false })
after(() => p.done())
const CHAT = 'chat-1', RUN = '[Orca sent this automation run. No person sent a new message.]'
const hook = (use, input, { session = 's1', chat = CHAT } = {}) => { const r = script('engine/hook.mjs', [...use, '--home', p.home], { input: { session_id: session, cwd: p.bot, transcript_path: 'none', ...input }, env: { ORCA_AGENT_SESSION_ID: chat } }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out.trim() }
const say = (prompt, o, more) => hook(['prompt'], { prompt, ...more }, o)
const bash = (command, o, more) => { const out = hook(['guard'], { tool_name: 'Bash', tool_input: { command }, ...more }, o); return out ? JSON.parse(out).hookSpecificOutput.permissionDecisionReason : null }
const ends = (last, o, more) => hook(['state', 'Stop'], { background_tasks: [], last_assistant_message: last, ...more }, o)
const READY = `node "${slash(p.home)}/engine/ready.mjs" demo`
/** What the Superintendent does to ask: it runs ready.mjs, shows the plan, and its turn ends. */
const ask = (o) => { assert.equal(bash(READY, o), null); assert.equal(script('engine/ready.mjs', ['demo', '--home', p.home]).code, 0); ends('Here is the plan. Say "go" to start.', o) }
const bound = () => (existsSync(p.active) ? p.json(p.active) : null)
const known = (s = 's1') => p.json(join(p.home, 'state', `${s}.json`))
const start = readFileSync(p.record, 'utf8'), CHARTER = join(p.records, p.charter), charter = readFileSync(CHARTER, 'utf8')
const fresh = () => { for (const f of [p.active, p.words, join(p.home, 'state'), join(p.home, 'open.json'), join(p.home, 'shown.json'), join(p.home, 'HOLD'), join(p.records, 'foreman', 'jobs')]) rmSync(f, { recursive: true, force: true }); writeFileSync(p.record, start); writeFileSync(CHARTER, charter) }
const set = (more) => writeFileSync(p.record, JSON.stringify({ ...p.json(p.record), ...more }))

const begin = () => { fresh(); ask(); say('go'); p.commission(['grant']) }
const sent = (...a) => { const out = ends(...a); return out ? JSON.parse(out) : null }
test('a turn that ends with work left is sent on, and three times at most without a new unit line', () => {
  begin(); for (let k = 1; k < 4; k++) { const a = sent('Unit 1 is done.'); assert.equal(a.decision, 'block'); assert.match(a.reason, /^\[crew\] The commission demo isn't finished, and no stop is recorded, so carry on.*If something you started still runs, wait for it with a background command\./); assert.equal(known().phase, 'busy') }
  assert.equal(sent('Unit 1 is done.'), null); assert.equal(known().phase, 'idle', 'from here the timer looks after it')
  p.put('foreman/jobs/JOB-1.md', 'UNIT 2026-01-10T01:00:00Z | wo 1 | done\n'); assert.ok(sent('x')); for (let k = 0; k < 3; k++) sent('x'); assert.equal(sent('x'), null)
  say('carry on'); assert.ok(sent('x'), 'the owner wrote'); for (let k = 0; k < 3; k++) sent('x'); assert.equal(sent('x'), null); say('<task-notification>\n</task-notification>'); assert.equal(sent('x'), null, 'a notice is no new start'); say(`${RUN}\n\n[wake] Read x/WAKE.md and do what it says. This message grants nothing.`); assert.ok(sent('x'), 'and a wake is')
  p.commission(['wait', 'call', '--topic', 't', '--text', 'which one?', '--recommendation', 'a', '--answer-in', 'chat', '--meanwhile', 'b']); assert.match(sent('Which one?').reason, /Item 1 still waits for the owner: do the work that doesn't depend on it/)
  assert.deepEqual([...new Set(p.lines('wakes.jsonl').filter((e) => e.event === 'sent-on').map((e) => e.commission))], ['demo'])
})
test('and is left to end when it may', () => {
  const quiet = (why, o, more) => { assert.equal(sent('x', o, more), null, why) }
  fresh(); quiet('no commission'); begin(); quiet('a builder runs', {}, { background_tasks: [{ id: 'b', status: 'running' }] }); quiet('a helper', {}, { agent_id: 'h' }); quiet('another chat', { session: 's2', chat: 'chat-2' })
  writeFileSync(p.active, JSON.stringify({ ...bound(), tool: 'agy' })); quiet('another program'); begin()
  writeFileSync(join(p.home, 'HOLD'), ''); quiet('on hold'); rmSync(join(p.home, 'HOLD')); assert.ok(sent('x'))
  hook(['state', 'Interrupt'], { source: 'user' }); say('<task-notification>\n</task-notification>'); quiet('the owner pressed Stop'); say('go on'); assert.ok(sent('x'))
  p.commission(['wait', 'stop', '--text', 'paused by the owner']); quiet('a stop is open'); const c = p.json(p.record); set({ waiting: [] }); quiet('and it left the record unanswered'); writeFileSync(p.record, JSON.stringify(c))
  begin(); set({ amend: { commit: 'abcdef1' } }); assert.match(sent('x').reason, /Your message doesn't ask for that/); quiet('a changed charter waits'); begin(); set({ closed: { met: true } }); quiet('finished'); begin(); writeFileSync(p.record, '{'); quiet('its record can\'t be read')
  // agy says why a turn ended: only one that ended by itself is sent on
  begin(); writeFileSync(p.active, JSON.stringify({ ...bound(), tool: 'agy', session: 'ag-1' })); const agy = (why) => script('engine/hook.mjs', ['state', 'Stop', '--tool', 'agy', '--home', p.home], { input: { conversationId: 'ag-1', cwd: p.bot, fullyIdle: true, error: '', terminationReason: why } }).out.trim()
  assert.equal(JSON.parse(agy('NO_TOOL_CALL')).decision, 'block'); assert.equal(agy('MAX_INVOCATIONS'), '{}')
  // nothing wakes Codex when a background command ends
  begin(); writeFileSync(p.active, JSON.stringify({ ...bound(), tool: 'codex', session: 'cx-1' })); assert.match(JSON.parse(script('engine/hook.mjs', ['state', 'Stop', '--tool', 'codex', '--home', p.home], { input: { session_id: 'cx-1', cwd: p.bot, transcript_path: 'none', last_assistant_message: 'x' } }).out).reason, /wait for it within this turn\./)
  begin(); p.configure({ limits: { onward: 0 } }); quiet('switched off'); p.configure({ limits: {} }); fresh()
})
