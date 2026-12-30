#!/usr/bin/env node
// Topping Out: the Superintendent's hooks (Superintendent-Playbook.md, "Continuity"). Node 18+, no dependencies.
//
// One script for Claude Code, Codex and agy (Antigravity's CLI). Each tool's hook config runs it with an event:
//
//   node hook.mjs prompt   --tool <t>   a message the owner submitted: binds the session on the grant line, logs the words
//   node hook.mjs session  --tool <t>   a session starts, resumes or comes back from a compaction: puts the recovery back
//   node hook.mjs precompact --tool claude   tells the summary what to keep word for word
//   node hook.mjs postcompact --tool claude  saves the summary for the drift check
//   node hook.mjs invocation --tool agy      before each model call: finds a new compaction in the transcript, logs words
//   node hook.mjs pretool  --tool <t>   the order guard: no work-order pointer without fresh reads of the job record and charter
//   node hook.mjs posttool --tool <t>   read receipts, and every pointer actually sent
//   node hook.mjs status   --records <root>        the first hour and any time after: is the session bound, what ran
//   node hook.mjs audit    --records <root>        at a job close: pointers sent without the guard's allow (exit 1 if any)
//   node hook.mjs install  --tool <t> --records <root> [--apply]   writes the tool's hook config (plan only without --apply)
//   node hook.mjs --self-test
//
// It acts only in the session the owner's grant line bound (the grant is pasted as a message, so the prompt hook sees
// it): an inspector, a plan-check seat or a second-opinion session started from the same shell has another session id
// and gets nothing. Every hook prints nothing and exits 0 when it has nothing to do, and never blocks anything except the
// order guard's deny. Hooks are a guardrail, not a complete boundary: a crashed hook lets the action through, which the
// audit at each job close reports.
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, realpathSync, statSync, writeFileSync, renameSync, rmSync, mkdtempSync, openSync, readSync, closeSync } from 'node:fs'
import { join, dirname, basename, resolve, relative, sep } from 'node:path'
import { execFileSync, spawnSync, spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { tmpdir } from 'node:os'

const HERE = dirname(fileURLToPath(import.meta.url))
// the grant counts only as a message that starts with it: a prompt that quotes it elsewhere binds nothing
const GRANT = /^\s*\/goal commission:\s*(\S+)\s*@\s*([0-9a-f]{7,40})/
const POINTER = /Read the file .+?, lines \d+ to \d+ only, and carry it out exactly as written/
const POINTERS = new RegExp(POINTER.source, 'g')
const SEND = /\borca(?:\.exe|\.cmd)?\b[^\n;|&]*\bterminal\s+send\b/
const COMPUTED = /\$\(|`|\$\{?[A-Za-z_]/      // text the shell computes, so the hook can't see it
const READ_VERBS = new Set(['cat', 'type', 'get-content', 'gc', 'head', 'tail', 'sed', 'awk', 'less', 'more', 'bat', 'nl', 'grep', 'rg', 'select-string', 'findstr'])
const LIMIT = 9500              // characters of recovery text: under every tool's context cap
const LINE_CAP = 1500           // one unit line or one logged message, at most, in the recovery
const HEARTBEAT_MIN = 10        // agy: the guard refuses pointers when the detector hasn't run for this long
const WHOAMI_MS = 30 * 60000    // status and audit trust the session that ran them, once, for up to 30 minutes (a permission prompt may wait)
const slash = (p) => p.split(sep).join('/')
const cap = (s, n = LINE_CAP) => s.length > n ? s.slice(0, n) + ` ...(cut: ${s.length - n} more characters, in the file)` : s

// ---------- where things are ----------
let RECORDS = null              // the records repo, from --records in the hook command; else the session's git root
function rootOf(cwd) {
  if (RECORDS) return RECORDS
  try { return execFileSync('git', ['-C', cwd, 'rev-parse', '--show-toplevel'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim() }
  catch { return cwd }
}
const comDir = (root) => join(root, 'foreman', 'commissions')
const activeFile = (root) => join(comDir(root), '.active.json')
function active(root) { return readJson(activeFile(root), null) }
const cdir = (root, slug) => join(comDir(root), slug)
const sdir = (root, slug) => join(cdir(root, slug), '.hooks')
function writeJson(p, v) {
  mkdirSync(dirname(p), { recursive: true })
  const t = `${p}.${process.pid}.${Math.random().toString(36).slice(2, 8)}.tmp`
  writeFileSync(t, JSON.stringify(v, null, 2) + '\n')
  for (let k = 0; ; k++) {                                   // Windows refuses a rename while another process reads the file
    try { renameSync(t, p); return } catch (e) { if (k >= 20) { rmSync(t, { force: true }); throw e } sleepMs(15) }
  }
}
function readJson(p, d) { try { return JSON.parse(readFileSync(p, 'utf8').replace(/^\uFEFF/, '')) } catch { return d } }
function sleepMs(ms) { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms) }
// one hook at a time changes a commission's hook state (two parallel reads must not lose a receipt)
function withLock(dir, fn) {
  mkdirSync(dir, { recursive: true })
  const lock = join(dir, '.lock')
  const until = Date.now() + 3000
  for (;;) {
    try { mkdirSync(lock); break } catch (e) {
      if (e.code !== 'EEXIST') throw e
      try { if (Date.now() - statSync(lock).mtimeMs > 5000) { rmSync(lock, { recursive: true, force: true }); continue } } catch {}
      if (Date.now() > until) throw new Error('the hook state is locked by another hook')
      sleepMs(20)
    }
  }
  try { return fn() } finally { rmSync(lock, { recursive: true, force: true }) }
}
const nowIso = () => new Date().toISOString().replace(/\.\d{3}Z$/, 'Z')
function log(root, slug, line) { try { mkdirSync(sdir(root, slug), { recursive: true }); appendFileSync(join(sdir(root, slug), 'hooks.log'), `${nowIso()} ${line}\n`) } catch {} }

// ---------- reading a tool's hook input ----------
function input(raw) { try { return JSON.parse((raw || '').replace(/^\uFEFF/, '') || '{}') || {} } catch { return {} } }
function sessionOf(tool, i) { return tool === 'agy' ? (i.conversationId || null) : (i.session_id || null) }
function cwdOf(tool, i) { return (tool === 'agy' ? (i.cwd || (i.workspacePaths || [])[0]) : i.cwd) || process.cwd() }
function promptOf(tool, i) { return tool === 'agy' ? (i.lastUserInput || '') : (i.prompt || '') }
// the command text of a shell call, or every string argument of a tool call (agy names its args per tool)
function commandOf(tool, i) {
  if (tool === 'agy') { const a = (i.toolCall || {}).args || {}; return Object.values(a).filter((v) => typeof v === 'string').join('\n') }
  return ((i.tool_input || {}).command) || ''
}
function toolNameOf(tool, i) { return tool === 'agy' ? ((i.toolCall || {}).name || '') : (i.tool_name || '') }
function readPathOf(tool, i) {
  const n = toolNameOf(tool, i)
  if (tool === 'claude' && n === 'Read') return (i.tool_input || {}).file_path || ''
  if (tool === 'agy' && /read_file/.test(n)) return ((i.toolCall || {}).args || {}).Path || commandOf(tool, i)
  return ''
}
// the parts of a shell command that read a file: a segment whose first word is a reading command. "git add <file>",
// "echo ... >> <file>" or a commit message that says "more" read nothing.
// A wrapped command (bash -lc "...", powershell -Command "...", cmd /c ...) is unwrapped; a separator inside quotes
// separates nothing.
export function shellReads(cmd, depth = 0) { return segments(cmd).flatMap((s) => segmentReads(s, depth)) }
export function segments(cmd) {
  const out = []
  let cur = '', q = null
  const closes = (k, ch) => { for (let j = k + 1; j < cmd.length; j++) { if (cmd[j] === '\\' && ch === '"') { j++; continue } if (cmd[j] === ch) return true } return false }
  for (let k = 0; k < cmd.length; k++) {
    const ch = cmd[k]
    if (q) { cur += ch; if (q === '"' && ch === '\\' && k + 1 < cmd.length) { cur += cmd[++k]; continue } if (ch === q) q = null; continue }
    if (ch === '\\' && k + 1 < cmd.length) { cur += ch + cmd[++k]; continue }
    if ((ch === '"' || ch === "'") && closes(k, ch)) { q = ch; cur += ch; continue }   // an unpaired quote (it's) is a letter
    if (ch === '\n' || ch === '\r' || ch === ';') { out.push(cur); cur = ''; continue }
    if ((ch === '&' || ch === '|') && cmd[k + 1] === ch) { out.push(cur); cur = ''; k++; continue }
    if (ch === '|') { out.push(cur); cur = ''; continue }
    cur += ch
  }
  out.push(cur)
  return out.map((x) => x.trim()).filter(Boolean)
}
// options that make grep, rg or sed put none of a file's text into the session: a test, a count, a list of
// names, an in-place edit. Only option words count, never the pattern or a quoted argument, and case matters
// (grep -C is context, -c a count). The value of an option that takes one (-e PATTERN) is skipped.
const QUIET = {
  grep: { quiet: 'qlcL', value: 'efmABCdD', long: /^--(quiet|silent|count|files-with-matches|files-without-match)(=|$)/,
    longValue: /^--(regexp|file|max-count|context|after-context|before-context)$/ },
  rg: { quiet: 'qlc', value: 'efmABCgtTjMrE', long: /^--(quiet|count|count-matches|files|files-with-matches|files-without-match)(=|$)/,
    longValue: /^--(regexp|file|max-count|context|after-context|before-context|glob|type|type-not|replace)$/ },
  sed: { quiet: 'i', value: 'ef', long: /^--in-place(=|$)/, longValue: /^--(expression|file)$/ },
}
function onlyTestsOrEdits(w, args) {
  const q = QUIET[w]
  if (!q) return false
  const words = args.match(/"(?:[^"\\]|\\.)*"|'[^']*'|\S+/g) || []
  for (let i = 0; i < words.length; i++) {
    const t = words[i]
    if (t === '--') break
    if (t.startsWith('--')) {
      if (q.long.test(t)) return true
      if (q.longValue.test(t)) i++
      continue
    }
    if (!/^-[A-Za-z]/.test(t)) continue
    for (let k = 1; k < t.length && /[A-Za-z]/.test(t[k]); k++) {
      if (q.quiet.includes(t[k])) return true
      if (q.value.includes(t[k])) { if (k === t.length - 1) i++; break }   // -e PATTERN: the next word is its value
    }
  }
  return false
}
function segmentReads(seg, depth) {
  let s = seg.replace(/^[\s(&]+/, '')
    .replace(/^\$[A-Za-z_][\w:]*\s*=\s*/, '')                       // $a = Get-Content f
    .replace(/^(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)+/, '')              // VAR=x cat f
  const pre = s.match(/^(?:(?:sudo|env|time|nice|nohup|command|exec|wsl)(?:\.exe)?\s+(?:-\S+\s+)*)+/)
  if (pre && /\bcommand\s+(?:-\S+\s+)*-[A-Za-z]*[vV]\b/.test(pre[0])) return []   // command -v names a program and runs nothing
  s = s.slice(pre ? pre[0].length : 0).replace(/^[\s(&]+/, '')
  const m = s.match(/^("[^"]+"|'[^']+'|\S+)\s*([\s\S]*)$/)          // a program path in quotes may hold spaces
  if (!m) return []
  const w = basename(m[1].replace(/^["']+|["']+$/g, '').replace(/\\/g, '/')).toLowerCase().replace(/\.exe$/, '')
  if (READ_VERBS.has(w)) {
    // a command that only tests or edits the file puts none of its text into the session
    if (onlyTestsOrEdits(w, m[2])) return []
    return [s]
  }
  if (depth >= 3 || !/^(bash|sh|zsh|dash|powershell|pwsh|cmd)$/.test(w)) return []
  const im = w === 'cmd' ? m[2].match(/(?:^|\s)\/[ck]\s+([\s\S]*)$/i)
    : /^(powershell|pwsh)$/.test(w) ? m[2].match(/(?:^|\s)-(?:command|c)\s+([\s\S]*)$/i)
      : m[2].match(/(?:^|\s)-[a-z]*c[a-z]*\s+([\s\S]*)$/)
  if (!im) return []
  let inner = im[1].trim()
  const qm = inner.match(/^(["'])([\s\S]*)\1$/)
  if (qm) inner = qm[2]
  return shellReads(inner, depth + 1)
}
// the text a send carries: { text, seen }. seen is false when the shell computes it, or it comes from a file or stdin.
export function sendText(cmd) {
  const sends = segments(cmd).filter((x) => SEND.test(x))
  if (/\bxargs\b/.test(cmd) && sends.length) return { text: '', seen: false }
  let text = '', seen = true
  for (const seg of sends) {
    if (/--text-file\b|--stdin\b/.test(seg)) { seen = false; continue }
    const m = seg.match(/--text(?:=|\s+)("(?:[^"\\]|\\.)*"|'[^']*'|\S+)/)
    if (!m) continue
    const v = m[1]
    if (v.startsWith("'")) { text += v.slice(1, -1); continue }       // single quotes: the shell computes nothing
    if (/^[(@{]/.test(v) || COMPUTED.test(v)) seen = false           // PowerShell (Get-Content ...), @args, {braces}
    text += v.replace(/^"|"$/g, '')
  }
  return { text, seen }
}

// the session a hook runs in is the commission's only if the grant line bound it
function bound(root, tool, i) {
  const a = active(root)
  const id = sessionOf(tool, i)
  if (!a || !id || a.tool !== tool || a.session !== id) return null
  return a
}

// ---------- the recovery text ----------
function findRecoveryPrompt(root) {
  for (const p of [join(root, 'foreman', 'method', 'templates', 'RECOVERY-PROMPT.txt'), join(HERE, '..', '..', '..', 'templates', 'RECOVERY-PROMPT.txt'),
    join(root, 'templates', 'RECOVERY-PROMPT.txt')]) {
    if (existsSync(p)) return readFileSync(p, 'utf8').trim()
  }
  return 'Context recovery: read the latest unit line, the charter at its granted commit and the job record before anything else; give the recovery report with a source for every field.'
}
// the latest unit line under foreman/jobs: "UNIT <ISO 8601 time with its zone> | ...". A line whose time doesn't parse
// (a template's "UNIT <time>", a date with no time) is skipped and counted, never taken as the latest.
// The unit lines live in the job file once work order 1 has created it, and before that (the first hour, a job's site
// walk and plan) in the commission's record, foreman/commissions/<slug>/COMMISSION-RECORD-<slug>.md.
export function latestUnit(root, slug) {
  const dirs = [join(root, 'foreman', 'jobs'), ...(slug ? [cdir(root, slug)] : [])]
  let best = null
  const skipped = []
  const walk = (d, deep) => {
    let names = []
    try { names = readdirSync(d) } catch { return }
    for (const n of names.sort()) {
      const p = join(d, n)
      let st; try { st = statSync(p) } catch { continue }
      if (st.isDirectory()) { if (deep) walk(p, deep); continue }
      if (!n.endsWith('.md')) continue
      readFileSync(p, 'utf8').split(/\r?\n/).forEach((line, k) => {
        const m = line.match(/^UNIT (\S+)/)
        if (!m || m[1].startsWith('<')) return               // a template's example line, not a unit line
        const t = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(m[1]) && /(Z|[+-]\d{2}:?\d{2})$/.test(m[1]) ? Date.parse(m[1]) : NaN
        if (!Number.isFinite(t)) { skipped.push(`${slash(relative(root, p))}:${k + 1}`); return }
        if (!best || t >= best.t) best = { t, at: m[1], line: cap(line), file: slash(relative(root, p)) }
      })
    }
  }
  walk(dirs[0], true)
  if (dirs[1]) walk(dirs[1], false)                       // the record only: not .hooks/ or compactions
  return { unit: best, skipped }
}
function commission(root, slug) { return readJson(join(cdir(root, slug), 'COMMISSION.json'), null) }
function pinCheck(root, c) {
  if (!c || !c.charter) return 'not checked: no COMMISSION.json'
  const r = spawnSync('git', ['-C', root, 'diff', '--quiet', c.charter.commit, '--', c.charter.path], { stdio: 'ignore' })
  return r.status === 0 ? 'unchanged' : r.status === 1 ? 'CHANGED since the granted commit: stop and tell the owner' : 'not checked: git could not compare'
}
function wordsSince(root, slug, t) {
  let lines = []
  try { lines = readFileSync(join(cdir(root, slug), 'OWNER-WORDS.md'), 'utf8').split(/\r?\n/) } catch {}
  return lines.filter((l) => { const m = l.match(/^- (\S+) /); return m && Number.isFinite(Date.parse(m[1])) && (t == null || Date.parse(m[1]) > t) })
}
export function recoveryText(root, a, why) {
  const c = commission(root, a.slug)
  const { unit: u, skipped } = latestUnit(root, a.slug)
  const pinned = c && c.charter && c.charter.commit != null ? String(c.charter.commit) : null
  const same = (x, y) => !!x && !!y && (x.startsWith(y) || y.startsWith(x))
  const grantNote = !pinned ? '' : c.amend && same(String(a.commit || ''), pinned) ? ` (the owner's new grant line naming the amended charter was submitted: record it with commission.py grant)`
    : c.amend ? ` (the charter was amended to ${pinned}: wait for the owner's new grant line naming it)`
      : a.commit && !same(String(a.commit), pinned) ? ` (the grant that bound this session names ${a.commit}: stop and tell the owner)` : ''
  const head = [`[Topping Out · commission ${a.slug} · recovery after ${why}]`, '', findRecoveryPrompt(root), '',
    `Latest unit line: ${u ? `${u.file}: ${u.line}` : 'none yet'}`,
    ...(skipped.length ? [`Unit lines skipped, their time is not ISO 8601 with a zone: ${skipped.length} (first: ${skipped[0]}). Check them by hand.`] : []),
    `Charter: ${c && c.charter ? `${c.charter.path} @ ${c.charter.commit}: ${pinCheck(root, c)}${grantNote}` : 'COMMISSION.json not found or unreadable'}`,
    `The owner's words since that unit line (foreman/commissions/${a.slug}/OWNER-WORDS.md):`]
  const words = wordsSince(root, a.slug, u ? u.t : null).map((w) => cap(w))
  let text = head.join('\n')
  const kept = []
  let size = text.length
  for (const w of words.slice().reverse()) {              // newest first; every line is capped, so an old one never hides a new one
    if (size + w.length + 1 > LIMIT) break
    kept.unshift(w); size += w.length + 1
  }
  if (kept.length < words.length) text += `\n(${words.length - kept.length} older messages are in the log file)`
  return text + '\n' + (kept.join('\n') || '(none)')
}

// ---------- how each tool takes context, and a deny ----------
function contextOut(tool, event, text) {
  if (tool === 'agy') return JSON.stringify({ injectSteps: [{ systemMessage: { systemMessage: text } }] })
  // Codex reads stdout that looks like JSON as JSON (the recovery starts with "["), so it gets the documented JSON
  // form; Claude Code's plain stdout is proved on a live session
  if (tool === 'codex') return JSON.stringify({ hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: text } })
  return text
}
function denyOut(tool, reason) {
  if (tool === 'agy') return JSON.stringify({ decision: 'deny', reason })
  return JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: reason } })
}

