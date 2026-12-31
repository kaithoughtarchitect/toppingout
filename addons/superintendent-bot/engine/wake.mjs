// Should the Superintendent be woken now? One decision from facts already gathered (engine/should-wake.mjs), so every case can
// be tested without Orca, a chat or a clock.
//
// Orca itself carries a chat on after a usage limit resets and after a restart cuts it off (both settings are on by
// default in 1.4.323). This is for what is left: a turn that ended on an error or for no good reason, a program that
// died, and the times Orca didn't carry it on.
import { TOOLS } from './tools.mjs'

export const LIMITS = {
  rest: 10,             // minutes a stopped chat is left alone first; three times as long after each wake that moved nothing
  stuck: 120,           // minutes a turn may show nothing before the owner is told
  background: 60,       // minutes background work may be quiet before the chat is woken to look at it; three times as long after each look
  limit: 360,           // minutes a usage limit is left to Orca (Topping Out's six hours, skills/f-night-shift)
  wakes: 3,             // wakes without a new unit line, or a word from the owner, before it stops trying
  onward: 3,            // times a turn that ends with work left is sent on at once, without a new unit line (engine/hook.mjs)
  tell: 10              // minutes an item may wait for the owner before Orca shows it to them as well
}

// these stops need the owner: another wake would only fail the same way
const NEEDS_OWNER = {
  authentication_failed: 'it is signed out', oauth_org_not_allowed: 'its account isn\'t allowed to use this organisation', account_on_hold: 'its account is on hold',
  billing_error: 'its account has a billing problem', cloud_credential_error: 'its cloud sign-in failed', model_not_found: 'its model isn\'t available',
  invalid_request: 'the request was refused as invalid'
}

const span = (m) => m < 90 ? `${Math.round(m)} minutes` : `${Math.round(m / 6) / 10} hours`
const day = (ms) => new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }).format(new Date(ms))
/** Percent of a plan: a limit met below this is a passing one, not the plan's end. */
export const FULL = 98

/** For the owner, once per limit: which plan is used up, until when, and which of the others still have room. */
function limitAlert(tool, plans = {}) {
  const mine = plans[tool]
  if (!mine || mine.used < FULL) return null
  const others = Object.keys(TOOLS).filter((t) => t !== tool && plans[t]?.used < FULL).map((t) => `${TOOLS[t].name}, ${Math.round(plans[t].used)}% used`)
  return {
    key: `limit:${tool}:${mine.resets}`,
    text: `The Superintendent has used up its ${TOOLS[tool].name} plan${mine.resets ? ` until ${day(mine.resets)}` : ''}, and goes on by itself after that.${others.length ? ` To go on now, switch its chat to another program (${others.join('; ')}), and write to it.` : ''}`
  }
}

/**
 * x: { now, limits, hold, active, session, elsewhere, switched, strayed, commission, lastActivity, alive, wakes, plans }
 *   active      the project's binding (.active.json), or null
 *   session     the crew's notes on the bound session, or null when it isn't one of this bot's
 *   elsewhere   whether the timer points at another chat than the bound session's
 *   switched    the agent Orca runs the chat on now, when it isn't the one the commission is bound to
 *   strayed     the crew's notes on the session that answers in the chat now, when it isn't the bound one
 *   commission  { state, waiting, amend, closed }; waiting holds the items that left the record unanswered too
 *   alive       whether the session's program is running; null when it can't be told
 *   wakes       wakes in a row that brought no new unit line, since the owner's last message
 *   plans       how much of each program's plan is used, when it stopped on a limit
 *   next        the commission drafted to come after the last one, only for reminders()
 * Returns { wake, outcome, why, alert, stop }. alert is one line for the owner; stop is the reason to record as a stop.
 *
 * Only a stop, or a changed charter, holds the waking. An open question or a held PR does not: there may be other work,
 * and when there is none the Superintendent records a stop that says so (bot/WAKE.md).
 */
