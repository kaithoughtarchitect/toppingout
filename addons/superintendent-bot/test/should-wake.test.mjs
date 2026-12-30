import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { appendFileSync, cpSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, utimesSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, project, script, standIn } from './helpers.mjs'

const p = project()
after(() => p.done())
const ago = (min) => new Date(Date.now() - min * 60000).toISOString().replace(/\.\d+Z/, 'Z')
const orca = standIn(p.top, 'orca', "(a) => a[2] === 'add' ? { ok: true, result: { item: { number: 12 } } } : { ok: true }")
p.configure({ orca: orca.program })
const check = (args = [], env = {}) => script('engine/should-wake.mjs', [...args, '--home', p.home], { env: { ORCA_AGENT_SESSION_ID: 'chat-1', ...env } })
const chat = (over = {}) => { mkdirSync(join(p.home, 'state'), { recursive: true }); writeFileSync(join(p.home, 'state', 's1.json'), JSON.stringify({ session: 's1', chat: 'chat-1', phase: 'idle', at: ago(20), pid: process.pid, background: 0, ...over })) }
const wakes = () => p.lines('wakes.jsonl')
const last = () => p.json(join(p.home, 'log', 'last-check.json'))
const unit = (min) => p.put('foreman/jobs/JOB-1.md', `UNIT ${ago(min)} | wo 1 | done\n`)
/** The owner answered: the guard let the clear through and wrote it down, and the tool ran. */
const clear = (id) => { appendFileSync(join(p.home, 'log', 'guard.jsonl'), JSON.stringify({ at: ago(0), act: 'answer', slug: 'demo', id }) + '\n'); p.commission(['clear', '--id', String(id)]) }