// ---------- events ----------
// key: for agy, which owner message this is (agy repeats the last input on every model call of a turn)
export function onPrompt(tool, i, key = null) {
  const root = rootOf(cwdOf(tool, i))
  const text = promptOf(tool, i)
  const id = sessionOf(tool, i)
  const g = text.match(GRANT)
  if (g && id) {
    const charter = g[1].replace(/\\/g, '/')
    const m = charter.match(/foreman\/commissions\/([^/]+)\//)
    const was = active(root)
    if (m && !(was && was.session === id && was.tool === tool && was.slug === m[1] && was.commit === g[2])) {
      const moved = was && (was.session !== id || was.tool !== tool)
      writeJson(activeFile(root), { slug: m[1], tool, session: id, charter, commit: g[2], bound: nowIso(), ...(moved ? { previous: `${was.tool} session ${was.session}` } : {}) })
      log(root, m[1], moved ? `rebound from ${was.tool} session ${was.session} to ${tool} session ${id}` : `bound ${tool} session ${id}`)
    }
  }
  const a = bound(root, tool, i)
  if (!a || !text.trim()) return ''
  if (tool === 'agy') {
    const fresh = withLock(sdir(root, a.slug), () => {
      // a new message is a new USER_INPUT step in the transcript; without a transcript, a change of text
      const st = join(sdir(root, a.slug), 'last-input.json')
      const seen = readJson(st, {})
      const was = seen[id] || {}
      const textKey = `${text.length}:${text.slice(0, 200)}`
      if (key != null ? was.inputs === key : was.text === textKey) return false
      seen[id] = { inputs: key, text: textKey }; writeJson(st, seen); return true
    })
    if (!fresh) return ''
  }
  const source = /^\s*\[voice\]/.test(text) ? 'voice' : 'typed'
  const one = maskSecrets(text.replace(/\r?\n/g, ' ⏎ ').trim())
  const f = join(cdir(root, a.slug), 'OWNER-WORDS.md')
  if (!existsSync(f)) { mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, `# The owner's words: commission ${a.slug}\n\nOne line per message the owner submitted, written by the owner's-words hook. Text shaped like a key or token is masked.\n\n`) }
  appendFileSync(f, `- ${nowIso()} [${source}] ${one}\n`)
  return ''
}
// the words log is committed: text shaped like a common key or token is masked before it is written
export function maskSecrets(s) {
  return s.replace(/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)/g, '[private key masked]')
    .replace(/\b(sk-(?:ant-|proj-|or-)?[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abposr]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}|glpat-[A-Za-z0-9_-]{20,})\b/g, '[key masked]')
}

