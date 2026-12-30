#!/usr/bin/env node
// Codex and agy let a call go ahead when its hook breaks, takes too long or answers rubbish, and neither has a setting
// against that (Claude Code has one: "onFailure": "block"). So for them the guard is started through this file, which
// refuses the call whenever the guard gives no proper answer:
//
//   node gate.mjs codex|agy
//
// It uses nothing of the crew's but the guard's own program, so a broken file there is a refusal too.
import { spawnSync } from 'node:child_process'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const tool = process.argv[2], LIMIT = Number(process.env.CREW_GATE_MS) || 90000                    // the hook's own limit is 120 seconds
const refuse = (why) => {
  const reason = `[crew] the guard failed, so this was refused: ${why}. Tell the owner if it goes on.`
  return JSON.stringify(tool === 'agy' ? { decision: 'deny', reason } : { hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: reason } })
}
let input = ''
process.stdin.setEncoding('utf8'); for await (const c of process.stdin) input += c
const r = spawnSync(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), 'hook.mjs'), 'guard', '--tool', tool, ...process.argv.slice(3)], { input, encoding: 'utf8', timeout: LIMIT, windowsHide: true })
const out = (r.stdout || '').trim()
let ok = r.status === 0
try { JSON.parse(out) } catch { ok = false }                                                      // it always answers: "{}" when it has nothing against the call
const said = () => {                                                                              // the error itself, not the line of code Node prints above it
  const lines = (r.stderr || String(r.error || '')).split('\n').map((l) => l.trim())
  return (lines.find((l) => /^\w*Error\b.*: /.test(l)) ?? lines.find((l) => l.startsWith('[crew] ')) ?? '').replace(/^\[crew\] the guard failed, so this was refused: /, '').slice(0, 300) || 'it gave no answer'
}
if (!ok) console.log(refuse(r.error?.code === 'ETIMEDOUT' ? 'it took too long' : said()))
else if (tool === 'agy' || out !== '{}') console.log(out)
