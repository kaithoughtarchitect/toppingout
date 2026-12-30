import { test } from 'node:test'
import assert from 'node:assert/strict'
import { decide, reminders } from '../engine/wake.mjs'

const NOW = Date.parse('2026-01-10T03:00:00Z')
const x = (over = {}, session = {}, commission = {}) => {
  const quiet = over.quiet ?? 20
  return {
    now: NOW, limits: {}, hold: false, active: { slug: 'demo', tool: 'claude', session: 's1', charter: 'foreman/x.md', commit: 'abc1234' }, strayed: null, alive: true, wakes: 0,
    session: { session: 's1', chat: 'c1', phase: 'idle', at: '2026-01-10T02:40:00Z', background: 0, error: null, ...session },
    commission: { state: 'working', waiting: [], amend: null, closed: null, ...commission }, lastActivity: NOW - quiet * 60000, ...over
  }
}
const held = { id: 1, kind: 'held', at: '2026-01-10T01:00:00Z', job: '7', pr: { number: 5 } }
const call = { id: 2, kind: 'call', at: '2026-01-10T01:00:00Z', text: 'which one?' }
const stop = { id: 3, kind: 'stop', at: '2026-01-10T01:00:00Z', text: 'paused by the owner' }

const cases = [
  // name, facts, outcome, alert (a pattern, or null for none)
  ['work left, nothing waiting', x(), 'wake', null],
  ['the crew is on hold', x({ hold: 'by the owner' }), 'held', null],
  ['no commission', x({ active: null }), 'none', null],
  ['bound to a session that isn\'t the bot\'s', x({ session: null }), 'other', null],
  ['the timer points at another chat', x({ elsewhere: true }), 'other', /another chat|not bound to/],
  ['the chat was cleared', x({ strayed: { session: 's2', tool: 'claude' } }), 'unbound', /was switched to another program, or cleared.* type any message in it, for example: go on$/],
  ['the chat was switched, and answered from there', x({ strayed: { session: 's2', tool: 'codex' } }), 'unbound', /type any message in it, for example: go on$/],
  ['another session answers, and it isn\'t known which program that is', x({ strayed: { session: 's2' } }), 'unbound', /type any message in it, for example: go on$/],
  ['cleared after it was finished', x({ strayed: { session: 's2' } }, {}, { closed: { met: true } }), 'finished', null],
  ['cleared while a stop is open: the stop says enough', x({ strayed: { session: 's2' } }, {}, { waiting: [stop] }), 'waiting', null],
  ['finished', x({}, {}, { closed: { met: true } }), 'finished', null],
  ['switched to GPT', x({ switched: 'codex' }), 'switched', /runs on Codex \(GPT\) now\. To go on there, type any message in it, for example: go on$/],
  ['switched to GPT before its hooks were approved', x({ switched: 'codex', approve: 'node "C:/a b/setup.mjs" approve --apply' }), 'switched', /runs on Codex \(GPT\) now\. Codex \(GPT\) runs none of its hooks until you have approved them, so run this in a terminal first: node "C:\/a b\/setup\.mjs" approve --apply \. Then type any message in it, for example: go on$/],
  ['on GPT, and its hooks wait for approval', x({ approve: 'node setup.mjs approve --apply', active: { slug: 'demo', tool: 'codex', session: 's1', charter: 'foreman/x.md', commit: 'abc1234' } }), 'owner', /^Codex \(GPT\) skips some of the Superintendent's hooks until you have approved them, so it isn't woken\. Run this in a terminal: node setup\.mjs approve --apply \. Then send it/],
  ['switched to Gemini', x({ switched: 'antigravity' }), 'switched', /runs on Antigravity \(agy\) now\. To go on there, type any message in it/],
  ['switched back to Claude', x({ switched: 'claude', active: { slug: 'demo', tool: 'codex', session: 's1', charter: 'foreman/x.md', commit: 'abc1234' } }), 'switched', /runs on Claude now\. To go on there, type any message in it/],
  ['switched to an agent without a guard', x({ switched: 'grok' }), 'switched', /runs on grok now, and there is no guard for that one\. Switch it to Claude, Codex \(GPT\) or Antigravity \(agy\)\.$/],
  ['switched, and the old turn still runs', x({ switched: 'codex' }, { phase: 'busy' }), 'busy', null],
  ['switched because its plan was used up', x({ switched: 'codex' }, { phase: 'failed', error: 'rate_limit' }), 'switched', /runs on Codex/],
  ['switched after it was finished', x({ switched: 'codex' }, {}, { closed: { met: true } }), 'finished', null],
  ['switched after the owner pressed Stop', x({ switched: 'codex' }, { stopped_at: '2026-01-10T02:30:00Z' }), 'interrupted', null],
  ['bound on GPT, and it runs there', x({ active: { slug: 'demo', tool: 'codex', session: 's1', charter: 'x', commit: 'y' }, alive: null }), 'wake', null],
  ['a turn on GPT', x({ active: { slug: 'demo', tool: 'codex', session: 's1', charter: 'x', commit: 'y' }, alive: null, quiet: 90 }, { phase: 'busy' }), 'busy', null],
  ['an amended charter waits for its grant', x({}, {}, { amend: { commit: 'abc' } }), 'waiting', null],
  ['a stop is open', x({}, {}, { waiting: [stop] }), 'waiting', null],
  ['a stop is open and its program died', x({ alive: false }, { phase: 'busy' }, { waiting: [stop] }), 'waiting', null],
  ['in a turn', x({ quiet: 90 }, { phase: 'busy' }), 'busy', null],
  ['in a turn, and it can\'t be told whether the program runs', x({ alive: null }, { phase: 'busy' }), 'busy', null],
  ['a turn that shows nothing for two hours', x({ quiet: 121 }, { phase: 'busy' }), 'stuck', /press Stop/],
  ['its program died in a turn', x({ alive: false }, { phase: 'busy' }), 'wake', null],
  ['started again after dying in a turn', x({}, { phase: 'cut' }), 'wake', null],
  ['died in a turn with an item waiting', x({ alive: false }, { phase: 'busy' }, { waiting: [held] }), 'wake', null],
  ['the owner pressed Stop', x({}, { stopped_at: '2026-01-10T02:30:00Z' }), 'interrupted', null],
  ['and it answered a background notice after that', x({}, { stopped_at: '2026-01-10T02:30:00Z', at: '2026-01-10T02:40:00Z', background: 1 }), 'interrupted', null],
  ['and its program ended after that', x({ alive: false }, { stopped_at: '2026-01-10T02:30:00Z', phase: 'busy' }), 'interrupted', null],
  ['a turn cut off by another program', x({}, { phase: 'failed', error: 'interrupted by the system' }), 'wake', null],
  ['a usage limit is Orca\'s', x({ quiet: 300 }, { phase: 'failed', error: 'rate_limit' }), 'limit', null],
  ['a plan used up: the owner hears until when, and what has room', x({ quiet: 5, plans: { claude: { used: 100, resets: Date.parse('2026-01-11T22:00:00Z') }, codex: { used: 4.6, resets: 1 }, agy: { used: 99, resets: 1 } } }, { phase: 'failed', error: 'rate_limit' }), 'limit', /used up its Claude plan until \w+day,? 1[12] January at \d\d:\d\d, and goes on by itself after that\. To go on now, switch its chat to another program \(Codex \(GPT\), 5% used\), and write to it\.$/],
  ['a plan used up, and the others too', x({ plans: { claude: { used: 100, resets: null }, codex: { used: 100, resets: 1 } } }, { phase: 'failed', error: 'rate_limit' }), 'limit', /used up its Claude plan, and goes on by itself after that\.$/],
  ['a passing limit with plan left', x({ plans: { claude: { used: 40, resets: 1 } } }, { phase: 'failed', error: 'rate_limit' }), 'limit', null],
  ['a limit, and Orca can\'t say how much is used', x({ plans: {} }, { phase: 'failed', error: 'rate_limit' }), 'limit', null],
  ['a usage limit nobody carried on', x({ quiet: 361 }, { phase: 'failed', error: 'rate_limit' }), 'wake', null],
  ['signed out', x({}, { phase: 'failed', error: 'authentication_failed' }), 'owner', /signed out/],
  ['a billing problem', x({}, { phase: 'failed', error: 'billing_error' }), 'owner', /billing/],
  ['a server error', x({}, { phase: 'failed', error: 'server_error' }), 'wake', null],
  ['an error nobody has seen before', x({}, { phase: 'failed', error: 'new_thing' }), 'wake', null],
  ['a server error with an item waiting', x({}, { phase: 'failed', error: 'server_error' }, { waiting: [call] }), 'wake', null],
  ['a builder at work', x({ quiet: 59 }, { background: 1 }), 'builder', null],
  ['a builder quiet for an hour gets a look', x({ quiet: 61 }, { background: 1 }), 'wake', null],
  ['the next look comes later', x({ quiet: 179, wakes: 1 }, { background: 1 }), 'builder', null],
  ['but it comes', x({ quiet: 181, wakes: 1 }, { background: 1 }), 'wake', null],
  ['after three looks the owner is told, and it is no failure', x({ quiet: 61, wakes: 3 }, { background: 1 }), 'builder', /waiting for background work after 3 looks/],
  ['its program died with a builder at work', x({ alive: false }, { background: 2 }), 'wake', null],
  ['a normal end with a held PR: there may be other work', x({}, {}, { waiting: [held] }), 'wake', null],
  ['a normal end with a call open', x({ quiet: 900 }, {}, { waiting: [call] }), 'wake', null],
  ['stopped a moment ago', x({ quiet: 9 }), 'resting', null],
  ['after one wake that moved nothing it waits longer', x({ quiet: 29, wakes: 1 }), 'resting', null],
  ['and then wakes', x({ quiet: 31, wakes: 1 }), 'wake', null],
  ['after two it waits longer still', x({ quiet: 89, wakes: 2 }), 'resting', null],
  ['and then wakes a third time', x({ quiet: 91, wakes: 2 }), 'wake', null],
  ['three wakes that moved nothing', x({ wakes: 3 }), 'gave-up', null],
  ['three tries against a usage limit', x({ quiet: 361, wakes: 3 }, { phase: 'failed', error: 'rate_limit' }), 'gave-up', /usage limit/],
  ['the owner\'s own limits', x({ quiet: 6, limits: { rest: 5 } }), 'wake', null]
]
for (const [name, facts, outcome, alert] of cases) {
  test(name, () => {
    const d = decide(facts)
    assert.equal(d.outcome, outcome)
    assert.equal(d.wake, outcome === 'wake')
    assert.ok(d.why.length > 10)
    if (alert) { assert.match(d.alert.text, alert); assert.ok(d.alert.key) } else assert.equal(d.alert, undefined)
  })
}
test('the reason says how the turn ended', () => {
  assert.match(decide(x({ alive: false }, { phase: 'busy' })).why, /ended in the middle of a turn/)
  assert.match(decide(x({}, { phase: 'cut' })).why, /ended in the middle of a turn/)
  assert.match(decide(x({}, { phase: 'failed', error: 'server_error' })).why, /server_error/)
  assert.match(decide(x({ alive: false }, { background: 1 })).why, /background work was running/)
})
test('a stop is recorded after three wakes, but never for a usage limit', () => {
  assert.match(decide(x({ wakes: 3 })).stop, /stopped waking/)
  assert.equal(decide(x({ quiet: 361, wakes: 3 }, { phase: 'failed', error: 'rate_limit' })).stop, undefined)
})
test('a long builder is never recorded as a stop', () => assert.equal(decide(x({ quiet: 900, wakes: 3 }, { background: 1 })).stop, undefined))
test('one alert per event: the same stop gives the same key, a new one another', () => {
  const k = (at) => decide(x({}, { phase: 'failed', error: 'billing_error', at })).alert.key
  assert.equal(k('a'), k('a')); assert.notEqual(k('a'), k('b'))
})
test('a wake says what is open for the owner, and what may be answered', () => {
  const why = (waiting, typed_at) => decide(x({}, { typed_at }, { waiting })).why
  assert.equal(why([]), 'its turn ended with work left and nothing waiting for the owner')
  assert.match(why([held]), /^its turn ended with work left; item 1 still open for the owner: do the work that doesn't depend on it, or record `wait stop` if there is none$/)
  assert.match(why([held, call]), /items 1, 2 still open.*depend on them/)
  assert.match(why([held, { ...call, at: '2026-01-10T02:00:00Z' }], '2026-01-10T01:30:00Z'), /written since item 1 opened: clear it if that was the answer$/)
  assert.match(decide(x({ alive: false }, { phase: 'busy' }, { waiting: [held] })).why, /^its program ended in the middle of a turn; item 1 still open/)
})
test('what waits for the owner is shown to them once it has waited a while', () => {
  const due = (at, typed_at, more = {}) => reminders(x({ ...more }, { typed_at }, { waiting: [{ ...call, at }] })).map((r) => r.due)
  assert.deepEqual(due('2026-01-10T02:51:00Z'), [false]); assert.deepEqual(due('2026-01-10T02:50:00Z'), [true])
  assert.deepEqual(due('2026-01-10T02:00:00Z', '2026-01-10T02:55:00Z'), [false], 'they wrote five minutes ago'); assert.deepEqual(due('2026-01-10T02:00:00Z', '2026-01-10T02:45:00Z'), [true], 'they wrote, and it is still open')
  assert.deepEqual(due('2026-01-10T02:51:00Z', undefined, { limits: { tell: 5 } }), [true])
  const r = reminders(x({}, { stopped_at: '2026-01-10T02:00:00Z' }, { waiting: [held, call, stop], amend: { commit: 'abc1234', at: '2026-01-10T01:00:00Z' } }))
  assert.deepEqual(r.map((a) => a.key), ['wait:1:2026-01-10T01:00:00Z', 'wait:2:2026-01-10T01:00:00Z', 'wait:3:2026-01-10T01:00:00Z', 'wait:abc1234:2026-01-10T01:00:00Z', 'wait:stop-button:2026-01-10T02:00:00Z'])
  assert.match(r[0].text, /^PR #5 \(job 7\) is held for your yes or no/); assert.match(r[1].text, /needs your answer, in its chat: which one\?/); assert.match(r[2].text, /stopped until you answer in its chat: paused by the owner/); assert.match(r[3].text, /charter was changed\. Say go in/); assert.match(r[4].text, /Stop button/)
  assert.deepEqual(r.map((a) => a.title), ['PR #5 waits for your yes or no', 'Question: which one?', 'Stopped: paused by the owner', 'The charter changed: say go', 'Stopped with the Stop button'], 'told apart in a list')
  assert.equal(reminders(x({}, {}, { waiting: [{ ...stop, text: `a\n  b ${'c'.repeat(200)}` }] }))[0].title, `Stopped: a b ${'c'.repeat(67)}`)
  for (const none of [x({ hold: true }, {}, { waiting: [call] }), x({ session: null }, {}, { waiting: [call] }), x({}, {}, { waiting: [call], closed: {} }), { now: NOW, limits: {} }]) assert.deepEqual(reminders(none), [])
})