export function onSession(tool, i) {
  const root = rootOf(cwdOf(tool, i))
  const a = bound(root, tool, i)
  if (!a) return ''
  const source = tool === 'agy' ? 'start' : (i.source || 'startup')
  if (source === 'compact') {
    log(root, a.slug, 'compaction: recovery injected')
    recordReset(root, a.slug)
  }
  return contextOut(tool, 'session', recoveryText(root, a, source === 'compact' ? 'a compaction' : source === 'resume' ? 'a resume' : 'a new session'))
}

function recordReset(root, slug) {
  const py = process.env.FOREMAN_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
  const tool = join(HERE, '..', 'commission.py')
  spawnSync(py, [tool, join(cdir(root, slug), 'COMMISSION.json'), 'reset', '--recovered'], { stdio: 'ignore' })
}

export function onPreCompact(tool, i) {
  const root = rootOf(cwdOf(tool, i))
  const a = bound(root, tool, i)
  if (!a) return ''
  return ['This session is a Topping Out Superintendent running commission ' + a.slug + '. In the summary, keep word for word:',
    "- every message of the owner's since the last UNIT line (also in foreman/commissions/" + a.slug + '/OWNER-WORDS.md);',
    '- the state of the current order to the builder (prepared, sent, acknowledged, running, done) and its id;',
    '- open obligations, check-ins waiting, pending spend and any external effect marked uncertain;',
    '- that after this compaction the recovery runs first and the summary is a lead, not memory.'].join('\n')
}

export function onPostCompact(tool, i) {
  const root = rootOf(cwdOf(tool, i))
  const a = bound(root, tool, i)
  if (!a) return ''
  const s = i.compact_summary || i.summary
  if (s) { const d = join(sdir(root, a.slug), 'compactions'); mkdirSync(d, { recursive: true }); writeFileSync(join(d, nowIso().replace(/:/g, '-') + '.md'), String(s)) }
  return ''
}

