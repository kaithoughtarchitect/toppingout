#!/usr/bin/env node
// The crew's hooks, run in the bot's folder by whichever program it runs on (setup/setup.mjs writes them there):
//
//   node hook.mjs prompt          each message: the owner's go on to Topping Out's words hook, a machine's never do
//   node hook.mjs invocation      the same for agy, which has no such hook: before each model call, and most bring nothing new
//   node hook.mjs state <event>   how each turn ended, so the timer knows whether to wake the chat
//   node hook.mjs guard           each command and edit: refuses the merges and pushes no grant covers
//
// --tool codex or agy when it isn't Claude Code that asks (engine/tools.mjs).
//
// A guard that breaks has to refuse the call: Claude Code does that itself ("onFailure": "block"), and for the other two
// engine/gate.mjs does. The rest never stop anything: when they fail they say so in the chat or on stderr.
import { existsSync, readFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { approval, grantable, homeOf, guardFacts, loadConfig, log, nextStep, nextUp, nowIso, openRecord, otherChat, pathsOf, readJson, readLines, readRecord, readState, sameChat, sameCommit, tidyState, turnNow, unitMark, writeState } from './crew.mjs'
import { aside, asksSomething, classify, hasLine, isGo, standing } from './message.mjs'
import { judge } from './guard.mjs'
import { TOOLS, callsOf, context, grantLine, onwardAnswer, read, textOf, verdict } from './tools.mjs'
import { freshen, pieces, rulesOf } from './rules.mjs'
import { LIMITS } from './wake.mjs'

const [use, event] = process.argv.slice(2)
const home = homeOf(process.argv, import.meta.url)
const named = process.argv.indexOf('--tool'), tool = named < 0 ? 'claude' : process.argv[named + 1]
// one Codex program serves every chat, so what stands there is not this chat's id: Orca is asked instead
const CHAT = tool === 'codex' ? null : process.env.ORCA_AGENT_SESSION_ID || null

async function stdin() { process.stdin.setEncoding('utf8'); let s = ''; for await (const c of process.stdin) s += c; return s.replace(/^\uFEFF/, '') }
const mask = (s) => s.replace(/\b(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[abposr]-[\w-]{10,}|glpat-[\w-]{20,})\b/g, '[key masked]')
// what every hook knows of its session. Claude Code starts this script itself, so its parent is the session's program;
// the other two start it from a shell that is gone at once, and there Orca says whether a turn still runs
const seen = (i, chat = CHAT) => ({ at: nowIso(), tool, ...(tool === 'claude' ? { pid: process.ppid } : {}), transcript: i.transcript_path, ...(chat ? { chat } : {}) })

const texts = []                                               // what the model is told beside the message, or as the session starts
const say = (text) => { if (text) texts.push(text) }

/** Topping Out's own hook, given this session's input with these words as the message. Returns the text it answers with. */
function topping(cfg, name, raw, words) {
  const input = words === undefined ? raw : { ...raw, [tool === 'agy' ? 'lastUserInput' : 'prompt']: words }
  const r = spawnSync(process.execPath, [pathsOf(cfg).hook, name, '--tool', tool, '--records', cfg.records], { input: JSON.stringify(input), encoding: 'utf8', timeout: 20000, windowsHide: true })
  // it reports its own failures on stderr and still ends with 0
  if (r.status !== 0 || r.stderr) throw new Error(`Topping Out's words hook failed: ${(r.stderr || String(r.error || `exit ${r.status}`)).trim().split('\n')[0]}`)
  return textOf(tool, r.stdout || '')
}
// a chat runs in the bot's folder: without this a new or compacted session goes looking for its project
const where = () => { const { records } = loadConfig(home); return `[crew] Your project is ${records}. Start every shell command there: cd "${records}" && ... Every path in the charter and in Topping Out's files is relative to it. Who you are and how you work is in ${join(home, '..', 'SOUL.md').replace(/\\/g, '/')}: read it before anything else, unless you have it in front of you.` }

/** The project's own rules, which a normal session in it always has in front of it (engine/rules.mjs). Claude loads its copy
 *  by itself when a session begins, and again after each compaction; the other two are told them here. In between, and when
 *  a session goes on after its program was closed, it hears only that they changed, or are gone. Returns what to note of the
 *  session: nothing while they can't be read, so that the last it had goes on. */
function rules(was, begins) {
  try {
    const cfg = loadConfig(home), its = rulesOf(cfg, tool), mark = its?.mark ?? null, stale = tool === 'claude' && freshen(cfg, its)
    if (its === undefined) return {}
    if (!its && was?.rules) say(`[crew] Your project has no rules of its own any more: what you were given of them (AGENTS.md, CLAUDE.md and what they bring in) no longer holds.`)
    if (its && begins && tool !== 'claude') for (const p of tool === 'agy' ? pieces(its.text) : [its.text]) say(p)
    else if (its && (begins ? stale : (was?.rules ?? null) !== mark)) say(`[crew] You don't have your project's rules in front of you as they are now. Read them before you go on, in ${cfg.records}: ${its.names.join(', ')}.`)
    return { rules: mark }
  } catch { return {} }
}
/** Where the method stands in the commission that is bound here, as the start of a session or a compaction finds it. */
function place(i) {
  try {
    const cfg = loadConfig(home), a = readJson(pathsOf(cfg).active)
    const next = a?.tool === tool && a.session === i.session_id && !readRecord(cfg, a.slug).closed && nextStep(cfg, a.slug)
    if (next) say(`[crew] ${next}`)
  } catch {}
}

/** The open commission, when it is still bound to a session that answered in this chat before: the chat was switched to
 *  another program, or cleared. Null when it is none of this chat's. same: that it is this chat is known, not only likely. */
function earlier(cfg, active, chat) {
  const s = active && readState(home, active.session)
  if (!s || otherChat(cfg, s.chat, chat)) return null
  const c = readRecord(cfg, active.slug)
  return c.closed ? null : { ...active, amended: !!c.amend, same: sameChat(cfg, s.chat, chat, { self: tool !== 'codex' }) }
}
const readyFor = (slug) => `\`node "${join(home, 'engine', 'ready.mjs').replace(/\\/g, '/')}" ${slug}\``
const askAgain = (slug) => `Run ${readyFor(slug)} and ask for the owner's go (SOUL.md, "Starting").`

// why a go of the owner's, or a yes, started nothing, by what their last message from the Superintendent asked
const UNCLEAR = {
  question: 'The owner\'s go answers your last message, and that asked them something else',
  none: 'The owner\'s yes may answer something else in your last message, and only a plain go is clear',
  unread: 'The owner said go, and your last message can\'t be read here, so nobody can say what it answers'
}

/**
 * What a message of the owner's does to the commission: { words, note }. `words` is what Topping Out's hook is given, and
 * `note` what the Superintendent is told once that has bound this session. It takes something they typed, one of three:
 * their go, to the charter they were just shown; any message, in a chat they switched or cleared under a grant they gave;
 * or a grant line of their own. For the first two the line is written out here, and the words log has it with the reason
 * and with what they did type.
 */
function meaning(cfg, { session, words, typed, ask, before, mine, chat }) {
  const written = (a, why) => `${grantLine(a)} [the bot's hook wrote this line out: ${why}. What they typed comes next] ${words}`
  // on Codex "/goal" can't be typed: Orca makes a goal of Codex's own of it, and no hook sees the line
  const own = words.replace(/^\s*(?=commission:\s*\S+\s*@\s*[0-9a-f]{7,40}\b)/, '/goal ')
  if (/^\s*\/goal commission:/.test(own)) return { words: own }
  const go = isGo(words.replace(/^\s*\[voice\]/, ''))
  // a yes answers a question for it. A plain go does too when the last message asked nothing
  const meant = ask?.last === 'go' || (ask?.last === 'none' && /\b(go|start|begin)\b/i.test(words))
  if (go && meant && !typed) { say('[crew] The owner said go in a voice message, and a go has to be typed. Ask them to type it.'); return { words } }
  if (go && meant) {
    writeState(home, session, { ask: null })
    const g = grantable(cfg, ask.slug)
    if (g.ok && g.mark === ask.mark) {
      const more = ask.more ? ' They said more since they were shown the plan. If any of it changes the plan, or this go answers something else, don\'t start: record that with `wait stop`, and ask them.' : ''
      const next = g.recorded ? 'Your first reply is the recovery report.' : `Record it first (\`${cfg.python || 'python'} .claude/skills/f-commission/commission.py foreman/commissions/${g.slug}/COMMISSION.json grant\`), then ${g.again ? 'go on with the work' : 'run the playbook\'s first hour'}.`
      return { words: written(g, 'the owner was shown this charter and asked for their go'), note: `[crew] The owner's go is the grant: this chat runs the commission ${g.slug} now, on ${g.charter} @ ${g.commit}.${more} ${next}` }
    }
    say(`[crew] The owner said go, and nothing was granted: ${!g.ok ? g.why : sameCommit(g.commit, ask.commit) ? 'the goals, the money or who merges have changed in the record since you asked.' : `the charter was at ${ask.commit} when you asked, and is at ${g.commit} now.`} Tell them, and put that right. ${askAgain(ask.slug)}`)
    return { words }
  }
  const from = mine ? null : earlier(cfg, before, chat)
  if (from?.same && !from.amended && typed) {
    const did = from.tool === tool ? 'cleared this chat' : `switched this chat to ${TOOLS[tool].name}`
    return { words: written(from, `the owner ${did}, and the grant they gave goes on in it`), note: `[crew] The commission ${from.slug} goes on here with this message: the owner ${did}, and the grant stays as it was. What you were handed of the chat before is a lead, not memory. Your first reply is the recovery report.` }
  }
  // left to itself the model answers, and forgets to ask again
  if (ask) say(`[crew] ${(go && UNCLEAR[ask.last]) || 'The owner has not said go'}, so the commission ${ask.slug} has not started. Answer them. If what they say changes the plan, change the charter first, and show them the plan again: run ${readyFor(ask.slug)}. If not, the plan they were shown still stands, so end your message with its line: ${ask.line}`)
  else if (from) say(`[crew] The commission ${from.slug} is still bound to the session that answered in this chat before you${from.tool === tool ? '' : `, on ${TOOLS[from.tool]?.name ?? from.tool}`}, so no grant covers anything here yet. Do no work on it, whatever the chat before this says. ${from.amended ? 'Its charter was changed since the owner\'s last grant, so say what changed. ' : ''}${from.same && !from.amended ? 'Ask the owner to type any message here: with that it goes on in this chat.' : askAgain(from.slug)}`)
  else if (go && !mine) say('[crew] This go started nothing: the owner had not just been shown a charter and asked for it. If you need it, show them the plan and ask again (SOUL.md, "Starting"). If it answers something else, go on.')
  return { words }
}

function prompt(raw, i, more = {}) {
  if (i.helper) return                                         // what a helper agent is asked is nobody's message
  let soul; try { soul = readFileSync(join(home, '..', 'SOUL.md'), 'utf8') } catch {}
  const was = readState(home, i.session_id)
  // a message that came while a turn ran is not what opened it, so Orca is asked only when the chat was at rest. Outside
  // Claude nothing says that a turn was stopped, so there it always is
  let turn; const orca = () => { try { turn ??= (tool !== 'claude' || was?.phase !== 'busy') && turnNow(loadConfig(home), { chat: CHAT ?? was?.chat, text: i.prompt }) } catch { turn = false } return turn || null }
  const m = classify(i.prompt, { soul, asked: () => orca()?.lastAsked ?? null })
  const chat = CHAT ?? was?.chat ?? orca()?.id ?? null
  // typed_at: what the owner typed answers an item, and the question for their go once they were shown it; a [voice]
  // message is theirs too, but never their word (RULES.md). pushed: how often a turn was sent on starts anew with a
  // message of theirs, and with a wake
  const typed = !m.kind && !/^\s*\[voice\]/.test(m.words), shown = was?.ask?.last ? was.ask : null
  const given = more.rules === undefined ? rules(was, false) : {}
  const notes = m.kind ? (m.kind === 'wake' ? { pushed: null } : {}) : { owner_at: nowIso(), stopped_at: null, pushed: null, nudged: null, ...(typed ? { typed_at: nowIso(), ...(shown ? { ask: { ...shown, more: true } } : {}) } : {}) }
  writeState(home, i.session_id, { ...seen(i, chat), ...more, ...given, phase: 'busy', background: 0, error: null, ...notes })
  const cfg = loadConfig(home), file = pathsOf(cfg).active
  const mine = (a) => !!a && a.tool === tool && a.session === i.session_id
  if (m.kind === null) {
    // SOUL.md: outside Claude a message without this line means that no hook runs. Codex takes or skips each one by itself
    const wait = tool === 'codex' && approval(cfg)
    if (tool !== 'claude') say(wait ? `[crew] Codex may be skipping the guard: some of the bot's hooks wait for the owner's approval. Do no work on a commission. Ask the owner to run this in a terminal, and stop: ${wait}` : '[crew] The guard is on.')
    const before = readJson(file)
    const { words, note } = wait ? m : meaning(cfg, { session: i.session_id, words: m.words, typed, ask: shown, before, mine: mine(before), chat })
    const answer = topping(cfg, tool === 'agy' ? 'invocation' : 'prompt', raw, words), now = readJson(file)
    if (note) say(mine(now) ? note : '[crew] Topping Out\'s hook didn\'t take the owner\'s message as the grant, so nothing is bound here. Do no work, and tell them.')
    say(answer)
    // it was moved here: this session has seen none of the work, so it starts as after a compaction
    if (mine(now) && before && !mine(before) && before.slug === now.slug) { say(topping(cfg, 'session', { ...raw, source: 'startup' })); place(i) }
    return
  }
  log(home, 'messages.jsonl', { session: i.session_id, kind: m.kind })
  const wakeFile = join(home, 'WAKE.md').replace(/\\/g, '/')
  if (m.kind !== 'wake') return say(aside(m.kind, { wakeFile }))
  const active = readJson(file), bound = mine(active)
  const last = readLines(join(home, 'log', 'wakes.jsonl')).filter((e) => e.event === 'wake' || e.event === 'woken').at(-1)
  log(home, 'wakes.jsonl', { event: 'woken', session: i.session_id, bound })
  if (active && !bound) {
    const from = earlier(cfg, active, chat)
    return say(`[crew] The timer wrote this, not the owner. This session is not the one the open commission is bound to, so do no work on it. Tell the owner in one line that ${from?.same && !from.amended ? 'it goes on here as soon as they type any message in this chat' : 'it needs their go to go on here, and that they can ask you for that'}, and stop.`)
  }
  // the check that let this wake through wrote why just before it; a run started by hand has no such line
  const why = last?.event === 'wake' && Date.now() - Date.parse(last.at) < 6 * 3600000 ? last : {}
  say(aside('wake', { why: why.why, count: why.count, max: { ...LIMITS, ...cfg.limits }.wakes, next: active && nextStep(cfg, active.slug), wakeFile }))
}

/** agy runs this before every model call, and gives the last message each time. Topping Out's hook counts the messages in
 *  the transcript, looks there for a compaction, and writes down that it ran: so it goes first, without any words. */
function invocation(raw, i) {
  if (i.helper) return
  const cfg = loadConfig(home), was = readState(home, i.session_id)
  const again = topping(cfg, 'invocation', raw, '')
  const input = readJson(join(pathsOf(cfg).commissions, '.agy', `${String(i.session_id).replace(/[^A-Za-z0-9_-]/g, '_')}.json`))?.inputs ?? i.prompt
  if (!was || again) say(where())
  const given = !was || again ? rules(was, true) : null
  say(again)
  if (again) place(i)
  if (input !== was?.input) return prompt(raw, i, { input, ...given })
  if (given) writeState(home, i.session_id, given)
  if (was.phase !== 'busy') writeState(home, i.session_id, { ...seen(i), phase: 'busy', background: 0 })      // it goes on by itself: background work ended
}

/** What the owner reads last when a turn ends; undefined when it can't be told. agy doesn't say, and its transcript does. */
const lastSaid = (i) => (tool === 'agy' ? readLines(i.transcript_path).filter((l) => l.type === 'PLANNER_RESPONSE').at(-1)?.content : i.last_assistant_message) || undefined

/**
 * A turn is ending: the plan the owner's next words answer, as { ask }, and what is wrong with this message when their go
 * to it would start nothing. A plan it asks for has to be the one ready.mjs printed last, word for word as it would print
 * it now: the goals and the money stand in the record, and can change without the charter. One it doesn't ask for again
 * stays as they were shown it.
 */
function asking(was, said) {
  const noted = was?.ask, asks = hasLine(said)
  if (!noted) return { ask: null, wrong: asks && 'asks for that, and it would start nothing: the check didn\'t run' }
  const g = grantable(loadConfig(home), noted.slug), ask = standing(noted, said), { slug } = noted
  if (!ask) return { ask, slug, wrong: g.ok && (said === undefined ? 'can\'t be read here, so their go to it would start nothing' : 'doesn\'t ask for that') }
  if (noted.last && !asks) return { ask, slug, wrong: !(g.ok && g.mark === noted.mark) && 'doesn\'t tell them that the plan was changed since they were shown it' }
  if (!g.ok) return { ask: null, slug, wrong: `asks for that, and it would start nothing. ${g.why} Put that right`, fix: true }
  const printed = readJson(join(home, 'shown.json'))
  if (printed?.slug !== slug || printed.mark !== g.mark) return { ask: null, slug, wrong: 'asks for that, and it would start nothing: something in the plan was changed after the check printed it' }
  return { ask: { ...ask, commit: g.commit, mark: g.mark, line: g.line } }
}
/** What sends a turn on that leaves the owner with nothing their go would count for, once for each message of theirs: what
 *  is wrong with a plan (above), a line to paste, or a changed charter they weren't asked about. Else null. */
function unasked(i, was, { ask, slug, wrong, fix }, said) {
  try {
    if (was?.nudged || was?.stopped_at || existsSync(join(home, 'HOLD'))) return null
    const cfg = loadConfig(home), a = readJson(pathsOf(cfg).active), line = /\/goal commission:\s*foreman\/commissions\/([\w-]+)\//.exec(said ?? '')?.[1]
    const changed = !ask && a?.tool === tool && a.session === i.session_id && readRecord(cfg, a.slug).amend ? a.slug : null, about = slug ?? line ?? changed ?? '<commission>'
    const what = wrong || (line ? 'gives them a line to paste' : changed && 'doesn\'t ask for that')
    if (!what) return null
    log(home, 'wakes.jsonl', { event: 'sent-on', commission: about, for: 'the go' })
    return { nudged: true, why: `[crew] The owner starts a commission, and a change to one, by typing go. Your message ${what}${fix ? ', run' : '. If the plan is ready, run'} ${readyFor(about)}, and end your message with its line, so that their go counts. If you need something else from them first, just end your turn.` }
  } catch { return null }
}
/** A turn is ending: what sends it on, when the commission has work left and nothing holds it; null when it may end. This
 *  does what "/goal" did for a pasted line, for all three programs. The timer is there for what this doesn't catch. */
function onward(i, was) {
  try {
    if (was?.stopped_at || (i.ended && i.ended !== 'NO_TOOL_CALL') || existsSync(join(home, 'HOLD'))) return null
    const cfg = loadConfig(home), a = readJson(pathsOf(cfg).active)
    if (!a || a.tool !== tool || a.session !== i.session_id) return null
    const c = openRecord(cfg, a.slug), open = [...c.waiting, ...c.lost]
    if (c.closed || c.amend || open.some((w) => w.kind === 'stop')) return null
    const units = unitMark(cfg, a.slug), n = was?.pushed?.units === units ? was.pushed.n + 1 : 1
    if (n > { ...LIMITS, ...cfg.limits }.onward) return null
    log(home, 'wakes.jsonl', { event: 'sent-on', commission: a.slug, count: n })
    const items = open.map((w) => w.id), one = items.length === 1, next = nextStep(cfg, a.slug)
    return { pushed: { n, units }, why: `[crew] The commission ${a.slug} isn't finished, and no stop is recorded, so carry on with its next step.${next ? ` ${next}` : ''}${items.length ? ` Item${one ? '' : 's'} ${items.join(', ')} still wait${one ? 's' : ''} for the owner: do the work that doesn't depend on ${one ? 'it' : 'them'}.` : ''} If something you started still runs, wait for it${tool === 'codex' ? ' within this turn' : ' with a background command'}. If the owner told you to pause, or nothing can go on without them, record that (\`commission.py <file> wait stop --text "<why>"\`), tell them in one line, and end your turn.` }
  } catch { return null }
}

/** A turn is ending with no commission at work and one drafted to come next: sent on once, to ask for their go. Not when
 *  the owner was shown its plan already, or was asked something else. */
function upNext(i, was, { ask }, said) {
  try {
    if (ask || was?.stopped_at || asksSomething(said) || (i.ended && i.ended !== 'NO_TOOL_CALL') || existsSync(join(home, 'HOLD'))) return null
    const n = nextUp(loadConfig(home))
    if (!n || was?.next === n.slug) return null
    log(home, 'wakes.jsonl', { event: 'sent-on', commission: n.slug, for: 'the next commission' })
    return { next: n.slug, why: `[crew] The commission ${n.after} is closed, and ${n.slug} is drafted to come after it. ${askAgain(n.slug)} If you need something else from them first, just end your turn.` }
  } catch { return null }
}

function state(raw, i) {
  if (i.helper) return
  const was = readState(home, i.session_id)
  const now = seen(i)
  if (event === 'SessionStart') {
    const again = i.source !== 'compact' && was?.phase === 'busy' && was.pid !== now.pid            // it was in a turn when its program went
    say(where())
    writeState(home, i.session_id, { ...now, at: was && !again ? was.at : now.at, phase: again ? 'cut' : was?.phase || 'idle', ended: null, ...rules(was, i.source !== 'resume') })
    tidyState(home)
    place(i)
  } else if (event === 'Stop') {
    if (tool !== 'claude' && i.error) return                   // how it ended is for Orca to say, as for a turn that runs no hook at all (engine/should-wake.mjs)
    const running = (i.background_tasks || []).filter((t) => !/^(completed|failed|killed|stopped|cancell?ed)$/.test(t?.status || ''))
    const background = running.length + (i.session_crons || []).length + (i.idle === false ? 1 : 0), said = lastSaid(i)
    let plan = { ask: null }; try { plan = asking(was, said) } catch {}                       // their next words answer what they read last
    const { why, ...sent } = (!background && (unasked(i, was, plan, said) ?? onward(i, was) ?? upNext(i, was, plan, said))) || {}
    writeState(home, i.session_id, { ...now, phase: why ? 'busy' : 'idle', background, error: null, ...(was?.ask ? { ask: plan.ask } : {}), ...sent })
    noteOpen()
    if (why) return onwardAnswer(why)
  } else if (event === 'StopFailure') {
    writeState(home, i.session_id, { ...now, phase: 'failed', background: 0, error: i.error || 'unknown', error_text: String(i.error_details || i.last_assistant_message || '').slice(0, 300) })
  } else if (event === 'Interrupt') {
    // only the owner's own Stop holds the waking, until they write again; one by a program is a turn that was cut off
    const theirs = !i.source || i.source === 'user'
    writeState(home, i.session_id, { ...now, phase: theirs ? 'idle' : 'failed', background: 0, error: theirs ? null : `interrupted by the ${i.source}`, ...(theirs ? { stopped_at: now.at } : {}) })
  } else if (event === 'SessionEnd') { if (was) writeState(home, i.session_id, { ended: now.at }) } else throw new Error(`unknown event ${event}`)
}

/** Keeps the crew's own list of open items up to date: before every call, since the call may put an older record back. */
function noteOpen() { try { const cfg = loadConfig(home), a = readJson(pathsOf(cfg).active); if (a) openRecord(cfg, a.slug) } catch {} }

function guard(raw, i) {
  if (!i.tool_name) throw new Error('the hook was given no tool to check')
  // a turn that carried on after a stop hook sends no message, so a tool call is what says it works again
  try { if (!i.helper && readState(home, i.session_id)?.phase !== 'busy') writeState(home, i.session_id, { ...seen(i), phase: 'busy', background: 0 }) } catch {}
  noteOpen()
  let cfg = null, known = null
  const facts = new Proxy({}, { get: (_, k) => { cfg ??= loadConfig(home); known ??= guardFacts(cfg, { ...i, tool }); return known[k] } })
  let v = null, call = null
  const calls = callsOf(tool, i)
  for (const c of calls) {
    const r = judge({ cwd: i.cwd, subagent: i.helper, facts, ...c })
    if (r) { v = r; call = c.input }
    if (r?.deny) break
  }
  // the one question whose answer grants something: which commission it is about is noted here, where the session is
  // known. At which commit is seen when the turn ends (asking, above)
  const about = !i.helper && !v?.deny && /\bnode(?:\.exe)?["']?\s[^\n;|&]*[\\/]crew[\\/]+engine[\\/]+ready\.mjs["']?\s+["']?([\w-]+)/.exec(calls.map((c) => c.input?.command ?? '').join('\n'))?.[1]
  if (about) try { writeState(home, i.session_id, { ask: { slug: about, at: nowIso() } }) } catch {}
  const answer = verdict(tool, v?.deny && `[crew] ${v.deny}`)
  if (v) {
    const { act, deny, ...detail } = v
    try { cfg ??= loadConfig(home) } catch {}                  // a refusal that needed no facts is still logged under its commission
    const active = cfg && readJson(pathsOf(cfg).active)
    log(home, 'guard.jsonl', { session: i.session_id, slug: active?.slug ?? null, tool: i.tool_name, act, ...detail, ...(deny ? { deny } : {}), call: mask(String(call?.command ?? call?.file_path ?? '')).replace(/\s+/g, ' ').slice(0, 240) })
  }
  if (answer) console.log(answer)
}

const uses = { prompt, invocation, state, guard }
if (!uses[use] || !TOOLS[tool] || (use === 'state' && !event)) { console.error('usage: hook.mjs prompt | invocation | state <event> | guard  [--tool claude|codex|agy] [--home <bot folder>/crew]'); process.exitCode = 1 } else {
  const text = await stdin()
  let raw
  try { raw = JSON.parse(text || '{}') } catch { raw = null }
  let done
  try {
    if (!raw) throw new Error('the hook was given no readable input')
    done = uses[use](raw, read(tool, raw))
  } catch (e) {
    if (use === 'guard') { console.error(`[crew] the guard failed, so this was refused: ${e.message}`); process.exitCode = 1 } else {
      try { if (existsSync(home)) log(home, 'wakes.jsonl', { event: 'fault', where: use, why: e.message.slice(0, 300) }) } catch {}
      if (use === 'state') console.error(`[crew] ${e.message}`)
      else say(`[crew] The message hook failed, so this message may be missing from the owner's words log. Tell the owner: ${e.message}`)
    }
  }
  const out = use === 'guard' ? '' : (use === 'state' && done) || context(tool, use === 'state' ? event : 'UserPromptSubmit', texts)
  if (out) console.log(out)
}