export function decide(x) {
  const L = { ...LIMITS, ...x.limits }
  const no = (outcome, why, more = {}) => ({ wake: false, outcome, why, ...more })
  const a = x.active, s = x.session, c = x.commission

  if (x.hold) return no('held', `it is on hold${typeof x.hold === 'string' ? `: ${x.hold}` : ''}`)
  if (!a) return no('none', 'no commission is bound in this project')
  if (!s) return no('other', 'the commission is bound to a session that isn\'t this bot\'s, so it is left alone')
  if (c.closed) return no('finished', 'the commission is closed')
  if (x.elsewhere) {
    return no('other', 'the timer points at another chat than the one the commission is bound to', { alert: { key: `chat:${s.chat}`, text: 'The Superintendent\'s timer wakes its Home chat, and the commission is bound to another chat. To go on in the Home chat, tell it there to take the commission over.' } })
  }
  if (c.amend) return no('waiting', 'the charter was changed: it waits for the owner\'s go')
  const stop = c.waiting.find((w) => w.kind === 'stop')
  if (stop) return no('waiting', `it is stopped for the owner: ${stop.text}`)

  // kept apart from how the last turn ended: a background notice it answers later must not undo the owner's Stop
  if (s.stopped_at) return no('interrupted', 'the owner pressed Stop: it waits for their next message')

  const quiet = Math.max(0, (x.now - x.lastActivity) / 60000)
  const spent = x.wakes >= L.wakes
  const longer = spent ? 1 : 3 ** x.wakes                      // each wake that moved nothing makes the next one wait longer
  let why = null                                               // set when the turn did not end by itself
  if (s.phase === 'busy' && x.alive !== false) {
    if (quiet < L.stuck) return no('busy', 'it is working')
    return no('stuck', `it has shown nothing for ${span(quiet)} in the middle of a turn`, { alert: { key: `stuck:${s.at}`, text: `The Superintendent has shown nothing for ${span(quiet)} in the middle of a turn. A message can't reach it: look at its chat, and press Stop if it hangs.` } })
  }
  if (x.strayed) {
    return no('unbound', 'another session answers in its chat now, and the commission is not bound to that one: the chat was switched or cleared', { alert: { key: `unbound:${x.strayed.session}`, text: `The Superintendent's chat was switched to another program, or cleared, so the commission waits there for you. To go on, type any message in it, for example: go on` } })
  }
  if (x.switched) {
    const to = Object.keys(TOOLS).find((t) => TOOLS[t].agent === x.switched)
    return no('switched', `its chat runs on ${to ? TOOLS[to].name : x.switched} now, and the commission is bound to ${TOOLS[a.tool]?.name ?? a.tool}`, { alert: { key: `switched:${x.switched}:${s.at}`, text: to
      ? `The Superintendent's chat runs on ${TOOLS[to].name} now. ${x.approve ? `${TOOLS[to].name} runs none of its hooks until you have approved them, so run this in a terminal first: ${x.approve} . Then` : 'To go on there,'} type any message in it, for example: go on`
      : `The Superintendent's chat runs on ${x.switched} now, and there is no guard for that one. Switch it to ${Object.values(TOOLS).map((t) => t.name).join(', ').replace(/, (?=[^,]*$)/, ' or ')}.` } })
  }
  if (x.approve) return no('owner', `${TOOLS[a.tool].name} skips some of its hooks until the owner has approved them, and the guard may be one`, { alert: { key: `approve:${s.at}`, text: `${TOOLS[a.tool].name} skips some of the Superintendent's hooks until you have approved them, so it isn't woken. Run this in a terminal: ${x.approve} . Then send it any message in its chat.` } })
  if (s.phase === 'busy' || s.phase === 'cut') why = 'its program ended in the middle of a turn'
  if (s.phase === 'failed') {
    const needs = NEEDS_OWNER[s.error]
    if (needs) return no('owner', `it stopped because ${needs}`, { alert: { key: `owner:${s.error}:${s.at}`, text: `The Superintendent stopped because ${needs}. Fix that, then send it any message in its chat.` } })
    if (s.error === 'rate_limit' && quiet < L.limit) { const alert = limitAlert(a.tool, x.plans); return no('limit', 'it is on a usage limit: Orca carries it on when the limit resets', alert ? { alert } : {}) }
    why = s.error === 'rate_limit' ? `it stopped on a usage limit ${span(quiet)} ago, and nothing has carried it on` : `its last turn ended on an error (${s.error || 'unknown'})`
  }
  if (s.phase === 'idle') {
    if (s.background > 0 && x.alive !== false) {
      const waits = `it waits for ${s.background} piece${s.background === 1 ? '' : 's'} of background work`
      if (quiet < L.background * longer) return no('builder', waits)
      // a long job is no failure: it is never recorded as a stop, only looked at three times and then told to the owner
      if (spent) return no('builder', waits, { alert: { key: `background:${s.at}`, text: `The Superintendent is still waiting for background work after ${x.wakes} looks, the last ${span(quiet)} ago. Look at its chat.` } })
      why = `its background work has been quiet for ${span(quiet)}`
    } else if (s.background > 0) {
      why = 'its program ended while background work was running'
    }
  }
  // 10, 30, then 90 minutes: an outage of a couple of hours doesn't use up the three wakes
  if (quiet < L.rest * longer) return no('resting', `it stopped ${span(quiet)} ago`)
  if (spent) {
    const text = `woken ${x.wakes} times with no new unit line. Last reason: ${why || 'its turn ended with work left'}`
    // a usage limit is nobody's mistake: no stop is recorded, so Orca can still carry it on when the limit resets
    if (s.error === 'rate_limit' && s.phase === 'failed') return no('gave-up', text, { alert: { key: `limit:${s.at}`, text: `The Superintendent is still on a usage limit after ${x.wakes} tries. Orca carries it on when the limit resets, or send it any message in its chat.` } })
    return no('gave-up', text, { stop: `The timer stopped waking this session: ${text}.` })
  }
  const waits = c.waiting.map((w) => w.id), answered = c.waiting.filter((w) => Date.parse(s.typed_at) > Date.parse(w.at)).map((w) => w.id)
  const items = (ids) => `item${ids.length === 1 ? '' : 's'} ${ids.join(', ')}`
  return {
    wake: true, outcome: 'wake',
    why: [why || `its turn ended with work left${waits.length ? '' : ' and nothing waiting for the owner'}`,
      waits.length && `${items(waits)} still open for the owner: do the work that doesn't depend on ${waits.length === 1 ? 'it' : 'them'}, or record \`wait stop\` if there is none`,
      answered.length && `the owner has written since ${items(answered)} opened: clear ${answered.length === 1 ? 'it' : 'them'} if that was the answer`].filter(Boolean).join('; ')
  }
}