// agy: what the conversation's transcript gained since the last model call. agy writes each compaction into it as a step
// of type CHECKPOINT (proved on agy 1.6.1; its step count does not fall), and each owner message as a USER_INPUT step,
// written before the turn's first model call. Only whole lines are read; the first look sets the baseline.
function scanTranscript(root, id, path) {
  const st = join(comDir(root), '.agy', `${String(id).replace(/[^A-Za-z0-9_-]/g, '_')}.json`)
  const was = readJson(st, null)
  const size = statSync(path).size
  const from = was && was.offset <= size ? was.offset : 0
  let newest = null, inputs = was ? was.inputs : 0, offset = from
  if (size > from) {
    const buf = Buffer.alloc(size - from)
    const fd = openSync(path, 'r'); try { readSync(fd, buf, 0, buf.length, from) } finally { closeSync(fd) }
    const end = buf.lastIndexOf(10)                       // a line still being written waits for the next call
    if (end >= 0) {
      offset = from + end + 1
      for (const line of buf.subarray(0, end).toString('utf8').split('\n')) {
        if (line.includes('"USER_INPUT"')) inputs++
        if (!line.includes('"CHECKPOINT"')) continue
        try { const s = JSON.parse(line); if (s.type === 'CHECKPOINT' && (!newest || s.step_index > newest.step_index)) newest = s } catch {}
      }
    }
  }
  const lastIndex = was ? was.index : -1
  writeJson(st, { offset, inputs, index: newest && newest.step_index > lastIndex ? newest.step_index : lastIndex })
  return { first: !was, inputs, checkpoint: newest && newest.step_index > lastIndex ? newest : null }
}

export function onInvocation(tool, i) {                     // agy only
  const root = rootOf(cwdOf(tool, i))
  const id = sessionOf(tool, i)
  const path = i.transcriptPath
  const scan = id && path && existsSync(path) ? scanTranscript(root, id, path) : null
  onPrompt(tool, i, scan ? scan.inputs : null)              // binds on the grant line, logs each new owner message once
  const b = bound(root, tool, i)
  if (!b) return ''
  if (!scan) return ''                                      // no transcript: no heartbeat, so the guard refuses pointers
  writeFileSync(join(sdir(root, b.slug), 'heartbeat'), nowIso())
  if (scan.first || !scan.checkpoint) return ''
  const cp = scan.checkpoint
  log(root, b.slug, `compaction found: checkpoint at step ${cp.step_index}`)
  if (cp.content) { const d = join(sdir(root, b.slug), 'compactions'); mkdirSync(d, { recursive: true }); writeFileSync(join(d, nowIso().replace(/:/g, '-') + '.md'), String(cp.content)) }
  recordReset(root, b.slug)
  return contextOut(tool, 'invocation', recoveryText(root, b, 'a compaction'))
}