test('nothing bound: no wake, one line in the log however often it looks', () => {
  for (let k = 0; k < 2; k++) assert.deepEqual([check().code, last().outcome], [3, 'none'])
  assert.equal(wakes().length, 1); assert.equal(check().err, '')
})
test('work left and nothing waiting: it wakes, and says why in the log', () => {
  p.bind('s1', p.commit, ago(600)); chat()
  assert.equal(check(['--dry']).code, 0); assert.equal(wakes().length, 1, 'a dry run writes nothing')
  const r = check(); assert.equal(r.code, 0); assert.match(r.out, /^wake: its turn ended with work left/)
  const w = wakes().at(-1); assert.deepEqual([w.event, w.count, w.commission], ['wake', 1, 'demo'])
})
test('the transcript counts as a sign of life', () => {
  const t = join(p.top, 't.jsonl'); writeFileSync(t, 'x'); chat({ transcript: t, at: ago(100) })
  assert.deepEqual([check().code, last().outcome], [3, 'resting'])
  const old = new Date(Date.now() - 40 * 60000); utimesSync(t, old, old)
  assert.equal(check().code, 0)
})
test('a wake counts until a new unit line comes, whatever time is written on it', () => {
  chat({ at: ago(100) }); assert.equal(wakes().filter((w) => w.event === 'wake').length, 2)
  assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 3)
  unit(0); chat({ at: ago(20) }); assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 1)
  chat({ at: ago(100) }); assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 2, 'no new one since that wake')
  for (const min of [-70, 500, -70]) { unit(min); chat({ at: ago(20) }); assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 1, 'an hour ahead, or long ago: it is new') }
  p.put('foreman/jobs/JOB-1.md', 'UNIT <time> | a template\nUNIT 2026-01-10 | a day is enough\n'); chat({ at: ago(20) }); assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 1)
  chat({ at: ago(20), owner_at: ago(0) }); assert.equal(check().code, 0); assert.equal(wakes().at(-1).count, 1, 'and so is a word from the owner')
})
test('after three that moved nothing it records a stop with the real tool, and tells the owner once', () => {
  rmSync(join(p.records, 'foreman/jobs/JOB-1.md')); for (const min of [20, 40, 100]) { chat({ at: ago(min) }); assert.equal(check().code, 0) } chat({ at: ago(100) })
  p.configure({ python: 'no-such-python' }); const bad = check(); assert.equal(bad.code, 2); assert.match(bad.err, /the stop couldn't be recorded/); assert.equal(orca.calls().length, 0); p.configure({ python: p.python })
  const r = check(); assert.equal(r.code, 3); assert.match(r.out, /^gave-up/)
  const w = p.json(p.record).waiting; assert.equal(w.length, 1); assert.equal(w[0].kind, 'stop'); assert.match(w[0].text, /woken 3 times/)
  const calls = orca.calls(); assert.deepEqual(calls.map((c) => c.slice(0, 3).join(' ')), ['bot item add', 'bot item set'])
  assert.deepEqual(calls[1].slice(3, 7), ['12', '--status', 'needs-you', '--comment'])
  assert.deepEqual([check().code, last().outcome], [3, 'waiting']); assert.equal(orca.calls().length, 2)
  assert.match(calls[1][7], /^The Superintendent is stopped until you answer in its chat: The timer stopped waking this session: woken 3 times with no new unit line/)
  // its record put back to an older version: the stop still holds
  const now = readFileSync(p.record, 'utf8'); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(now), waiting: [] })); assert.deepEqual([check().code, last().outcome], [3, 'waiting']); writeFileSync(p.record, now)
  // answered: the item in Orca is closed too, once
  clear(w[0].id); chat({ owner_at: ago(0), typed_at: ago(0) }); assert.equal(check().code, 0); assert.deepEqual(orca.calls().at(-1).slice(0, 6), ['bot', 'item', 'set', '12', '--status', 'done']); check(); assert.equal(orca.calls().length, 3)
})
test('an open question is shown to the owner after a while, and does not stop the waking', () => {
  const n = orca.calls().length
  p.commission(['wait', 'call', '--topic', 't', '--text', 'which one?', '--recommendation', 'a', '--answer-in', 'chat', '--meanwhile', 'b'])
  const set = (min) => { const c = p.json(p.record); c.waiting[0].at = ago(min); writeFileSync(p.record, JSON.stringify(c)); rmSync(join(p.home, 'open.json'), { force: true }) }
  set(5); chat({ owner_at: ago(0) }); const r = check(); assert.equal(r.code, 0); assert.match(r.out, /still open for the owner/); assert.equal(orca.calls().length, n)
  set(15); check(); assert.equal(orca.calls().length, n + 2); assert.match(orca.calls().at(-1)[7], /needs your answer, in its chat: which one\?/); assert.deepEqual(orca.calls().at(-2).slice(2, 5), ['add', '--title', 'Question: which one?']); check(); assert.equal(orca.calls().length, n + 2)
  clear(p.json(p.record).waiting[0].id); check(); assert.deepEqual(orca.calls().at(-1).slice(3, 6), ['12', '--status', 'done'])
})
test('the crew on hold', () => {
  writeFileSync(join(p.home, 'HOLD'), 'going on holiday\n'); chat({ owner_at: ago(0) })
  assert.deepEqual([check().code, last().why], [3, 'it is on hold: going on holiday']); rmSync(join(p.home, 'HOLD'))
})
test('a wake that landed in a cleared chat stops the waking', () => {
  writeFileSync(join(p.home, 'log', 'wakes.jsonl'), JSON.stringify({ at: ago(5), event: 'woken', session: 's2', bound: false }) + '\n')
  const n = orca.calls().length
  chat({ owner_at: ago(0) }); assert.deepEqual([check().code, last().outcome], [3, 'unbound']); assert.equal(orca.calls().length, n + 2)
  assert.equal(check().code, 3); assert.equal(orca.calls().length, n + 2, 'told once')
  p.bind('s2', p.commit, ago(1)); chat(); assert.equal(check().code, 3); assert.equal(last().outcome, 'other')
  p.bind('s1', p.commit, ago(1))
})
test('a fault is told apart from a no: exit 2, and the owner hears after three', () => {
  const hook = join(p.records, '.claude/skills/f-commission/hooks/hook.mjs'); renameSync(hook, `${hook}.off`)
  const n = orca.calls().length
  const a = check(); assert.equal(a.code, 2); assert.match(a.err, /^\[crew\] the wake check couldn't tell: .*commission skill isn't at/); assert.equal(a.err.trim().split('\n').length, 1)
  writeFileSync(join(p.home, 'HOLD'), ''); assert.equal(check().code, 3, 'on hold, nothing is looked at'); rmSync(join(p.home, 'HOLD')); check()
  check(); assert.equal(orca.calls().length, n); check(); assert.equal(orca.calls().length, n + 2); check(); assert.equal(orca.calls().length, n + 2)
  assert.equal(wakes().filter((e) => e.event === 'fault' && /commission skill/.test(e.why)).length, 2, 'one line for each run of the same fault')
  renameSync(`${hook}.off`, hook); check(); assert.equal(last().faults, 0)
})
test('files that can\'t be read are faults, never "nothing open"', () => {
  const was = readFileSync(p.record, 'utf8'); writeFileSync(p.record, '{'); assert.equal(check().code, 2); writeFileSync(p.record, was)
  const a = readFileSync(p.active, 'utf8'); writeFileSync(p.active, '{'); assert.equal(check().code, 2); writeFileSync(p.active, a)
  const c = readFileSync(join(p.home, 'crew.json'), 'utf8'); writeFileSync(join(p.home, 'crew.json'), c.replace('"version":1', '"version":7')); assert.match(check().err, /version 7/); writeFileSync(join(p.home, 'crew.json'), c)
})
test('an alert Orca doesn\'t take is kept in the log', () => {
  const bad = standIn(p.top, 'orca2', "() => ({ err: 'runtime unavailable' })"); p.configure({ orca: bad.program })
  chat({ phase: 'failed', error: 'billing_error' }); assert.equal(check().code, 3); assert.equal(last().outcome, 'owner')
  assert.deepEqual(wakes().slice(-2).map((e) => e.event), ['alert', 'alert-not-shown']); assert.match(wakes().at(-1).why, /runtime unavailable/)
  assert.ok(existsSync(join(p.home, 'alerts.json')))
  const tries = () => wakes().filter((e) => e.event === 'alert-not-shown').length, n = tries(); for (let k = 0; k < 4; k++) check(); assert.equal(tries(), n + 2, 'tried three times in all')
  assert.equal(wakes().filter((e) => e.event === 'alert' && /billing/.test(e.text)).length, 1, 'and written down once')
  // it was made, but not moved to "Needs you": the same item is tried again, never a second one
  rmSync(join(p.home, 'alerts.json')); const half = standIn(p.top, 'orca3', "(a) => a[2] === 'add' ? { item: { number: 7 } } : { err: 'busy' }"); p.configure({ orca: half.program }); check(); check()
  assert.deepEqual(half.calls().map((c) => c.slice(2, 4).join(' ')), ['add --title', 'set 7', 'set 7'])
})
test('a check that is itself broken never looks like "no wake"', () => {
  const home = join(p.top, 'broken'); cpSync(join(REPO, 'engine'), join(home, 'engine'), { recursive: true }); writeFileSync(join(home, 'engine', 'wake.mjs'), 'broken(')
  const r = spawnSync(process.execPath, [join(home, 'engine', 'should-wake.mjs')], { encoding: 'utf8' }); assert.ok(![0, 3].includes(r.status)); assert.ok(r.stderr)
})
// ---------- on Codex and agy, and switched between them ----------
/** Orca, with this chat as it lists it: its last turn, the plans, and the items it is given. */
const lists = (over = {}, { plans = {}, others = [] } = {}) => {
  const chats = [{ id: 'chat-1', self: true, home: true, lastTurn: { state: 'open', at: Date.now() }, ...over }, ...others], rateLimits = Object.fromEntries(Object.entries(plans).map(([k, used]) => [k, { status: 'ok', session: { usedPercent: used, resetsAt: Date.now() + 3600000 }, weekly: null }]))
  const o = standIn(p.top, `orca-${Math.random().toString(36).slice(2)}`, `(a) => a[1] === 'chats' ? ${JSON.stringify({ result: { chats } })} : a[0] === 'account' ? ${JSON.stringify({ result: { rateLimits } })} : a[2] === 'add' ? { item: { number: 31 } } : { ok: true }`)
  p.configure({ orca: o.program }); return { calls: () => o.calls().map((c) => c.slice(0, 3).join(' ')), told: () => o.calls().filter((c) => c[2] === 'set').map((c) => c[7]) }
}
const state = () => p.json(join(p.home, 'state', 's1.json'))
const agent = (name) => writeFileSync(join(p.bot, 'bot.json'), JSON.stringify({ id: 'b-1', name: 'Superintendent', agent: name }))
const fresh = (tool, over) => { rmSync(join(p.home, 'state'), { recursive: true, force: true }); rmSync(join(p.home, 'log'), { recursive: true, force: true }); rmSync(join(p.home, 'alerts.json'), { force: true }); writeFileSync(join(p.home, 'receipt.json'), '{"codex":{"hooks":[]}}'); p.bind('s1', p.commit, ago(600), tool); chat({ tool, pid: undefined, owner_at: ago(500), typed_at: ago(500), ...over }) }
const settled = (outcome, min = 20) => ({ lastTurn: { state: 'settled', at: Date.now() - min * 60000, ...(outcome && { outcome }) } })

