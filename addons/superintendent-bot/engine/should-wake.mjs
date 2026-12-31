#!/usr/bin/env node
// The check Orca runs before each timed wake (the automation's --precheck). Orca wakes the chat only when it exits 0.
//
//   node should-wake.mjs [--home <bot folder>/crew] [--dry]
//
//   0  wake
//   3  no wake, for one of the reasons in engine/wake.mjs, and nothing else
//   2  a fault: it couldn't tell. Written to the log first, and shown in Orca's run list; the owner is told after three in a row
//   1  this script itself is broken (Node's own code for a crash): only Orca's run list and `setup.mjs status` can show that
//
// It reads files only: no model, no network. Orca is asked when the owner has to be told something, when a Codex or
// Gemini turn seems to run (no hook says how one ended that was stopped or failed), and on a usage limit.
import { existsSync, readFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { alive, approval, chatsNow, homeOf, lastActivity, loadConfig, log, newerSession, nextUp, nowIso, openRecord, otherChat, pathsOf, plansNow, readJson, readLines, readState, settleAlerts, tellOwner, unitMark, writeJson, writeState } from './crew.mjs'
import { TOOLS } from './tools.mjs'
import { FULL, decide, reminders } from './wake.mjs'

const home = homeOf(process.argv, import.meta.url)
const dry = process.argv.includes('--dry')
const lastFile = join(home, 'log', 'last-check.json')

/** The record with every item that waits, the ones that left it unanswered included. */
const recordOf = (cfg, slug) => { const c = openRecord(cfg, slug); return { ...c, waiting: [...c.waiting, ...c.lost] } }

/** How the bound session's last turn ended, from Orca's line for its chat: null while it runs, or when Orca can't say. */
function endOf(cfg, s, tool, t) {
  if (t?.state !== 'settled' || !(t.at >= Date.parse(s.at))) return null                  // or it is about the turn before
  const at = new Date(t.at).toISOString().replace(/\.\d+Z$/, 'Z')
  if (t.outcome === 'success' || t.outcome === 'superseded') return { at, phase: 'idle' }
  if (t.outcome === 'cancellation') return { at, phase: 'idle', stopped_at: at }          // someone pressed Stop
  if (t.outcome === 'failure') return { at, phase: 'failed', error: plansNow(cfg)[tool]?.used >= FULL ? 'rate_limit' : 'unknown' }
  return { at, phase: 'cut' }                                                             // it died, or nobody saw it end
}

function gather(cfg) {
  const p = pathsOf(cfg)
  const now = Date.now()
  const holdFile = join(home, 'HOLD')
  const x = { now, limits: cfg.limits, hold: existsSync(holdFile) && (readFileSync(holdFile, 'utf8').trim() || true) }
  if (x.hold) return x
  if (!existsSync(p.hook) || !existsSync(p.tool)) throw new Error(`Topping Out's commission skill isn't at ${cfg.records}`)
  x.next = nextUp(cfg)
  x.active = readJson(p.active)
  if (!x.active) { if (existsSync(p.active)) throw new Error(`${p.active} can't be read`); return x }
  x.session = readState(home, x.active.session)
  x.commission = recordOf(cfg, x.active.slug)
  if (!x.session) return x
  const { tool } = x.active
  x.elsewhere = otherChat(cfg, process.env.ORCA_AGENT_SESSION_ID, x.session.chat)
  let row; const chat = () => { if (!row) { const all = chatsNow(cfg); row = all.find((c) => c.self) ?? all.find((c) => c.id === x.session.chat) ?? {} } return row }
  if (tool !== 'claude' && x.session.phase === 'busy') {
    const end = endOf(cfg, x.session, tool, chat().lastTurn)
    if (end) x.session = dry ? { ...x.session, ...end } : writeState(home, x.active.session, { ...end, background: 0 })
  }
  x.lastActivity = lastActivity(x.session)
  x.alive = alive(x.session)
  if (x.session.error === 'rate_limit' && x.session.phase === 'failed') x.plans = plansNow(cfg)
  // bot.json names the agent of the Home chat. Another chat of the bot's may run on one of its own, and nothing says which
  if (cfg.agent && cfg.agent !== TOOLS[tool]?.agent && chat().home !== false) x.switched = cfg.agent
  if ((x.switched || TOOLS[tool]?.agent) === TOOLS.codex.agent) x.approve = approval(cfg)
  const lines = readLines(join(home, 'log', 'wakes.jsonl'))
  const bound = Date.parse(x.active.bound) || 0
  const woken = lines.filter((e) => e.event === 'woken' && Date.parse(e.at) >= bound).at(-1)
  x.strayed = woken && !woken.bound ? readState(home, woken.session) ?? { session: woken.session } : x.session.phase === 'busy' && x.alive !== false ? null : newerSession(home, x.session)
  // a wake that is followed by a new unit line moved something: only the ones since then count
  x.units = unitMark(cfg, x.active.slug)
  const since = Math.max(bound, Date.parse(x.session.owner_at) || 0)
  const wakes = lines.filter((e) => e.event === 'wake').reverse()
  const moved = wakes.findIndex((e) => e.units !== x.units || Date.parse(e.at) <= since)
  x.wakes = moved < 0 ? wakes.length : moved
  return x
}

let cfg = null
const last = readJson(lastFile, {})
try {
  cfg = loadConfig(home)
  const x = gather(cfg)
  const d = decide(x)
  if (dry) console.log(`${d.wake ? 'would wake' : 'no wake'}: ${d.outcome}: ${d.why}`)
  else {
    if (d.stop) {
      const p = pathsOf(cfg)
      const python = cfg.python || (process.platform === 'win32' ? 'python' : 'python3')
      const r = spawnSync(python, [p.tool, p.record(x.active.slug), 'wait', 'stop', '--text', d.stop], { encoding: 'utf8', timeout: 20000, windowsHide: true })
      if (r.status !== 0) throw new Error(`the stop couldn't be recorded: ${(r.stderr || String(r.error || '')).trim().split('\n')[0]}`)
      log(home, 'wakes.jsonl', { event: 'stop', text: d.stop })
      x.commission = recordOf(cfg, x.active.slug)
    }
    // every wake is logged; a run of checks with the same answer is one line, and last-check.json holds the newest
    if (d.wake) log(home, 'wakes.jsonl', { event: 'wake', why: d.why, count: x.wakes + 1, units: x.units, commission: x.active.slug })
    else if (d.outcome !== last.outcome) log(home, 'wakes.jsonl', { event: 'check', outcome: d.outcome, why: d.why })
    writeJson(lastFile, { at: nowIso(), outcome: d.outcome, why: d.why, since: d.outcome === last.outcome ? last.since : nowIso(), faults: 0 })
    // what waits for the owner is shown to them as well, the crew's own stop at once; and what is over is closed again
    if (!x.hold) {
      const open = reminders(x), mine = d.stop && x.commission.waiting.find((w) => w.text === d.stop)
      for (const r of open) if (r.due || (mine && r.key === `wait:${mine.id}:${mine.at}`)) tellOwner(cfg, r)
      if (d.alert) tellOwner(cfg, d.alert)
      settleAlerts(cfg, [...open.map((r) => r.key), ...(d.alert ? [d.alert.key] : [])])
    }
    console.log(`${d.outcome}: ${d.why}`)
  }
  process.exitCode = d.wake ? 0 : 3
} catch (e) {
  const why = String(e.message).split('\n')[0]
  console.error(`[crew] the wake check couldn't tell: ${why}`)
  process.exitCode = 2
  if (!dry && existsSync(home)) {
    try {
      const faults = (last.faults || 0) + 1
      if (last.outcome !== 'fault' || last.why !== why) log(home, 'wakes.jsonl', { event: 'fault', where: 'check', why })
      writeJson(lastFile, { at: nowIso(), outcome: 'fault', why, since: last.outcome === 'fault' ? last.since : nowIso(), faults })
      if (faults === 3 && cfg) tellOwner(cfg, { key: `blind:${nowIso()}`, text: `The wake check has failed three times in a row, so nothing wakes the Superintendent. Reason: ${why}` })
    } catch {}
  }
}
