// What comes after a commission: the next one is drafted before this one closes, and all that is left for the owner is their go.
import { after, beforeEach, test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { guardFacts, nextUp } from '../engine/crew.mjs'
import { PY, TOPPING, project, script, slash, standIn } from './helpers.mjs'

const p = project({ grant: false })
after(() => p.done())
const CHAT = 'chat-1'
const hook = (use, input, { session = 's1', chat = CHAT } = {}) => { const r = script('engine/hook.mjs', [...use, '--home', p.home], { input: { session_id: session, cwd: p.bot, transcript_path: 'none', ...input }, env: { ORCA_AGENT_SESSION_ID: chat } }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out.trim() }
const say = (prompt, o) => hook(['prompt'], { prompt }, o)
const bash = (command, o) => { const out = hook(['guard'], { tool_name: 'Bash', tool_input: { command } }, o); return out ? JSON.parse(out).hookSpecificOutput.permissionDecisionReason : null }
const ends = (last, o, more) => { const out = hook(['state', 'Stop'], { background_tasks: [], last_assistant_message: last, ...more }, o); return out ? JSON.parse(out).reason : null }
const ready = (slug) => script('engine/ready.mjs', [slug, '--home', p.home])
const READY = (slug) => `node "${slash(p.home)}/engine/ready.mjs" ${slug}`
const ask = (slug) => { assert.equal(bash(READY(slug)), null); const r = ready(slug); assert.equal(r.code, 0, r.err); assert.equal(ends('Here is the plan. Say "go" to start.'), null) }
const start = readFileSync(p.record, 'utf8'), at = (slug) => join(p.records, 'foreman', 'commissions', slug)
const tool = (slug, ...events) => { for (const e of events) { const r = spawnSync(PY, [join(TOPPING, 'skills/f-commission/commission.py'), join(at(slug), 'COMMISSION.json'), ...e], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr) } }
/** The next one, as /f-commission leaves it: its charter committed, and its record made. */
const draft = (slug) => {
  const charter = `foreman/commissions/${slug}/COMMISSION-CHARTER-${slug}.md`
  p.put(charter, '# Charter\n\n| Act | Here |\n|---|---|\n| Merging each job | covered |\n'); p.git('add', charter); p.git('commit', '-q', '--allow-empty', '-m', `Commission charter: ${slug}`)
  tool(slug, ['init', '--slug', slug, '--name', 'Later', '--charter', charter, '--commit', p.git('rev-parse', '--short=9', 'HEAD'), '--approved', '2026-01-11', '--outcome', 'the rest works'],
    ['goal', '--id', '1', '--name', 'g', '--how', 'h', '--unit', 'u', '--better', 'higher', '--start', '0', '--target', '2'], ['budget', 'extras', '--limit', '0'], ['budget', 'testing', '--limit', '0'])
}
const close = (next) => p.commission(['close', '--met', '--walked', '2026-01-11', '--next', next])
const begin = () => { ask('demo'); say('go'); p.commission(['grant']) }
const NEXT = /^\[crew\] The commission demo is closed, and later is drafted to come after it\. Run `node ".*\/engine\/ready\.mjs" later` and ask for the owner's go \(SOUL\.md, "Starting"\)\. If you need something else from them first, just end your turn\.$/

beforeEach(() => { for (const f of [p.active, p.words, at('later'), join(p.home, 'state'), join(p.home, 'open.json'), join(p.home, 'shown.json'), join(p.home, 'HOLD')]) rmSync(f, { recursive: true, force: true }); writeFileSync(p.record, start) })

test('from the end of one to the go for the next', () => {
  begin(); draft('later'); assert.equal(nextUp(p.configure()), null, 'one at a time'); assert.match(ends('All goals are reached.'), /The commission demo isn't finished/); assert.match(ready('later').err, /The commission demo is still open in this project/)
  close('later'); assert.deepEqual(((n) => [n.slug, n.after, Date.parse(n.at) > 0])(nextUp(p.configure())), ['later', 'demo', true])
  assert.match(ends('Closed. The records are pushed.'), NEXT); assert.equal(ends('Closed. The records are pushed.'), null, 'once')
  assert.deepEqual(p.lines('wakes.jsonl').filter((e) => e.for === 'the next commission').map((e) => e.commission), ['later'])
  ask('later'); assert.match(say('go'), /The owner's go is the grant: this chat runs the commission later now/); assert.equal(p.json(p.active).slug, 'later'); assert.equal(nextUp(p.configure()).slug, 'later', 'until the go is on record'); tool('later', ['grant']); assert.equal(nextUp(p.configure()), null)
})
test('also when the binding is gone, which is the last step of closing', () => {
  begin(); draft('later'); close('later'); assert.equal(bash(`cd "${slash(p.records)}" && rm foreman/commissions/.active.json`), null); rmSync(p.active); assert.match(ends('Closed.'), NEXT); assert.equal(ends('Closed.'), null)
})
test('nothing is said while the owner is asked something, was shown the plan, or stopped it', () => {
  begin(); draft('later'); close('later')
  assert.equal(ends('Shall the refunds be in it too?'), null); assert.match(ends('Good, they are in it.'), NEXT, 'and that used nothing up')
  say('hello', { session: 's2' }); assert.equal(bash(READY('later'), { session: 's2' }), null); ready('later'); assert.equal(ends('The plan. Say "go" to start.', { session: 's2' }), null); say('what does it cost', { session: 's2' }); assert.match(ends('Nothing.', { session: 's2' }) ?? '', /^$|doesn't/)
  say('hello', { session: 's3' }); hook(['state', 'Interrupt'], { source: 'user' }, { session: 's3' }); assert.equal(ends('x', { session: 's3' }), null); say('and?', { session: 's3' }); writeFileSync(join(p.home, 'HOLD'), ''); assert.equal(ends('x', { session: 's3' }), null); rmSync(join(p.home, 'HOLD'))
  assert.equal(ends('x', { session: 's3' }, { background_tasks: [{ id: 'b', status: 'running' }] }), null); assert.equal(ends('x', { session: 's3' }, { agent_id: 'h' }), null); assert.match(ends('x', { session: 's3' }), NEXT)
})
test('nor when none is drafted, or that one is over, at work or gone', () => {
  const quiet = (why) => { assert.equal(nextUp(p.configure()), null, why); assert.equal(ends('Closed.'), null, why) }
  begin(); close('none: "that was all"'); quiet('the owner wants none'); const c = p.json(p.record)
  // of several that are over, the last one says what comes next
  draft('later'); draft('old'); tool('old', ['close', '--met', '--walked', 'd', '--next', 'later']); const old = p.json(join(at('old'), 'COMMISSION.json')), over = (when) => writeFileSync(join(at('old'), 'COMMISSION.json'), JSON.stringify({ ...old, closed: { ...old.closed, at: when } }))
  over('2026-01-01T00:00:00+00:00'); quiet('that was said earlier'); over('2099-01-01T00:00:00+00:00'); assert.equal(nextUp(p.configure()).after, 'old'); rmSync(at('old'), { recursive: true }); rmSync(at('later'), { recursive: true })
  writeFileSync(p.record, JSON.stringify({ ...c, closed: { met: true, walked: 'd', at: c.closed.at } })); quiet('closed by an earlier version'); writeFileSync(p.record, JSON.stringify({ ...c, closed: { ...c.closed, next: 'later' } })); quiet('it is gone')
  draft('later'); assert.ok(nextUp(p.configure())); tool('later', ['grant']); quiet('it was started'); rmSync(at('later'), { recursive: true }); draft('later'); tool('later', ['close', '--not-met', '--walked', 'never started', '--next', 'none: "no"']); quiet('and dropped')
  const gone = join(at('later'), 'COMMISSION.json'), d = p.json(gone); writeFileSync(gone, JSON.stringify({ ...d, closed: { ...d.closed, at: '2026-01-01T00:00:00+00:00' } })); quiet('whatever time it says')
  rmSync(at('later'), { recursive: true }); draft('later'); p.put('foreman/commissions/later/COMMISSION.json', '{'); quiet('its record can\'t be read'); rmSync(at('later'), { recursive: true }); draft('later'); assert.match(ends('Closed.'), NEXT)
})
test('on Codex and on Gemini as well', () => {
  begin(); draft('later'); close('later')
  const on = (t, input) => script('engine/hook.mjs', ['state', 'Stop', '--tool', t, '--home', p.home], { input: { cwd: p.bot, ...input } }).out.trim(), agy = (why) => on('agy', { conversationId: 'ag-1', fullyIdle: true, error: '', terminationReason: why })
  assert.match(JSON.parse(on('codex', { session_id: 'cx-1', transcript_path: 'none', last_assistant_message: 'Closed.' })).reason, NEXT); assert.equal(agy('MAX_INVOCATIONS'), '{}'); assert.match(JSON.parse(agy('NO_TOOL_CALL')).reason, NEXT)
})
test('Orca shows it under "Needs you" until the owner has said go', () => {
  const orca = standIn(p.top, 'orca', "(a) => a[2] === 'add' ? { ok: true, result: { item: { number: 7 } } } : { ok: true }"), look = () => { const r = script('engine/should-wake.mjs', ['--home', p.home], { env: { ORCA_AGENT_SESSION_ID: CHAT } }); assert.equal(r.code, 3, r.err) }
  begin(); draft('later'); p.configure({ orca: orca.program }); close('later'); const c = p.json(p.record), closed = (min) => writeFileSync(p.record, JSON.stringify({ ...c, closed: { ...c.closed, at: new Date(Date.now() - min * 60000).toISOString() } }))
  closed(5); look(); assert.equal(orca.calls().length, 0, 'the owner may be about to answer'); closed(15); look(); assert.equal(orca.calls().length, 0, 'they wrote a moment ago')
  rmSync(p.active); closed(5); look(); assert.equal(orca.calls().length, 0); closed(15); look(); look(); assert.deepEqual(orca.calls().map((x) => x.slice(0, 3).join(' ')), ['bot item add', 'bot item set'], 'once'); assert.equal(orca.calls()[0][4], 'The next commission is drafted: say go to it')
  assert.equal(orca.calls()[1][7], 'The commission demo is finished, and later is drafted to come after it. Say go to it in the Superintendent\'s chat, or say there what you want instead.')
  tool('later', ['grant']); look(); assert.deepEqual(orca.calls().at(-1).slice(2, 6), ['set', '7', '--status', 'done']); p.configure({ orca: null })
})
test('the closing records still go to main, and nothing else does', () => {
  const cfg = p.configure(), g = () => guardFacts(cfg, { session_id: 's1' }).grant(), push = (what) => bash(`cd "${slash(p.records)}" && git push origin ${what}`)
  begin(); draft('later'); assert.equal(push('HEAD:refs/heads/main'), null); close('later'); p.git('add', p.record); p.git('commit', '-qm', 'Commission closed: demo')
  assert.deepEqual([g().ok, g().closing], [false, true]); assert.equal(push('HEAD:refs/heads/main'), null)
  for (const what of ['HEAD:refs/heads/job-1', '--delete job-1', 'HEAD:refs/heads/main HEAD:refs/heads/job-1']) assert.match(push(what), /The commission is closed: its grant covers nothing any more but its last records on main/, what)
  assert.match(bash(`cd "${slash(p.records)}" && gh pr merge 5 --merge`), /The commission is closed/)
  p.put('src/a.ts', 'export const a = 2\n'); p.git('add', 'src/a.ts'); p.git('commit', '-qm', 'code'); assert.match(push('HEAD:refs/heads/main'), /1 product file on main/); p.git('reset', '-q', '--hard', 'HEAD~1')
  const c = p.json(p.record); writeFileSync(p.record, JSON.stringify({ ...c, closed: { ...c.closed, at: new Date(Date.now() - 61 * 60000).toISOString() } })); assert.match(push('HEAD:refs/heads/main'), /closed/, 'an hour is enough for that')
  writeFileSync(p.record, JSON.stringify(c)); assert.match(bash(`cd "${slash(p.records)}" && git push origin HEAD:refs/heads/main`, { session: 's2' }), /isn't bound/, 'and only in its own chat')
})