test('a turn on GPT or Gemini that no hook ended: Orca says how it did', () => {
  for (const [tool, name] of [['codex', 'codex'], ['agy', 'antigravity']]) {
    agent(name)
    const ends = (row, plans) => { fresh(tool, { phase: 'busy', at: ago(30) }); const o = lists(row, { plans }), r = check(); return [r.code, last().outcome, state().phase, o] }
    assert.deepEqual(ends({}).slice(0, 3), [3, 'busy', 'busy'], 'it runs')
    assert.deepEqual(ends(settled('success')).slice(0, 3), [0, 'wake', 'idle']); assert.deepEqual(ends(settled('success', 5)).slice(0, 3), [3, 'resting', 'idle']); assert.deepEqual(ends(settled('superseded')).slice(0, 3), [0, 'wake', 'idle'])
    assert.deepEqual(ends(settled('cancellation')).slice(0, 3), [3, 'interrupted', 'idle']); assert.ok(state().stopped_at); const again = lists(settled('success')); assert.equal(check().code, 3); assert.equal(last().outcome, 'interrupted'); assert.ok(!again.calls().includes('bot chats --bot'), 'asked once')
    for (const died of ['interruption', 'unconfirmed', undefined]) { assert.deepEqual(ends(settled(died)).slice(0, 3), [0, 'wake', 'cut'], String(died)); assert.match(last().why, /ended in the middle of a turn/) }
    assert.deepEqual(ends(settled('failure'), { [name]: 60 }).slice(0, 3), [0, 'wake', 'failed']); assert.match(last().why, /ended on an error \(unknown\)/)
    const full = ends(settled('failure'), { [name]: 100, claude: 12 }); assert.deepEqual(full.slice(0, 3), [3, 'limit', 'failed']); assert.match(full[3].told()[0], /has used up its .* plan until .*switch its chat to another program \(Claude, 12% used\)/)
    assert.deepEqual(ends(settled('failure', 40)).slice(0, 3), [3, 'busy', 'busy'], 'that was the turn before this message')
    fresh(tool, { phase: 'busy', at: ago(30) }); lists({ self: undefined, ...settled('success') }, { others: [{ id: 'chat-5', lastTurn: { state: 'open', at: Date.now() } }] }); assert.deepEqual([check().code, last().outcome], [0, 'wake'], 'found by its id when Orca doesn\'t say which one asks')
  }
  agent('codex'); fresh('codex', { phase: 'busy', at: ago(30) }); lists(settled('success')); assert.equal(check(['--dry']).code, 0); assert.equal(state().phase, 'busy', 'a dry run writes nothing')
  p.configure({ orca: null }); assert.deepEqual([check().code, last().outcome], [3, 'busy'], 'Orca can\'t say')
  // and while some of its hooks wait for approval in Codex, nothing wakes it there
  fresh('codex'); const o = lists(); assert.equal(check(['--dry']).code, 0); rmSync(join(p.home, 'receipt.json')); assert.deepEqual([check().code, last().outcome], [3, 'owner']); assert.match(o.told()[0], /approve --apply/)
})
test('on Claude the files are enough: Orca is not asked', () => { agent('claude'); fresh('claude', { phase: 'busy', at: ago(30), pid: process.pid }); const o = lists(); check(); chat(); check(); assert.deepEqual(o.calls(), []) })
test('a plan that is used up: the owner hears of it once, and the note is closed when it goes on', () => {
  agent('claude'); fresh('claude', { phase: 'failed', error: 'rate_limit' }); const o = lists({}, { plans: { claude: 100, codex: 5, antigravity: 1 } })
  for (let k = 0; k < 3; k++) assert.deepEqual([check().code, last().outcome], [3, 'limit']); assert.equal(o.told().length, 1); assert.match(o.told()[0], /its Claude plan until .*\(Codex \(GPT\), 5% used; Antigravity \(agy\), 1% used\)/)
  chat({ tool: 'claude', phase: 'busy', at: ago(0) }); check(); assert.match(o.told()[1], /This is over/)
})
test('a chat that was switched is left alone, and the owner is told how to go on', () => {
  agent('claude'); fresh('claude'); let o = lists(); assert.equal(check().code, 0)
  agent('codex'); o = lists(); for (let k = 0; k < 2; k++) assert.deepEqual([check().code, last().outcome], [3, 'switched']); assert.equal(o.told().length, 1); assert.match(o.told()[0], /runs on Codex \(GPT\) now\. To go on there, type any message in it, for example: go on$/)
  agent('claude'); chat({ tool: 'claude', at: ago(40) }); assert.equal(check().code, 0); assert.match(o.told()[1], /This is over/)
  // the note says how to approve Codex's hooks, as long as that isn't done, or a hook changed since
  const setup = 'C:/x/setup.mjs', approved = (codex) => writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ codex })); p.configure({ setup })
  const notes = () => o.told().filter((t) => /runs on Codex/.test(t)); assert.doesNotMatch(notes()[0], /approve --apply/); let k = 1; for (const [given, says] of [[{ hooks: [] }, false], [{ hooks: [], waiting: 0 }, false], [{ hooks: [], waiting: 2 }, true], [null, true]]) {
    agent('codex'); approved(given); chat({ tool: 'claude', at: ago(15 - k) }); check(); assert.equal(notes().length, ++k, 'a second switch is told again'); assert.equal(notes().at(-1).includes(`run this in a terminal first: node "${setup}" approve --apply .`), says, JSON.stringify(given))
  }
  // another chat of the bot's than its Home, whose agent nothing names: it is woken, and the hook sorts it out
  lists({ home: false }); chat({ tool: 'claude', at: ago(100) }); assert.equal(check().code, 0)
  // Orca writes that file: for a moment there may be nothing in it
  writeFileSync(join(p.bot, 'bot.json'), ''); fresh('codex'); lists(); assert.equal(check().code, 0); agent('claude')
})
test('another session answers in the chat: nothing wakes it until the owner has written there', () => {
  const other = (over) => writeFileSync(join(p.home, 'state', 's2.json'), JSON.stringify({ session: 's2', tool: 'agy', chat: 'chat-1', phase: 'idle', at: ago(12), ...over }))
  agent('claude'); fresh('claude'); other(); const o = lists(); assert.deepEqual([check().code, last().outcome], [3, 'unbound']); assert.match(o.told()[0], /switched to another program, or cleared.*type any message in it, for example: go on$/)
  other({ at: ago(60) }); assert.equal(check().code, 0, 'that one was before'); other({ chat: 'chat-7' }); chat({ at: ago(100) }); assert.equal(check().code, 0, 'or in another chat')
  // seconds ago: on a computer that has only just started, as a CI machine has, an older session counts as ended
  other({ at: ago(0.1) }); chat({ phase: 'busy', at: ago(0.2) }); assert.equal(last().outcome, 'wake'); check(); assert.equal(last().outcome, 'busy', 'a session of its own that it started itself')
  chat({ phase: 'busy', at: ago(20), pid: spawnSync(process.execPath, ['-e', '']).pid }); check(); assert.equal(last().outcome, 'unbound', 'unless its program has ended')
})
test('two ids are two chats only when Orca lists both', () => {
  agent('claude'); fresh('claude', { chat: 'chat-1' }); const at = (id) => check([], { ORCA_AGENT_SESSION_ID: id })
  let o = lists({ self: false }, { others: [{ id: 'chat-5', self: true }] }); assert.equal(at('chat-5').code, 3); assert.equal(last().outcome, 'other'); assert.match(o.told()[0], /timer wakes its Home chat, and the commission is bound to another chat/)
  fresh('claude', { chat: 'chat-1' }); o = lists({ id: 'chat-0' }); assert.equal(at('chat-0').code, 0, 'the chat was cleared once, and is listed under its first id'); assert.deepEqual(o.told(), [])
})