const SAYS = {
  stop: (w) => `The Superintendent is stopped until you answer in its chat: ${w.text}`,
  held: (w) => `PR #${w.pr?.number}${w.job ? ` (job ${w.job})` : ''} is held for your yes or no, in the Superintendent's chat.`,
  next: (w) => `The commission ${w.after} is finished, and ${w.id} is drafted to come after it. Say go to it in the Superintendent's chat, or say there what you want instead.`,
  amend: () => 'The charter was changed. Say go in the Superintendent\'s chat to go on with the change.',
  stopped: () => 'The Superintendent was stopped with the Stop button, and waits for your next message in its chat.'
}
/** The same in a few words, for a list where several stand under each other. */
const TITLES = { stop: (w) => `Stopped: ${w.text}`, held: (w) => `PR #${w.pr?.number} waits for your yes or no`, next: () => 'The next commission is drafted: say go to it', amend: () => 'The charter changed: say go', stopped: () => 'Stopped with the Stop button' }
/** What waits for the owner, as alerts: { key, title, text, due }. due: still open some minutes after it was opened, or after their last message. */
export function reminders(x) {
  const c = x.commission, works = x.session && c && !c.closed
  if (x.hold || !(works || x.next)) return []
  const L = { ...LIMITS, ...x.limits }, typed = Date.parse(x.session?.typed_at) || 0
  const all = !works ? [{ kind: 'next', id: x.next.slug, at: x.next.at, after: x.next.after }] : [...c.waiting, ...(c.amend ? [{ kind: 'amend', id: c.amend.commit, at: c.amend.at }] : []), ...(x.session.stopped_at ? [{ kind: 'stopped', id: 'stop-button', at: x.session.stopped_at }] : [])]
  return all.map((w) => {
    const at = Date.parse(w.at) || 0
    return { key: `wait:${w.id}:${w.at}`, title: (TITLES[w.kind] ?? ((o) => `Question: ${o.text}`))(w).replace(/\s+/g, ' ').slice(0, 80), text: (SAYS[w.kind] ?? ((o) => `The Superintendent needs your answer, in its chat: ${o.text}`))(w).slice(0, 600), due: x.now - Math.max(at, typed) >= L.tell * 60000 }
  })
}
