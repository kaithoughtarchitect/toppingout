// Wait for a NEW finished turn of one confirmed session only.
// Exit: 0 = new stop, 2 = timeout, 3 = usage/read error, 4 = quiet without a report (below).
// Default log: ~/.pi/agent/foreman-stops.log (written by pi-extension/foreman-stop.ts).
// A pi that still loads an older stop extension writes a different path; pass --log.
//
// --report <file>, as often as needed: a session that runs its own tests and reviewers ends its turn many times before it is
// done. With it a stop counts only when it ends the writing of one of these files: written since the last stop in --seen, and a
// stop after that. When nothing has come from the session for --quiet-minutes (30), it exits 4: it may wait for a long run of its
// own, for an answer, or for a limit to reset.
// --session-file <file>: the session's own file on disk, a sign of life between two stops.
import { readFileSync, statSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

const usage = 'Usage: node stop-watch.mjs --session <uuid> [--log <path>] (--count | --seen <nonnegative-integer>) [--timeout-seconds <positive-integer>] [--report <file>]... [--session-file <file>] [--quiet-minutes <positive-integer>]'
const args = {}, reports = []
for (let i = 2; i < process.argv.length; i++) {
  const key = process.argv[i]
  if (key === '--report' && process.argv[i + 1]) { reports.push(process.argv[++i]); continue }
  if (!key.startsWith('--') || key.slice(2) in args) {
    console.error(usage)
    process.exit(3)
  }
  if (key === '--count') {
    args.count = true
  } else if (['--session', '--log', '--seen', '--timeout-seconds', '--timeout', '--session-file', '--quiet-minutes'].includes(key) && process.argv[i + 1] !== undefined) {
    // --timeout is an alias (greptile-wait.mjs spells it that way); giving both is an error
    const name = key === '--timeout' ? 'timeout-seconds' : key.slice(2)
    if (name in args) { console.error(usage); process.exit(3) }
    args[name] = process.argv[++i]
  } else {
    console.error(usage)
    process.exit(3)
  }
}
const session = args.session
const seen = Number(args.seen)
const timeout = Number(args['timeout-seconds'] ?? 3600)
const quiet = Number(args['quiet-minutes'] ?? 30)
if (!/^[0-9a-f]{8}-[0-9a-f-]{27,}$/i.test(session ?? '') || Boolean(args.count) === ('seen' in args) ||
    (!args.count && (!Number.isSafeInteger(seen) || seen < 0)) ||
    !Number.isSafeInteger(timeout) || timeout <= 0 || !Number.isSafeInteger(quiet) || quiet <= 0 ||
    (reports.length ? args.count : 'session-file' in args || 'quiet-minutes' in args)) {
  console.error(usage)
  process.exit(3)
}
const log = args.log ?? join(homedir(), '.pi', 'agent', 'foreman-stops.log')
const exact = new RegExp(`(?:^|\\s)session=${session}(?:\\s|$)`)
function matchingLines() {
  try {
    return readFileSync(log, 'utf8').split(/\r?\n/).filter(line => exact.test(line))
  } catch (error) {
    if (error.code === 'ENOENT') return []
    console.error(`Cannot read stop log: ${error.message}`)
    process.exit(3)
  }
}
const MINUTE = Number(process.env.FOREMAN_WATCH_MINUTE_MS) || 60000             // the tests have a shorter one
// Both in whole seconds, as the log has them. NaN when there is none, and a comparison with NaN is never true.
const written = (file) => { try { return Math.floor(statSync(file).mtimeMs / 1000) } catch { return NaN } }
const stamp = (line) => Math.floor(Date.parse(String(line).split(' ')[0]) / 1000)
if (args.count) {
  console.log(matchingLines().length)
} else {
  const began = Date.now(), deadline = began + timeout * 1000
  function poll() {
    const lines = matchingLines()
    const there = reports.filter((file) => written(file)), fresh = there.filter((file) => !(written(file) <= stamp(lines[seen - 1])))
    const done = fresh.filter((file) => !(stamp(lines.at(-1)) < written(file)))
    if (lines.length > seen && (!reports.length || done.length)) {
      console.log(`TURN END: session=${session} ${seen} -> ${lines.length}`)
      console.log(lines.at(-1))
      for (const file of done) console.log(`REPORT: ${file}`)
      return
    }
    const life = Math.max(began / 1000, ...[stamp(lines.at(-1)), written(args['session-file'])].filter(Boolean))
    if (reports.length && Date.now() / 1000 - life >= quiet * MINUTE / 1000) {
      console.error(`QUIET: session=${session} count=${lines.length}, no report with a stop after it, and nothing from the session for ${quiet} minutes. Read its pane.`)
      for (const file of there) console.error(`THERE: ${file}${fresh.includes(file) ? '' : ', from before the last stop you had seen'}`)
      process.exitCode = 4
      return
    }
    if (Date.now() >= deadline) {
      console.error(`TIMEOUT: session=${session} count=${lines.length}`)
      process.exitCode = 2
      return
    }
    setTimeout(poll, 1000)
  }
  poll()
}