// status and audit name the session that ran them, so they can tell whether that session is the bound one
// status and audit name the session that ran them, so they can tell whether that session is the bound one. Each stamp
// is used once, by the command it was written for.
const WHOAMI = /hook\.mjs["']?\s+(status|audit)\b/g
function stampWhoami(root, tool, i, cmd) {
  for (const m of cmd.matchAll(WHOAMI)) {
    try { writeJson(join(comDir(root), `.whoami-${m[1]}.json`), { tool, session: sessionOf(tool, i), at: Date.now() }) } catch {}
  }
}

export function onPostTool(tool, i) {
  const root = rootOf(cwdOf(tool, i))
  const a = bound(root, tool, i)
  if (!a) return ''
  const c = commission(root, a.slug)
  const { unit: u } = latestUnit(root, a.slug)
  const cmd = commandOf(tool, i)
  const readPath = readPathOf(tool, i)
  const reads = tool !== 'agy' || /run_command/.test(toolNameOf(tool, i)) ? shellReads(cmd) : []
  const hay = [readPath || '', ...reads].join('\n').replace(/\\/g, '/')
  const names = (p) => hay.includes(p) || hay.includes(basename(p))
  const t = nowIso()
  const d = sdir(root, a.slug)
  withLock(d, () => {
    const r = readJson(join(d, 'receipts.json'), {})
    let changed = false
    for (const [key, path] of [['jobRecord', u && u.file], ['charter', c && c.charter && c.charter.path]]) {
      if (path && names(path)) { r.seq = (r.seq || 0) + 1; r[key] = { seq: r.seq, at: t }; changed = true }
    }
    if (changed) writeJson(join(d, 'receipts.json'), r)
    if (SEND.test(cmd)) {
      const ps = cmd.match(POINTERS) || []
      for (const p of ps) appendFileSync(join(d, 'sends.log'), `${t} ${p.slice(0, 160)}\n`)
      if (!ps.length && !sendText(cmd).seen) appendFileSync(join(d, 'sends.log'), `${t} UNVERIFIABLE ${cmd.replace(/\s+/g, ' ').slice(0, 160)}\n`)
    }
  })
  return ''
}

export function onPreTool(tool, i) {
  const root = rootOf(cwdOf(tool, i))
  const cmd = commandOf(tool, i)
  stampWhoami(root, tool, i, cmd)
  const a = bound(root, tool, i)
  if (!a || !SEND.test(cmd)) return ''
  const d = sdir(root, a.slug)
  const t = nowIso()
  const pointers = cmd.match(POINTERS) || []
  if (!pointers.length) {                                   // the pane link's handshake and every other visible send pass
    if (!sendText(cmd).seen) appendFileSync(join(d, 'guard.log'), `${t} unverifiable ${cmd.replace(/\s+/g, ' ').slice(0, 120)}\n`)
    return ''
  }
  if (tool === 'agy') {
    let hb = null; try { hb = readFileSync(join(d, 'heartbeat'), 'utf8').trim() } catch {}
    if (!hb || (Date.parse(t) - Date.parse(hb)) / 60000 > HEARTBEAT_MIN) {
      appendFileSync(join(d, 'guard.log'), `${t} deny detector-not-running\n`)
      return denyOut(tool, 'The compaction detector has not run in the last ' + HEARTBEAT_MIN + ' minutes: check the agy hooks (.claude/skills/f-commission/hooks/README.md) before sending orders.')
    }
  }
  if (pointers.length > 1) {
    appendFileSync(join(d, 'guard.log'), `${t} deny two-pointers\n`)
    return denyOut(tool, 'One work-order pointer per command: each order needs its own fresh read of the job record and the charter.')
  }
  let ok
  try {
    ok = withLock(d, () => {
      const r = readJson(join(d, 'receipts.json'), {})
      const g = readJson(join(d, 'guard.json'), {})
      const fresh = (x) => x && x.seq > (g.lastSeq || 0)
      if (!(fresh(r.jobRecord) && fresh(r.charter))) return false
      g.lastSeq = r.seq; writeJson(join(d, 'guard.json'), g)
      appendFileSync(join(d, 'guard.log'), `${t} allow ${pointers[0].slice(0, 160)}\n`)
      return true
    })
  } catch {
    appendFileSync(join(d, 'guard.log'), `${t} deny busy\n`)
    return denyOut(tool, 'Another order check is running: try this send again in a moment.')
  }
  if (ok) return ''
  appendFileSync(join(d, 'guard.log'), `${t} deny no-fresh-read\n`)
  const { unit: u } = latestUnit(root, a.slug)
  const c = commission(root, a.slug)
  return denyOut(tool, `Read the job record (${u ? u.file : 'none yet: write a unit line first, in the job file or the commission record'}) and the charter (${c && c.charter ? c.charter.path : 'its file'}) before this order (the order guard: Superintendent-Playbook.md, "Continuity").`)
}

// which session ran status or audit just now, as its own PreToolUse hook recorded it; the stamp is used up
function asker(root, kind, consume) {
  const f = join(comDir(root), `.whoami-${kind}.json`)
  const w = readJson(f, null)
  if (consume) rmSync(f, { force: true })
  return w && Date.now() - w.at < WHOAMI_MS ? w : null
}
// { ok, lines }: ok only when a commission is bound and the session asking is the bound one
export function status(root, { consume = false } = {}) {
  const a = active(root)
  if (!a) return { ok: false, lines: ['commission hooks: not bound. Paste the grant line as a message in the Superintendent session; if this stays, the hooks are not running (Codex: trust them in /hooks).'] }
  const d = sdir(root, a.slug)
  const lines = (f) => { try { return readFileSync(join(d, f), 'utf8').split(/\r?\n/).filter(Boolean) } catch { return [] } }
  const hl = lines('hooks.log')
  const guard = lines('guard.log')
  const au = audit(root, { any: true })
  const w = asker(root, 'status', consume)
  const me = !w ? 'unknown: this command did not run through the session\'s own hooks (run it from the Superintendent\'s shell tool; no answer there means the hooks are not live)'
    : w.tool === a.tool && w.session === a.session ? 'this session is the bound one'
      : `NOT BOUND: this is ${w.tool} session ${w.session}, the binding names ${a.tool} session ${a.session}. Paste the grant line here as a message.`
  let hb = null; try { hb = readFileSync(join(d, 'heartbeat'), 'utf8').trim() } catch {}
  return {
    ok: !!(w && w.tool === a.tool && w.session === a.session),
    lines: [`commission ${a.slug}`, `bound: ${a.tool} session ${a.session} at ${a.bound}${a.previous ? ` (moved from ${a.previous})` : ''}`, `asking: ${me}`,
      `compactions recovered: ${hl.filter((l) => /Z compaction/.test(l)).length}`,
      ...(a.tool === 'agy' ? [`agy detector last ran: ${hb || 'never'}`] : []),
      `order guard: ${guard.filter((l) => / allow /.test(l)).length} allowed, ${guard.filter((l) => / deny /.test(l)).length} denied; ${au.sends} pointers sent, ${au.unguarded} unchecked${au.unseen ? ` (${au.unseen} sends whose text the hook couldn't see)` : ''}`,
      `owner's words logged: ${(() => { try { return readFileSync(join(cdir(root, a.slug), 'OWNER-WORDS.md'), 'utf8').split(/\r?\n/).filter((l) => l.startsWith('- ')).length } catch { return 0 } })()}`],
  }
}
export function statusLines(root) { return status(root).lines }

// { slug, sends, allowed, unguarded, error }: error when nothing can be audited (no binding, or not asked from the
// bound session), so a dead hook never audits clean
export function audit(root, { any = false, consume = false } = {}) {
  const a = active(root)
  if (!a) return { slug: null, sends: 0, allowed: 0, unguarded: 0, error: 'not bound: nothing audited' }
  const w = any ? null : asker(root, 'audit', consume)
  if (!any && !(w && w.tool === a.tool && w.session === a.session)) return { slug: a.slug, sends: 0, allowed: 0, unguarded: 0, error: 'not run from the bound session through its hooks: nothing audited' }
  const d = sdir(root, a.slug)
  const lines = (f) => { try { return readFileSync(join(d, f), 'utf8').split(/\r?\n/).filter(Boolean) } catch { return [] } }
  // each pointer sent must match an allow for the same text at or before it; a failed send may leave an allow unused
  const allows = lines('guard.log').filter((l) => / allow /.test(l)).map((l) => ({ at: l.slice(0, 20), text: l.slice(l.indexOf(' allow ') + 7), used: false }))
  const all = lines('sends.log').map((l) => ({ at: l.slice(0, 20), text: l.slice(21) }))
  const sends = all.filter((s) => !s.text.startsWith('UNVERIFIABLE '))
  const unseen = all.length - sends.length                 // could have been a pointer: counted as unchecked
  let unguarded = unseen
  for (const s of sends) {
    const m = allows.find((x) => !x.used && x.text === s.text && x.at <= s.at)
    if (m) m.used = true; else unguarded++
  }
  return { slug: a.slug, sends: sends.length, allowed: allows.length, unguarded, unseen }
}

// ---------- install ----------
// Claude Code's hooks go in .claude/settings.local.json, this machine's own settings: the commands name this machine's
// paths. Codex and agy read only their project file, so each machine that runs the Superintendent installs its own.
export function configFor(tool, root) {
  const script = slash(join(root, '.claude', 'skills', 'f-commission', 'hooks', 'hook.mjs'))
  const cmd = (ev) => `node "${script}" ${ev} --tool ${tool} --records "${slash(root)}"`
  if (tool === 'claude') {
    const h = (ev, matcher) => ({ ...(matcher ? { matcher } : {}), hooks: [{ type: 'command', command: cmd(ev), timeout: 30 }] })
    return { file: join(root, '.claude', 'settings.local.json'), hooks: {
      UserPromptSubmit: [h('prompt')], SessionStart: [h('session')], PreCompact: [h('precompact')], PostCompact: [h('postcompact')],
      PreToolUse: [h('pretool', 'Bash|PowerShell')], PostToolUse: [h('posttool', 'Read|Bash|PowerShell')] } }
  }
  if (tool === 'codex') {
    const h = (ev, matcher) => ({ ...(matcher ? { matcher } : {}), hooks: [{ type: 'command', command: cmd(ev), commandWindows: cmd(ev), timeout: 30, additionalContextLimit: 0 }] })
    return { file: join(root, '.codex', 'hooks.json'), hooks: {
      UserPromptSubmit: [h('prompt')], SessionStart: [h('session')], PreToolUse: [h('pretool', '^Bash$')], PostToolUse: [h('posttool', '^Bash$')] } }
  }
  if (tool === 'agy') {
    const h = (ev) => ({ type: 'command', command: cmd(ev), timeout: 30 })
    return { file: join(root, '.agents', 'hooks.json'), group: 'topping-out-commission', hooks: {
      SessionStart: [h('session')], PreInvocation: [h('invocation')],
      PreToolUse: [{ matcher: 'run_command', hooks: [h('pretool')] }], PostToolUse: [{ matcher: 'read_file|run_command', hooks: [h('posttool')] }] } }
  }
  throw new Error(`unknown tool ${tool}: claude, codex or agy`)
}
// merges our entries into the tool's file, replacing only entries this script wrote before; returns the new JSON
export function merged(tool, current, cfg) {
  const mine = (e) => JSON.stringify(e).includes('f-commission/hooks/hook.mjs')
  if (tool === 'agy') { const out = { ...(current || {}) }; out[cfg.group] = cfg.hooks; return out }
  const out = { ...(current || {}) }
  out.hooks = { ...(out.hooks || {}) }
  for (const [ev, entries] of Object.entries(cfg.hooks)) out.hooks[ev] = [...(out.hooks[ev] || []).filter((e) => !mine(e)), ...entries]
  return out
}
// returns 0, or 2 with nothing written when the tool's file exists but isn't a JSON object (it is never replaced)
export function install(tool, root, apply, say = console.log) {
  const cfg = configFor(tool, root)
  let cur = {}
  if (existsSync(cfg.file)) {
    const raw = readFileSync(cfg.file, 'utf8').replace(/^\uFEFF/, '')
    try { cur = raw.trim() ? JSON.parse(raw) : {} } catch (e) { say(`REFUSED ${slash(cfg.file)} is not valid JSON (${e.message}). Fix it by hand, then install again; nothing was written.`); return 2 }
    if (!cur || typeof cur !== 'object' || Array.isArray(cur)) { say(`REFUSED ${slash(cfg.file)} is not a JSON object. Nothing was written.`); return 2 }
  }
  const next = merged(tool, cur, cfg)
  const ignore = join(root, '.gitignore')
  const want = ['foreman/commissions/.*', 'foreman/commissions/*/.hooks/', ...(tool === 'claude' ? ['.claude/settings.local.json'] : [])]
  const have = existsSync(ignore) ? readFileSync(ignore, 'utf8') : ''
  const add = want.filter((w) => !have.split(/\r?\n/).includes(w))
  say(`${apply ? 'writing' : 'would write'} ${slash(cfg.file)}: ${Object.keys(cfg.hooks).join(', ')}`)
  if (add.length) say(`${apply ? 'adding' : 'would add'} to .gitignore: ${add.join(', ')}`)
  if (tool !== 'claude') say('The hook commands name this machine\'s paths: each machine that runs the Superintendent installs its own.')
  if (tool === 'codex') say('Codex runs project hooks only once they are trusted: open Codex in this repo and run /hooks to review and trust them.')
  if (!apply) return 0
  mkdirSync(dirname(cfg.file), { recursive: true })
  writeFileSync(cfg.file, JSON.stringify(next, null, 2) + '\n')
  if (add.length) appendFileSync(ignore, (have && !have.endsWith('\n') ? '\n' : '') + add.join('\n') + '\n')
  return 0
}

// ---------- self-test ----------
async function selfTest() {
  let fails = 0
  const ok = (name, cond) => { console.log(`${cond ? 'ok  ' : 'FAIL'} ${name}`); if (!cond) fails++ }
  const root = mkdtempSync(join(tmpdir(), 'commission-hooks-'))
  const g = (...a) => execFileSync('git', ['-C', root, ...a], { stdio: 'ignore' })
  g('init', '-q'); g('config', 'user.email', 't@example.invalid'); g('config', 'user.name', 't')
  const slug = 'shop'
  const charter = 'foreman/commissions/shop/COMMISSION-CHARTER-shop.md'
  mkdirSync(join(root, 'foreman', 'commissions', slug), { recursive: true })
  writeFileSync(join(root, charter), '# Commission charter: shop\n')
  g('add', '-A'); g('commit', '-q', '-m', 'charter')
  const sha = execFileSync('git', ['-C', root, 'log', '-1', '--format=%h'], { encoding: 'utf8' }).trim()
  writeJson(join(root, 'foreman', 'commissions', slug, 'COMMISSION.json'), { charter: { path: charter, commit: sha } })
  mkdirSync(join(root, 'foreman', 'jobs'), { recursive: true })
  const job = join(root, 'foreman', 'jobs', 'JOB-5-checkout.md')
  writeFileSync(job, '# J5\n\nUNIT 2026-10-12T10:00:00Z | commit abc | next: send WO3\n')
  const grant = `/goal commission: ${charter} @ ${sha}, until done or stopped`
  const pointer = `orca terminal send --terminal t1 --text "Read the file ${slash(root)}/foreman/jobs/JOB-5-WO-3.txt, lines 1 to 40 only, and carry it out exactly as written."`
  const words = () => { try { return readFileSync(join(root, 'foreman', 'commissions', slug, 'OWNER-WORDS.md'), 'utf8') } catch { return '' } }

  for (const tool of ['claude', 'codex', 'agy']) {
    rmSync(activeFile(root), { force: true }); rmSync(sdir(root, slug), { recursive: true, force: true }); rmSync(join(comDir(root), '.agy'), { recursive: true, force: true })
    rmSync(join(root, 'foreman', 'commissions', slug, 'OWNER-WORDS.md'), { force: true })
    const ids = { claude: { session_id: 'S1', cwd: root }, codex: { session_id: 'S1', cwd: root }, agy: { conversationId: 'S1', cwd: root } }[tool]
    const other = { ...ids, ...(tool === 'agy' ? { conversationId: 'SEAT' } : { session_id: 'SEAT' }) }
    const transcript = join(root, 'agy-transcript.jsonl')
    let n = 0
    const step = (type, content) => appendFileSync(transcript, JSON.stringify({ step_index: n++, source: 'SYSTEM', type, content }) + '\n')
    if (tool === 'agy') { writeFileSync(transcript, ''); step('USER_INPUT', 'hi'); step('CHECKPOINT', '# Resuming from a compaction (before the grant)') }
    const call = (who, text) => tool === 'agy' ? onInvocation(tool, { ...who, transcriptPath: transcript, lastUserInput: text }) : onPrompt(tool, { ...who, prompt: text })
    const say = (text) => { if (tool === 'agy') step('USER_INPUT', `<USER_REQUEST>\n${text}\n</USER_REQUEST>`); return call(ids, text) }
    ok(`${tool}: before the grant, nothing happens`, onSession(tool, { ...ids, source: 'compact' }) === '')
    say(grant)
    ok(`${tool}: the grant line binds this session`, (active(root) || {}).session === 'S1' && active(root).tool === tool)
    call(other, `The Superintendent was started with ${grant}`)
    ok(`${tool}: a prompt that only quotes the grant binds nothing`, active(root).session === 'S1')
    say('[voice] go ahead with job 6')
    ok(`${tool}: the owner's words are logged with their source`, words().includes('[typed] /goal commission:') && words().includes('[voice] [voice] go ahead with job 6'))
    say('my key is sk-ant-abcdefghijklmnopqrstuvwxyz0123')
    ok(`${tool}: a key in the owner's words is masked before it is written`, words().includes('my key is [key masked]') && !words().includes('sk-ant-abcdef'))
    if (tool === 'agy') {
      const count = () => words().split('go ahead with job 6').length
      const before = count()
      call(ids, '[voice] go ahead with job 6')
      ok('agy: the same input on the next model call of a turn is not logged twice', count() === before)
      say('[voice] go ahead with job 6')
      ok('agy: the same words in a new message are logged again', count() === before + 1)
    }
    ok(`${tool}: another session (a seat) gets nothing`, onSession(tool, { ...other, source: 'compact' }) === '' && onPreTool(tool, tool === 'agy' ? { ...other, toolCall: { name: 'run_command', args: { CommandLine: pointer } } } : { ...other, tool_name: 'Bash', tool_input: { command: pointer } }) === '')
    let rec
    if (tool === 'agy') {
      ok('agy: a compaction from before the grant is not recovered', call(ids, '') === '')
      step('PLANNER_RESPONSE', 'x')
      const line = JSON.stringify({ step_index: n++, source: 'SYSTEM', type: 'CHECKPOINT', content: '# Resuming from a compaction\n\nsummary text' }) + '\n'
      appendFileSync(transcript, line.slice(0, 30))
      ok('agy: half a checkpoint line is not read yet', call(ids, '') === '')
      appendFileSync(transcript, line.slice(30))
      rec = call(ids, '')
      ok('agy: a new CHECKPOINT step in the transcript is a compaction, and the recovery is injected', rec.includes('"injectSteps"') && rec.includes('recovery after a compaction') && rec.includes('UNIT 2026-10-12T10:00:00Z'))
      step('PLANNER_RESPONSE', 'y')
      ok('agy: injected once, not on the next call', call(ids, '') === '')
      ok('agy: the summary is kept for the drift check', readdirSync(join(sdir(root, slug), 'compactions')).length === 1)
    } else {
      rec = onSession(tool, { ...ids, source: 'compact' })
      if (tool === 'codex') rec = JSON.parse(rec).hookSpecificOutput.additionalContext
      ok(`${tool}: after a compaction the recovery names the unit line, the charter pin and the owner's words`,
        rec.includes('UNIT 2026-10-12T10:00:00Z') && rec.includes('unchanged') && rec.includes('go ahead with job 6') && rec.length <= LIMIT + 400)
    }
    const pre = (cmd, who = ids) => onPreTool(tool, tool === 'agy' ? { ...who, toolCall: { name: 'run_command', args: { CommandLine: cmd } } } : { ...who, tool_name: 'Bash', tool_input: { command: cmd } })
    const post = (cmd, readPath) => onPostTool(tool, tool === 'agy' ? { ...ids, toolCall: { name: readPath ? 'read_file' : 'run_command', args: readPath ? { Path: readPath } : { CommandLine: cmd } } }
      : readPath && tool === 'claude' ? { ...ids, tool_name: 'Read', tool_input: { file_path: readPath } } : { ...ids, tool_name: 'Bash', tool_input: { command: cmd || `cat ${readPath}` } })
    ok(`${tool}: the guard lets the pane link's handshake through`, pre('orca terminal send --terminal t1 --text "handshake round 1"') === '')
    ok(`${tool}: the guard denies a pointer without fresh reads`, /deny/.test(pre(pointer)))
    post(`git add ${charter} foreman/jobs/JOB-5-checkout.md && git commit -m "Job 5: no more blockers, type head tail"`)
    post(`echo "one more line" >> foreman/jobs/JOB-5-checkout.md; echo x >> ${charter}`)
    post(`echo "note; cat foreman/jobs/JOB-5-checkout.md ${charter}"`)
    ok(`${tool}: commands that only name the files, or say "more", are not reads`, /deny/.test(pre(pointer)))
    post('', job)
    ok(`${tool}: one read is not enough`, /deny/.test(pre(pointer)))
    post('', join(root, charter))
    ok(`${tool}: after reading the job record and the charter, the pointer goes`, pre(pointer) === '')
    ok(`${tool}: the next pointer needs fresh reads again`, /deny/.test(pre(pointer)))
    post(pointer)
    pre(`node "${slash(root)}/.claude/skills/f-commission/hooks/hook.mjs" audit --records .`)
    let au = audit(root)
    ok(`${tool}: the audit counts a send the guard allowed as guarded`, !au.error && au.sends === 1 && au.allowed === 1 && au.unguarded === 0)
    post(pointer.replace('orca terminal', 'orca.exe --json terminal'))
    post('orca terminal send --terminal t1 --text "$(cat pointer.txt)"')
    au = audit(root)
    ok(`${tool}: a send with no allow of its own, and one whose text can't be seen, are both unguarded`, au.unguarded === 2)
    ok(`${tool}: two pointers in one command are refused`, /deny/.test(pre(pointer + ' && ' + pointer)))
    pre('node hook.mjs status --records .')
    let st = status(root, { consume: true })
    ok(`${tool}: status says the asking session is the bound one`, st.ok && st.lines.join('\n').includes(`bound: ${tool} session S1`))
    ok(`${tool}: a status stamp is used once, so a later run from elsewhere can't borrow it`, !status(root, { consume: true }).ok)
    pre('node hook.mjs status --records . && node hook.mjs audit --records .', other)
    st = status(root)
    ok(`${tool}: status from another session says NOT BOUND and fails`, !st.ok && st.lines.join('\n').includes('NOT BOUND'))
    ok(`${tool}: audit from another session audits nothing`, !!audit(root).error)
    pre('node hook.mjs audit --records .')
    const before = audit(root).unguarded
    post('H=$(orca terminal list --json); orca terminal send --terminal "$H" --enter --json --text "Handshake check from the Foreman"')
    ok(`${tool}: a handshake sent to a handle in a variable is not an unchecked send`, audit(root).unguarded === before)
    if (tool === 'agy') {
      rmSync(join(sdir(root, slug), 'heartbeat'), { force: true })
      onInvocation(tool, { ...ids, lastUserInput: '' })
      post('', job); post('', join(root, charter))
      ok('agy: with no transcript the detector writes no heartbeat, and the guard refuses pointers', /detector/.test(pre(pointer)))
    }
    if (tool !== 'agy') {
      onPrompt(tool, { ...ids, session_id: 'S2', prompt: grant })
      ok(`${tool}: a new session that submits the grant takes the binding, and status says where it moved from`, active(root).session === 'S2' && status(root).lines.join('\n').includes('moved from'))
    }
  }
  // the recovery keeps the owner's words whatever the unit lines and messages look like
  rmSync(activeFile(root), { force: true }); rmSync(join(root, 'foreman', 'commissions', slug, 'OWNER-WORDS.md'), { force: true })
  onPrompt('claude', { session_id: 'R', cwd: root, prompt: grant })
  onPrompt('claude', { session_id: 'R', cwd: root, prompt: 'do not merge job 6 until I say' })
  onPrompt('claude', { session_id: 'R', cwd: root, prompt: 'spec: ' + 'x'.repeat(12000) })
  writeFileSync(join(root, 'foreman', 'jobs', 'JOB-0-template.md'), 'UNIT <time> | commit <sha> | next: <next>\nUNIT 2026-10-12 | a date with no time\n')
  const rec = recoveryText(root, active(root), 'a test')
  ok('recovery: an oversized newest message is cut, and the older words still show', rec.includes('do not merge job 6') && rec.includes('...(cut:') && rec.length <= LIMIT + 2000)
  ok('recovery: a template\'s example line is ignored, and a date-only unit line is skipped and named, never the latest', rec.includes('UNIT 2026-10-12T10:00:00Z') && rec.includes('Unit lines skipped') && rec.includes('(first: foreman/jobs/JOB-0-template.md:2)'))
  writeFileSync(job, `# J5\n\nUNIT ${new Date(Date.now() + 3600000).toISOString().slice(0, 19)}+02:00 | an hour ahead in +02:00, so an hour ago\n`)
  ok('recovery: unit times compare as instants, whatever their zone', recoveryText(root, active(root), 'a test').includes('spec: x'))
  ok('precompact: tells the summary what to keep word for word', onPreCompact('claude', { session_id: 'R', cwd: root }).includes('keep word for word'))
  onPostCompact('claude', { session_id: 'R', cwd: root, compact_summary: 'the summary' })
  ok('postcompact: keeps the summary for the drift check', readdirSync(join(sdir(root, slug), 'compactions')).length >= 1)
  // a job's first order: no job file yet, the unit line is in the commission's record
  rmSync(join(root, 'foreman', 'jobs'), { recursive: true, force: true }); mkdirSync(join(root, 'foreman', 'jobs'))
  rmSync(join(sdir(root, slug), 'receipts.json'), { force: true }); rmSync(join(sdir(root, slug), 'guard.json'), { force: true })
  const record = join(root, 'foreman', 'commissions', slug, 'COMMISSION-RECORD-shop.md')
  const R = { session_id: 'R', cwd: root }
  const send = (cmd) => onPreTool('claude', { ...R, tool_name: 'Bash', tool_input: { command: cmd } })
  const denied = send(pointer)
  ok('first order: with no unit line anywhere, the denial says to write one first', /write a unit line first/.test(denied))
  writeFileSync(record, '# Commission record: shop\n\nUNIT 2026-10-12T11:00:00Z | job 6: plan checked | next: send work order 1\n')
  ok('first order: the denial names the commission record that holds the latest unit line', send(pointer).includes('COMMISSION-RECORD-shop.md'))
  onPostTool('claude', { ...R, tool_name: 'Read', tool_input: { file_path: record } })
  onPostTool('claude', { ...R, tool_name: 'Read', tool_input: { file_path: join(root, charter) } })
  ok('first order: after reading the commission record and the charter, work order 1 goes', send(pointer) === '')
  writeJson(join(root, 'foreman', 'commissions', slug, 'COMMISSION.json'), { charter: { path: charter, commit: 'abc1234' }, amend: { commit: 'abc1234', from: sha } })
  ok('recovery: an amended charter waits for the owner\'s new grant line', recoveryText(root, active(root), 'a test').includes("wait for the owner's new grant line"))
  ok('recovery: once the new grant line has bound the session, it says to record it', recoveryText(root, { ...active(root), commit: 'abc1234' }, 'a test').includes('record it with commission.py grant'))
  writeJson(join(root, 'foreman', 'commissions', slug, 'COMMISSION.json'), { charter: { path: charter, commit: 1234567 } })
  let threw = false; try { recoveryText(root, active(root), 'a test') } catch { threw = true }
  ok('recovery: a commit written as a number by hand does not make the recovery vanish', !threw)
  writeJson(join(root, 'foreman', 'commissions', slug, 'COMMISSION.json'), { charter: { path: charter, commit: sha } })
  rmSync(record, { force: true })
  // two hooks at once never lose a read receipt (each run is its own process, as the tools run them)
  writeFileSync(job, '# J5\n\nUNIT 2026-10-12T10:00:00Z | commit abc | next: send WO3\n')
  const me = fileURLToPath(import.meta.url)
  const runPost = (file) => new Promise((res) => {
    const p = spawn(process.execPath, [me, 'posttool', '--tool', 'claude', '--records', root], { stdio: ['pipe', 'ignore', 'pipe'] })
    let err = ''; p.stderr.on('data', (c) => { err += c }); p.on('close', () => res(err))
    p.stdin.end(JSON.stringify({ session_id: 'R', cwd: root, tool_name: 'Read', tool_input: { file_path: file } }))
  })
  let lost = 0, errs = ''
  for (let k = 0; k < 8; k++) {
    rmSync(join(sdir(root, slug), 'receipts.json'), { force: true })
    const [e1, e2] = await Promise.all([runPost(job), runPost(join(root, charter))])
    errs += e1 + e2
    const r = readJson(join(sdir(root, slug), 'receipts.json'), {})
    if (!(r.jobRecord && r.charter)) lost++
  }
  ok('two read hooks at once, 8 rounds: no receipt lost, no hook error', lost === 0 && !errs)
  // install
  for (const tool of ['claude', 'codex', 'agy']) {
    const cfg = configFor(tool, root)
    const before = tool === 'agy' ? { other: { Stop: [] } } : { hooks: { Stop: [{ hooks: [{ type: 'command', command: 'node keep-me.mjs' }] }] } }
    const once = merged(tool, before, cfg), twice = merged(tool, once, cfg)
    ok(`${tool}: install keeps the owner's other hooks and is idempotent`, JSON.stringify(once) === JSON.stringify(twice) && JSON.stringify(once).includes(tool === 'agy' ? '"other"' : 'keep-me.mjs'))
  }
  const local = join(root, '.claude', 'settings.local.json')
  mkdirSync(dirname(local), { recursive: true })
  writeFileSync(local, '\uFEFF' + JSON.stringify({ permissions: { deny: ['Bash(rm -rf *)'] }, hooks: { Stop: [{ hooks: [{ type: 'command', command: 'node keep-me.mjs' }] }] } }))
  const quiet = () => {}
  const r1 = install('claude', root, true, quiet)
  const after = readJson(local, {})
  ok('install: a settings file saved with a BOM keeps its permissions and hooks', r1 === 0 && after.permissions && after.hooks.Stop && after.hooks.UserPromptSubmit && readFileSync(join(root, '.gitignore'), 'utf8').includes('.claude/settings.local.json'))
  writeFileSync(local, '{ "permissions": { "deny": [] }, }')
  ok('install: a settings file that is not valid JSON is refused and left as it was', install('claude', root, true, quiet) === 2 && readFileSync(local, 'utf8') === '{ "permissions": { "deny": [] }, }')
  const wrapped = ['bash -lc "cat a.md"', 'powershell.exe -NoProfile -Command "Get-Content a.md"', 'cmd /c type a.md', '$a = Get-Content a.md',
    '(Get-Content a.md) -join " "', '& cat a.md', 'sudo cat a.md', 'cd x; Get-Content a.md', 'powershell -ExecutionPolicy Bypass -Command "Get-Content a.md"',
    `"C:\\Program Files\\PowerShell\\7\\pwsh.exe" -Command 'cat a.md'`]   // the last as Codex on Windows runs a command
  ok('reads wrapped in a shell, PowerShell, cmd, sudo or an assignment still count', wrapped.every((c) => shellReads(c).some((r) => r.includes('a.md'))))
  ok('more reads count: an unpaired apostrophe, escaped quotes inside bash -c, env/time/wsl prefixes',
    ["echo it's fine; cat a.md", 'bash -c "echo \\"q\\"; cat a.md"', 'env cat a.md', 'time cat a.md', 'wsl cat a.md'].every((c) => shellReads(c).some((r) => r.includes('a.md'))))
  ok('a test or an in-place edit is not a read', shellReads('grep -q x a.md').length === 0 && shellReads('sed -i s/a/b/ a.md').length === 0 && shellReads('grep -n x a.md').length === 1)
  ok('only option words make grep, rg or sed a non-read, case kept',
    ['grep -C 3 x a.md', 'grep -n "a -c b" a.md', 'grep -elocal a.md', 'grep -e -c a.md', "sed -n 's/x -i/y/p' a.md", 'rg -C2 x a.md', 'rg -L x a.md'].every((c) => shellReads(c).length === 1) &&
    ['grep x a.md -c', 'grep -rl x .', 'grep --count x a.md', 'sed -e s/a/b/ -i a.md', 'sed -i.bak s/a/b/ a.md', 'rg --files-with-matches x', 'rg -l x'].every((c) => shellReads(c).length === 0))
  ok('command -v names a program and reads nothing', shellReads('command -v cat a.md').length === 0 && shellReads('command cat a.md').length === 1)
  ok('a send whose text the hook cannot see: PowerShell, the second send of a command, xargs',
    !sendText('orca terminal send --terminal t --text (Get-Content p.txt -Raw)').seen
    && !sendText('orca terminal send --terminal t --text "hi"; orca terminal send --terminal t --text "$(cat p.txt)"').seen
    && !sendText('cat p.txt | xargs -I{} orca terminal send --terminal t --text {}').seen
    && sendText('orca terminal send --terminal "$H" --text "Handshake check"').seen)
  ok('a separator inside quotes separates nothing', shellReads('echo "x; cat a.md"').length === 0 && shellReads("git commit -m 'more; head a.md'").length === 0)
  ok('every hook command names the records repo, so a cd into the product worktree changes nothing', ['claude', 'codex', 'agy'].every((t) => JSON.stringify(configFor(t, root)).includes(`--records \\"${slash(root)}\\"`)))
  ok('codex: the recovery is not cut to the default context limit', JSON.stringify(configFor('codex', root)).includes('"additionalContextLimit":0'))
  rmSync(root, { recursive: true, force: true })
  console.log(fails ? `${fails} failed` : 'all passed')
  return fails ? 1 : 0
}

// ---------- main ----------
async function stdin() { if (process.stdin.isTTY) return ''; process.stdin.setEncoding('utf8'); let s = ''; for await (const c of process.stdin) s += c; return s }
async function main(argv) {
  const ev = argv[0]
  const opt = (k) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined }
  if (ev === '--self-test') return selfTest()
  if (ev === 'install') { const tool = opt('--tool'), root = opt('--records'); if (!tool || !root) { console.error('usage: install --tool claude|codex|agy --records <root> [--apply]'); return 2 } return install(tool, resolve(root), argv.includes('--apply')) }
  if (ev === 'status') { const s = status(resolve(opt('--records') || process.cwd()), { consume: true }); for (const l of s.lines) console.log(l); return s.ok ? 0 : 1 }
  if (ev === 'audit') {
    const r = audit(resolve(opt('--records') || process.cwd()), { consume: true })
    if (r.error) { console.log(`commission ${r.slug || 'none'}: ${r.error}`); return 2 }
    console.log(`commission ${r.slug}: ${r.sends} pointers sent, ${r.allowed} allowed by the guard, ${r.unguarded} sent unchecked${r.unseen ? ` (${r.unseen} sends whose text the hook couldn't see)` : ''}`)
    return r.unguarded ? 1 : 0
  }
  const tool = opt('--tool')
  if (opt('--records')) RECORDS = resolve(opt('--records'))
  const handlers = { prompt: onPrompt, session: onSession, precompact: onPreCompact, postcompact: onPostCompact, invocation: onInvocation, pretool: onPreTool, posttool: onPostTool }
  if (!handlers[ev] || !['claude', 'codex', 'agy'].includes(tool)) { console.error('usage: hook.mjs <event> --tool claude|codex|agy (see the header)'); return 2 }
  try {
    const out = handlers[ev](tool, input(await stdin()))
    if (out) process.stdout.write(out + (out.endsWith('\n') ? '' : '\n'))
    else if (tool === 'agy') process.stdout.write('{}\n')
  } catch (e) {
    try { process.stderr.write(`f-commission hook ${ev}: ${e.message}\n`) } catch {}
  }
  return 0                                                 // a hook never stops the tool by failing
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)) } catch { return false } })()
if (isMain) {
  main(process.argv.slice(2)).then((c) => { process.exitCode = c })
}
