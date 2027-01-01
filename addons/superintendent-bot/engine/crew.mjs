// The crew's files: where they are, how they are read and written, and the facts the guard and the wake check ask for.
// It lives in the bot's own folder, <bot folder>/crew/, and writes nowhere else. Node 18+, no dependencies.
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { basename, dirname, join, relative, resolve } from 'node:path'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { uptime } from 'node:os'
import { fileURLToPath } from 'node:url'
import { askedAt } from './message.mjs'
import { computed, nativePath } from './shell.mjs'
import { TOOLS } from './tools.mjs'

export const VERSION = 1
export const slash = (p) => String(p).replace(/\\/g, '/')
/** A path as it is compared: everywhere but on Linux, two spellings of a name are one file. */
export const low = (p) => (process.platform === 'linux' ? slash(p) : slash(p).toLowerCase())
/** A path with the links of the folders above it followed, so that a file has one name however it is reached. Its own
 *  last name stays, a link too, and so does whatever isn't there. */
export function real(path) {
  const up = dirname(path)
  if (up === path) return path
  try { return join(realpathSync.native(up), basename(path)) } catch { return join(real(up), basename(path)) }
}

// ---------- files ----------
export const nowIso = () => new Date().toISOString().replace(/\.\d{3}Z$/, 'Z')
export const pause = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms)
export function readJson(p, otherwise = null) { try { return JSON.parse(readFileSync(p, 'utf8').replace(/^\uFEFF/, '')) } catch { return otherwise } }
export const writeJson = (p, v) => writeText(p, JSON.stringify(v, null, 2) + '\n')
/** Writes a file whole: whoever reads it at that moment gets the old one or the new one, never half of one. */
export function writeText(p, text) {
  mkdirSync(dirname(p), { recursive: true })
  const t = `${p}.${process.pid}.${Math.random().toString(36).slice(2, 8)}.tmp`
  writeFileSync(t, text)
  for (let k = 0; ; k++) {                                     // Windows refuses a rename while another program reads the file
    try { renameSync(t, p); return } catch (e) { if (k >= 20) { rmSync(t, { force: true }); throw e } pause(15) }
  }
}
/** Lines of a .jsonl file, one bad line never hiding the rest. */
export function readLines(p) {
  let text = ''; try { text = readFileSync(p, 'utf8') } catch { return [] }
  return text.split('\n').flatMap((l) => { try { return l.trim() ? [JSON.parse(l)] : [] } catch { return [] } })
}
export function log(home, file, entry) {
  mkdirSync(join(home, 'log'), { recursive: true })
  appendFileSync(join(home, 'log', file), JSON.stringify({ at: nowIso(), ...entry }) + '\n')
}

// ---------- the crew's own settings ----------
/** <bot folder>/crew: --home, or the folder above the script that asks. */
export function homeOf(argv, scriptUrl) {
  const k = argv.indexOf('--home')
  return k >= 0 ? resolve(argv[k + 1]) : resolve(dirname(fileURLToPath(scriptUrl)), '..')
}
export function loadConfig(home) {
  const f = join(home, 'crew.json')
  const c = readJson(f)
  if (!c) throw new Error(`${f} is missing or not valid JSON: run the setup's install step again`)
  if (c.version !== VERSION) throw new Error(`${f} is version ${c.version}, and these files read ${VERSION}: run the setup's install step again`)
  const now = readJson(join(home, '..', 'bot.json'))                              // Orca's own: the owner may have renamed it, or switched its agent
  return { main: ['main', 'master'], records_dirs: ['foreman', 'work-sessions'], limits: {}, ...c, bot: now?.name || c.bot, agent: now?.agent ?? null, home }
}
export function pathsOf(cfg) {
  const commissions = join(cfg.records, 'foreman', 'commissions')
  const skill = join(cfg.records, '.claude', 'skills', 'f-commission')
  return {
    commissions, active: join(commissions, '.active.json'), hook: join(skill, 'hooks', 'hook.mjs'), tool: join(skill, 'commission.py'),
    record: (slug) => join(commissions, slug, 'COMMISSION.json'), words: (slug) => join(commissions, slug, 'OWNER-WORDS.md')
  }
}
/** The commission's record, or an error that says what is wrong with it: never a guess that nothing is open. */
export function readRecord(cfg, slug) {
  const f = pathsOf(cfg).record(slug)
  const c = readJson(f)
  if (!c || !Array.isArray(c.waiting) || !c.charter) throw new Error(`${f} is missing or can't be read`)
  if (c.version !== 1) throw new Error(`${f} is version ${c.version}, and these files read 1: run the setup's install step again from a newer checkout`)
  return c
}

/** The commission drafted to come after the one closed last, while it waits for the owner's go: { slug, after, at }, or null. */
export function nextUp(cfg) {
  const p = pathsOf(cfg), closed = ({ c }) => Date.parse(c.closed.at) || 0
  let all = []; try { all = readdirSync(p.commissions).map((slug) => ({ slug, c: readJson(p.record(slug)) })).filter((x) => x.c) } catch {}
  if (all.some(({ c }) => !c.closed && c.state !== 'ready')) return null                    // one is at work
  const last = all.filter(({ c }) => c.closed).sort((a, b) => closed(b) - closed(a))[0]
  const next = last && all.find((x) => x.slug === last.c.closed.next && !x.c.closed)
  return next ? { slug: next.slug, after: last.slug, at: last.c.closed.at } : null
}

// ---------- what is known of each session, written by the hooks ----------
const stateFile = (home, session) => join(home, 'state', `${String(session).replace(/[^A-Za-z0-9_-]/g, '_')}.json`)
export const readState = (home, session) => session ? readJson(stateFile(home, session)) : null
export function writeState(home, session, change) {
  if (!session) return null
  const next = { ...readState(home, session), session, ...change }
  writeJson(stateFile(home, session), next)
  return next
}
/** The session that has answered in this one's chat since: the chat was switched to another program, or cleared. */
export function newerSession(home, state) {
  let names = []; try { names = readdirSync(join(home, 'state')) } catch {}
  const later = !state.chat ? [] : names.filter((n) => n.endsWith('.json')).map((n) => readJson(join(home, 'state', n))).filter((s) => s && s.chat === state.chat && s.session !== state.session && Date.parse(s.at) > Date.parse(state.at))
  return later.sort((a, b) => Date.parse(b.at) - Date.parse(a.at))[0] ?? null
}
/** Whether a session's program still runs: null when it can't be told. */
export function alive(state) {
  if (!state?.pid) return null
  if (Date.parse(state.at) < Date.now() - uptime() * 1000) return false                    // from before the computer last started
  try { process.kill(state.pid, 0); return true } catch (e) { return e.code === 'EPERM' }
}
/** When a session last did anything: its last hook, or the last line of its transcript. */
export function lastActivity(state) {
  let t = Date.parse(state.at) || 0
  try { t = Math.max(t, statSync(state.transcript).mtimeMs) } catch {}
  return t
}

// ---------- what waits for the owner, and what moved ----------
const answers = (cfg, slug) => readLines(join(cfg.home, 'log', 'guard.jsonl')).filter((e) => e.act === 'answer' && !e.deny && e.slug === slug)

/**
 * The commission's record, with the crew's own memory of its open items beside it. `git stash`, `git checkout .` and
 * the like can put an older record back, and an open stop is then simply gone. So every item seen open is kept in
 * crew/open.json until its `clear` was allowed (engine/guard.mjs): one that left any other way is in `lost`.
 */
export function openRecord(cfg, slug) {
  const c = readRecord(cfg, slug)
  const f = join(cfg.home, 'open.json')
  const was = readJson(f, {}), before = was.slug === slug ? was.items : []
  const key = (w) => `${w.id} ${w.at}`, there = new Set(c.waiting.map(key))
  let lost = before.filter((w) => !there.has(key(w)))
  if (lost.length) { const a = answers(cfg, slug); lost = lost.filter((w) => !a.some((e) => e.id === w.id && Date.parse(e.at) >= Date.parse(w.at))) }
  const items = [...c.waiting.map(({ id, kind, at, text, job, pr }) => ({ id, kind, at, text, job, pr })), ...lost]
  if (JSON.stringify(items) !== JSON.stringify(before)) writeJson(f, { slug, items })
  return { ...c, lost }
}

/** A mark that changes whenever a unit line is added or moved, whatever time is written on it. */
export function unitMark(cfg, slug) {
  const lines = []
  const walk = (d, deep) => {
    let all = []; try { all = readdirSync(d, { withFileTypes: true }) } catch { return }
    for (const e of all) {
      if (e.isDirectory()) { if (deep) walk(join(d, e.name), deep) } else if (e.name.endsWith('.md')) { try { lines.push(...readFileSync(join(d, e.name), 'utf8').split(/\r?\n/).filter((l) => /^UNIT \d{4}-/.test(l))) } catch {} }
    }
  }
  walk(join(cfg.records, 'foreman', 'jobs'), true); walk(join(pathsOf(cfg).commissions, slug), false)
  return `${lines.length}:${createHash('sha256').update(lines.sort().join('\n')).digest('hex').slice(0, 12)}`
}

// ---------- telling the owner ----------
/** Runs a program named in crew.json: its path, or a list of the program and its first words. */
function run(named, args, options) {
  const [program, ...first] = [].concat(named || [])
  return program ? spawnSync(program, [...first, ...args], { encoding: 'utf8', windowsHide: true, ...options }) : { status: null, stdout: '', stderr: 'the program was not found' }
}
/** The first line of what a program said about itself. */
/** What Orca gave as its reason: with --json it stands inside its answer. */
export const reason = (r) => { try { return String(JSON.parse(r.stdout).error.message).trim() || null } catch { return null } }
const said = (r) => (reason(r) || r.stderr || r.stdout || String(r.error || '')).trim().split('\n')[0] || 'no answer'
export const runOrca = (cfg, args, timeout = 60000) => run(cfg.orca, args, { timeout })
/** This bot's chats, as Orca has them; none when it can't say. */
export function chatsNow(cfg) { try { return JSON.parse(runOrca(cfg, ['bot', 'chats', '--bot', cfg.bot, '--json'], 5000).stdout).result.chats ?? [] } catch { return [] } }
/** The chat a message has just opened a turn in, with what was asked (lastAsked, its first 280 characters): the one named, or,
 *  since Codex doesn't tell a hook which chat it is in, the one whose running turn opened with these words. Null when Orca can't say. */
export function turnNow(cfg, { chat, text }) {
  const running = chatsNow(cfg).filter((c) => c.lastTurn?.state === 'open')
  return (chat ? running.find((c) => c.self) ?? running.find((c) => c.id === chat) : running.find((c) => askedAt(String(text), c.lastAsked) >= 0)) ?? null
}
/** Whether two ids are known to be two chats. A chat that was cleared is listed under its first id, while its program may
 *  have a later one, so an id Orca doesn't list proves nothing. */
export function otherChat(cfg, a, b) {
  if (!a || !b || a === b) return false
  const ids = chatsNow(cfg).map((c) => c.id)
  return ids.includes(a) && ids.includes(b)
}
/** The command that approves the bot's hooks in Codex, while any of them waits for that; null when none does. Codex skips
 *  each one that isn't approved, and one that changed since, without a word (setup/codex.mjs). */
export function approval(cfg) { const given = readJson(join(cfg.home, 'receipt.json'))?.codex; return given && !given.waiting ? null : `node "${cfg.setup}" approve --apply` }
/** How much of each program's plan is used, as Orca reads it: { claude: { used, resets } }, in percent of the fuller window. */
export function plansNow(cfg) {
  try {
    const all = JSON.parse(runOrca(cfg, ['account', 'list', '--json'], 20000).stdout).result.rateLimits, out = {}
    for (const [tool, { agent }] of Object.entries(TOOLS)) {
      const windows = all[agent]?.status === 'ok' ? [all[agent].session, all[agent].weekly].filter((w) => Number.isFinite(w?.usedPercent)) : []
      const w = windows.sort((a, b) => b.usedPercent - a.usedPercent || b.resetsAt - a.resetsAt)[0]
      if (w) out[tool] = { used: w.usedPercent, resets: w.resetsAt ?? null }
    }
    return out
  } catch { return {} }
}
/** One line for the owner, once per alert: in the log, and as an Orca item under "Needs you". Tried three times when Orca doesn't take it. */
export function tellOwner(cfg, alert) {
  const f = join(cfg.home, 'alerts.json'), seen = readJson(f, {})
  const was = seen[alert.key]
  if (was && (was.shown || !cfg.orca || was.tries >= 3)) return false
  if (!was) log(cfg.home, 'wakes.jsonl', { event: 'alert', text: alert.text })
  const orca = (...args) => runOrca(cfg, [...args, '--json'], 25000)
  const added = was?.item ? null : orca('bot', 'item', 'add', '--title', alert.title ?? `${cfg.bot} needs you`, '--description', alert.text)
  const n = was?.item ?? /"number"\s*:\s*(\d+)/.exec(added.stdout || '')?.[1] ?? null
  const set = n ? orca('bot', 'item', 'set', String(n), '--status', 'needs-you', '--comment', alert.text) : null
  const shown = set?.status === 0
  seen[alert.key] = { at: was?.at ?? nowIso(), item: n && Number(n), shown, tries: (was?.tries ?? 0) + 1 }; writeJson(f, seen)
  if (!shown) log(cfg.home, 'wakes.jsonl', { event: 'alert-not-shown', why: said(set || added).slice(0, 300) })
  return true
}
/** Marks the Orca items of alerts that are over as done, so "Needs you" holds only what still does. */
export function settleAlerts(cfg, current) {
  const f = join(cfg.home, 'alerts.json'), seen = readJson(f, {})
  for (const [key, a] of Object.entries(seen)) {
    if (!a.item || current.includes(key)) continue
    if (runOrca(cfg, ['bot', 'item', 'set', String(a.item), '--status', 'done', '--comment', 'This is over: nothing is needed any more.', '--json'], 25000).status !== 0) continue
    a.item = null; writeJson(f, seen)
  }
}

/** Whether b is known to be the chat a was: by its id or, `self` being told by this hook's own environment, by the first id Orca lists it under. */
export const sameChat = (cfg, a, b, { self = true } = {}) => !!a && (a === b || (self && chatsNow(cfg).find((c) => c.self)?.id === a))

// ---------- the facts the guard asks for ----------
// never a question on the screen, and never a lock the Superintendent's own git would have to wait for
const git = (dir, ...args) => spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8', timeout: 12000, windowsHide: true, env: { ...process.env, GIT_TERMINAL_PROMPT: '0', GIT_OPTIONAL_LOCKS: '0' } })
const names = (r) => (r.stdout || '').split('\0').filter(Boolean)
export const sameCommit = (x, y) => { const a = String(x || '').toLowerCase(), b = String(y || '').toLowerCase(); return a.length >= 7 && b.length >= 7 && (a.startsWith(b) || b.startsWith(a)) }
/** "owner/name" for a GitHub address or a gh --repo value, the whole path for anything else; always lower case. */
export function repoId(url) {
  const u = String(url ?? '').trim().replace(/\\/g, '/').replace(/\/+$/, '').replace(/\.git$/i, '')
  const m = /^(?:[a-z+]+:\/\/(?:[^@/]*@)?[^/:]+(?::\d+)?\/|[^@/\s]+@[^:/\s]+:)([^/]+\/[^/]+)$/i.exec(u) || /^(?:[\w-]+\.[\w.-]+\/)?([\w-][\w.-]*\/[\w.-]+)$/.exec(u)
  return (m ? m[1] : u).toLowerCase()
}
/** Whether the project has a repository on a server, and not only one in a folder: a pull request can be opened only there. */
const ON_GITHUB = /^[\w-][\w.-]*\/[\w.-]+$/                    // how repoId writes a repository there
export const hosted = (cfg) => (cfg.repos || []).some((r) => ON_GITHUB.test(repoId(r)))
const ON = /^(true|yes|on|1)$/i
const CODE_IN_RECORDS = /\.(py|sh|mjs|js|ts)$/i
const once = (fn) => { let v, done = false; return () => { if (!done) { v = fn(); done = true } return v } }

/** Which of these changed files are product, not records. Code inside the records folders counts as product (snippets/land_tested.sh). */
export function productFiles(files, dirs) {
  if (dirs.includes('.')) return []
  return files.filter((f) => !dirs.some((d) => `${f}/`.startsWith(`${d}/`)) || CODE_IN_RECORDS.test(f))
}

// ---------- the charter ----------
// "covered" with one of these words behind it is covered in part, and which part is for the owner to say
const LIMITED = /\b(except|but|unless|only|hold|held|ask|asking|not|never|until|without|cannot|(don|can|won)['’]?t)\b/i
// ... but an owner who takes the asking away ("no need to ask") doesn't limit it with that
const NO_ASKING = /\b(no need|(don['’]?t|do not) need|need(n['’]?t| not)|don['’]?t|do not|stop|no more)\s+(to\s+)?ask(ing)?\b/gi
const ROWS = {
  merging: { row: /^(act 1[^:]*:\s*)?merg(e|es|ing)\b/i, limits: () => true },
  records: { row: /^(act 7:\s*)?(the\s+)?records\s+push|^push\w*\s.*\brecords\b/i, limits: () => true },
  feature: { row: /^(act 1[^:]*:\s*)?push\w*\s(?!.*\brecords\b).*\bbranch/i, limits: (cell) => /\bpush/i.test(cell) }     // the row covers the PR and its reviews too
}
/** What the charter's own table says of an act: null when it is covered, else its words. */
export function charterCell(charter, act) {
  const { row, limits } = ROWS[act]
  const cells = String(charter ?? '').split(/\r?\n/).filter((l) => /^\s*\|/.test(l)).map((l) => l.split('|').slice(1).map((c) => c.replace(/\*\*/g, '').trim())).filter((c) => row.test(c[0] ?? '')).map((c) => c[1] || 'left blank')
  if (!cells.length) return act === 'merging' ? 'nothing is said about merging' : null
  return cells.find((c) => (!/^covered\b/i.test(c) || LIMITED.test(c.replace(NO_ASKING, ''))) && limits(c)) ?? null
}
const charterText = (cfg, c) => readFileSync(join(cfg.records, c.charter.path), 'utf8')
/** How the crew reads the charter's merge row, in words for the owner. */
const merges = (charter) => { const cell = charterCell(charter, 'merging'); return cell ? `for the owner, PR by PR ("${cell}")` : 'covered by the grant' }
export function mergingReads(cfg, slug) { try { return merges(charterText(cfg, readRecord(cfg, slug))) } catch (e) { return `can't be told: ${e.message.split('\n')[0]}` } }

// ---------- the steps before a merge ----------
/** The steps of a job that check its work and come before its merge (METHOD.md, "The flow, on one page"), by the names
 *  skills/f-board/progress.mjs has for them: what each is called, what does it, and how the charter names one it leaves
 *  out. The independent inspection is never left out (RULES.md, "A commission"). */
const CHECKS = {
  'gate-1': { name: 'the plan check', by: '/f-plancheck', as: /f-plancheck|plan.?check|gate.?1\b/gi },
  'gate-2': { name: 'the gate 2 review', by: 'METHOD.md §8', as: /gate.?2\b/gi },
  'base-vs-head': { name: 'base-vs-head', by: 'METHOD.md §8', as: /base.vs.head/gi },
  lens: { name: 'the lens inspection', by: '/f-inspect', as: /f-inspect|\blens\b/gi },
  independent: { name: 'the independent inspection', by: '/pack-review' },
  'fix-review': { name: 'the review of the last repairs', by: 'METHOD.md §8' },                    // a job without one has no such step
  ledger: { name: 'the acceptance ledger', by: 'METHOD.md §10', as: /\bledger\b/gi },
  greptile: { name: 'Greptile', by: '/f-greploop', as: /f-greploop|\bgreptile\b/gi }
}
const BESIDE = /^(the|acceptance|review|inspection|inspectors?)$/i                 // words a step's name may have beside it
/**
 * The steps the charter's "Steps left out" names, a line each: `- Greptile (job 48): what it is for. The owner: "skip it"`.
 * [{ step, jobs }], jobs null for every job and QUICK for every small one. A line counts only with the owner's answer in it
 * (the template's own line has none), and when it names one step and nothing else: "Greptile's third round" is no step.
 */
export function leftOut(charter) {
  const lines = String(charter ?? '').split(/\r?\n/), from = lines.findIndex((l) => /^#+\s*steps left out\b/i.test(l))
  if (from < 0) return []
  const end = lines.findIndex((l, n) => n > from && /^#+\s/.test(l))
  return lines.slice(from + 1, end < 0 ? undefined : end).flatMap((l) => {
    const colon = l.indexOf(':'), head = l.slice(0, colon)
    if (colon < 0 || /<[^>]*>/.test(l) || !/["“«][^"”»]+["”»]/.test(l.slice(colon))) return []
    const scope = /\(([^)]*)\)/.exec(head)?.[1].trim() ?? ''
    const ids = /^jobs?\s+(.+)$/i.exec(scope)?.[1].split(/\s*[,;&]\s*(?:and\s+)?|\s+and\s+/i)
    const jobs = /^((all|every|each) jobs?)?$/i.test(scope) ? null : /^((all|every|each) )?(quick|small) jobs?$/i.test(scope) ? 'QUICK'
      : ids?.every((x) => /^[\w.-]+$/.test(x)) ? ids : []                                    // a limit it can't read lets nothing through
    const named = head.replace(/^\s*(?:[-*+]|\d+\.)\s+/, '').replace(/\([^)]*\)/g, ' ')
    const whole = (as) => { const rest = named.replace(as, ' '); return rest !== named && (rest.match(/[\p{L}\p{N}]+/gu) ?? []).every((w) => BESIDE.test(w)) }
    return Object.keys(CHECKS).filter((step) => CHECKS[step].as && whole(CHECKS[step].as)).map((step) => ({ step, jobs }))
  })
}
const plainId = (id) => String(id ?? '').toLowerCase().replace(/^(j?)0+(?=.)/, '$1')
/** Whether the project has no Greptile: its repo profile says `none`, and each of them does where it has more than one product.
 *  They are where progress.mjs looks: foreman/, and the top of a repository that holds only records. */
const noGreptile = (cfg) => { const all = profiles(cfg); return all.length > 0 && all.every((text) => /^\|\s*PR review bot\s*\|[\s`*]*none\b/im.test(text)) }
const profiles = (cfg) => [join(cfg.records, 'foreman'), cfg.records].flatMap((dir) => { try { return readdirSync(dir).filter((f) => /^REPO-PROFILE.*\.md$/i.test(f)).map((f) => readFileSync(join(dir, f), 'utf8')) } catch { return [] } })
/** The skills the repo profiles name to check work against the framework their product is built on, such as /deep. The row
 *  is read as progress.mjs and endgame.mjs read it. */
const FRAMEWORK = /^\|\s*Framework check\s*\|(?![\s`*]*(?:none\b|<))(?:[^|\n]*?[\s`(*])?(\/[a-z][\w:-]*)/im
const frameworkChecks = (cfg) => [...new Set(profiles(cfg).map((text) => FRAMEWORK.exec(text)?.[1]).filter(Boolean))]
const SHA = /(?<![0-9a-z])[0-9a-f]{7,40}(?![0-9a-z])/gi
/** The job files: the open ones, in foreman/jobs/, or those that were signed off, in foreman/completed-jobs/. Each is
 *  { job, n, project, board, branch, merges, first, unit, open }: its J-number as progress.mjs finds it, its number on the
 *  board of its project, the commits it says it was merged as, and when its first and its newest unit line were written. */
function jobFiles(cfg, open = true) {
  const dir = join(cfg.records, 'foreman', open ? 'jobs' : 'completed-jobs')
  let files = []; try { files = readdirSync(dir, { recursive: !open }).filter((f) => f.endsWith('.md')) } catch {}
  return files.flatMap((f) => {
    let text; try { text = readFileSync(join(dir, f), 'utf8') } catch { return [] }
    const says = (label, value) => new RegExp(`\\*\\*${label}:\\*\\*[ \\t\`]*(${value})`, 'i').exec(text)?.[1] ?? null
    const n = Number((says('J-number', 'J\\d+') ?? says('Run', 'J\\d+') ?? /^#\s*(J\d+)\b/m.exec(text)?.[1])?.slice(1)), units = [...text.matchAll(/^UNIT (\S+)/gm)].map((m) => Date.parse(m[1])).filter(Boolean)
    return n ? [{ job: `J${n}`, n, project: says('Project', '[^\\s·`]+'), board: says('Board', '[^\\s·`]+')?.split('/').at(-1) ?? null, branch: says('Branch', '[^\\s`]+'), merges: (says('Merge', '[^\\n]*') ?? '').split(/\s+·\s+\*\*/)[0].match(SHA) ?? [], first: units.length ? Math.min(...units) : 0, unit: Math.max(0, ...units), open }] : []
  })
}
/** The J-numbers of the open jobs whose files name this branch: one, unless jobs share it. */
const jobsOn = (cfg, branch) => jobFiles(cfg).filter((j) => j.branch === branch).map((j) => j.job)
const isJob = (j, id) => [j.job, j.board].some((x) => x && plainId(x) === plainId(id))
/**
 * The jobs of this commission, those signed off as well, and never another session's: they have a unit line since its grant,
 * which only a Superintendent writes, or a branch that this bot has pushed under it, or the record has their merge by their
 * own J-number or commit. `merged` is that entry of the record. It goes by those two; else by the number on the board, and
 * of several jobs with one number the newest that is known to have begun by then has it: a second part begins after the first
 * was merged. One that was halted keeps its file beside the one that took its place, and is no work any more. What is merged
 * comes first, then the one worked on last.
 */
function itsJobs(cfg, slug, record = readRecord(cfg, slug)) {
  const since = Date.parse(record.granted), done = record.merged ?? [], pushed = new Set(readLines(join(cfg.home, 'log', 'guard.jsonl')).filter((e) => e.act === 'push' && !e.deny && e.slug === slug).flatMap((e) => String(e.branch).split(', ')))
  const own = (j, m) => j.merges.some((sha) => sameCommit(sha, m.sha)) || plainId(j.job) === plainId(m.job)
  const its = [...jobFiles(cfg), ...jobFiles(cfg, false)].filter((j) => j.unit >= since || pushed.has(j.branch) || done.some((m) => own(j, m))).sort((a, b) => b.n - a.n)
  const rest = done.filter((m) => { const of = its.find((j) => own(j, m)); if (of) of.merged = m; return !of })
  for (const m of rest) { const of = its.filter((j) => isJob(j, m.job) && !(j.first > Date.parse(m.at))).sort((a, b) => !a.first - !b.first)[0]; if (of) of.merged ??= m }
  const replaced = (j) => j.open && !j.merged && its.some((x) => x.n > j.n && x.board && plainId(x.board) === plainId(j.board) && x.project === j.project)
  return its.filter((j) => !replaced(j)).sort((a, b) => !!b.merged - !!a.merged || b.unit - a.unit)
}
/** The end games that are still open, as /f-signoff's lock has them (skills/f-signoff/endgame.mjs): [{ job, owes }]. The
 *  lock of a lane is another session's, unless it is for one of this commission's jobs. One that can't be read is open. */
function endGames(cfg, its, record) {
  const dir = join(cfg.records, 'foreman')
  let files = []; try { files = readdirSync(dir).filter((f) => /^ENDGAME-PENDING(-.+)?\.md$/.test(f)) } catch {}
  return files.map((f) => { let t = ''; try { t = readFileSync(join(dir, f), 'utf8') } catch {} return { lane: f !== 'ENDGAME-PENDING.md', job: /^job: (.+)$/m.exec(t)?.[1].trim() || '?', owes: [...t.matchAll(/^- \[ \] ([a-z-]+)/gm)].map((m) => m[1]) } })
    .filter((e) => !e.lane || e.job === '?' || its.some((j) => isJob(j, e.job)) || (record.merged ?? []).some((m) => plainId(m.job) === plainId(e.job)))
}
/** The job of this commission that was merged last, when it is signed off and its end game was never opened: the project's
 *  progress script counts a job as closed once its board has the close too. */
function halfClosed(cfg, its, timeout) {
  const last = its.filter((j) => j.merged).sort((a, b) => Date.parse(b.merged.at) - Date.parse(a.merged.at))[0]
  return last && !last.open && !/^(closed|undefined)$/.test(progressOf(cfg, last.job, timeout).state) ? last : null
}
const nameOf = (job) => (/^\d/.test(job) ? `job ${job}` : job)
/** What the project's own progress script makes of a job's papers: its result, or { why } when it can't be read. */
function progressOf(cfg, job, timeout = 45000) {
  const script = join(cfg.records, '.claude', 'skills', 'f-board', 'progress.mjs')
  const r = spawnSync(process.execPath, [script, job, '--root', cfg.records, '--json'], { cwd: cfg.records, encoding: 'utf8', timeout, windowsHide: true, env: { ...process.env, TOPPING_PROGRESS_NO_GH: '1' } })
  try { return JSON.parse(r.stdout) } catch { return { why: existsSync(script) ? `The steps of ${job} can't be read: ${said(r)}` : OLD } }
}
/** What the charter leaves out of this job, as the owner said it. Their word for small jobs is good for the small ones. */
const leftOutOf = (charter, now) => leftOut(charter).filter((x) => (x.jobs === 'QUICK' ? now.size === 'QUICK' : !x.jobs || x.jobs.some((id) => plainId(id) === plainId(now.job) || plainId(id) === plainId(now.board))))
/** What the charter leaves out of this job (`left`), and how its lens inspection stands where the job file skips it, as a
 *  small job's does (`skips`): that takes the owner's word too. Their word for small jobs holds while the diff touches no
 *  risky path (METHOD.md §4): the job file says so, with the code it was looked at. `waits`: only that check is missing. */
function leaves(charter, now) {
  const skips = !now.steps.some((s) => s.id === 'lens'), word = leftOutOf(charter, now), left = word.filter((x) => x.step !== 'lens' || x.jobs !== 'QUICK' || (skips && now.quick_check === 'done'))
  return { left, skips, waits: skips && !left.some((x) => x.step === 'lens') && word.some((x) => x.step === 'lens') }
}
/**
 * What the method does next in this commission, by the jobs' own papers, and which skill does it: for the Superintendent,
 * beside each message that sends it on. A long chat forgets its place in the sequence, and a compaction takes the skill's
 * text with it. What the charter leaves out, and a merge that is the owner's, it says as such. Empty while the owner has
 * stopped the work or changes the plan, and when it can't be told in time: the hooks that say it are stopped after 15 seconds.
 */
export function nextStep(cfg, slug, within = 9000) {
  try {
    const until = Date.now() + within, left = () => Math.max(until - Date.now(), 1), record = openRecord(cfg, slug), waiting = [...record.waiting, ...record.lost]
    if (record.amend || waiting.some((w) => w.kind === 'stop')) return ''
    const its = itsJobs(cfg, slug, record), owed = endGames(cfg, its, record)[0], FIRST = 'It comes before anything of the next job'
    if (owed) return `The end game of ${nameOf(owed.job)} is still open${owed.owes.length ? `, and owes: ${owed.owes.join(', ')}` : ''}. ${FIRST}: load /f-signoff and finish it. With no job left on the board it waits for the owner, who adds one or tops the board out (METHOD.md §11b): ask them.`
    const last = halfClosed(cfg, its, left())
    if (last) return `${last.job} is signed off, and its end game isn't done. ${FIRST}: load /f-signoff, open it (endgame.mjs open), and finish it.`
    const jobs = its.filter((j) => j.open).slice(0, 2), charter = charterText(cfg, record), ask = charterCell(charter, 'merging')
    if (!jobs.length) return jobFiles(cfg).length ? '' : 'No job has its file in foreman/jobs/. A job in hand needs one, and work order 1 writes it (METHOD.md §4); a master builder\'s is in its own folder until you take its papers over. Otherwise what comes next is the start of a job, with its site walk (METHOD.md §2), or the end of the commission (the playbook).'
    const passed = [], halted = [], theirs = [], at = jobs.flatMap((j) => {
      const name = `${j.job}${j.board ? ` (board ${j.board})` : ''}`
      const now = progressOf(cfg, j.job, left())
      if (!Array.isArray(now.next)) return []                                                    // no answer in time, a decision job, or an older Topping Out
      if (j.merged && !now.repair) return [`${name} is its sign-off and end game, with /f-signoff`]
      const { left: out, skips, waits } = leaves(charter, now), owed = now.next.filter((s) => !out.some((x) => x.step === s.id)), place = (id) => now.steps.findIndex((s) => s.id === id)
      if (skips && !out.some((x) => x.step === 'lens')) {                                        // as the guard has it: a small job's check comes last, at the final head
        const at = owed.findIndex((s) => (waits ? s.id === 'merged' : place(s.id) >= place('independent')))
        if (at >= 0) owed.splice(at, 0, waits ? { what: 'its QUICK check at the final head, which stands in for the lens inspection', by: 'METHOD.md §4' } : { what: 'the lens inspection, which its job file skips without the owner\'s word', by: '/f-inspect' })
      }
      const next = owed[0], held = waiting.find((w) => w.kind === 'held' && isJob(j, w.job))
      if (now.stopped) { halted.push(`${name} is halted on its board: ${now.stopped}. What settles that comes before any step of it.`); return [] }
      if (!next) return []
      if (now.crew === 'master builder' && next.id !== 'merged') theirs.push(j.job)
      if (now.passed.length) passed.push(`${j.job} has no paper for ${now.passed.join(', ')}`)
      if (next.id === 'merged' && held) return [`${name} is the merge, and that waits for the owner (item ${held.id})`]
      return [`${name} is ${next.what}, with ${next.by}${next.id === 'merged' && ask ? `, and only on the owner's word for this pull request (the charter: "${ask}")` : ''}`]
    })
    const first = at.length ? `By its papers, what comes next in ${at.join('; in ')}. Load the skill or read the part it names, and follow it: what you remember of it doesn't count.` : ''
    return [first, ...theirs.map((job) => `${job} has a master builder: when that is a session of its own, this step is its too, so wait for its files instead (the playbook, "Delegating one ticket to a Master Builder").`), passed.length ? `${passed.join('; ')}: write down what was done, and tell the owner once what wasn't.` : '', ...halted].filter(Boolean).join(' ')
  } catch { return '' }
}

const OLD = 'The guard reads a job\'s steps with the project\'s own Topping Out, and that one is too old. The owner updates it with /f-setup.'
/** What each merge waits for, what the owner left out, and what the charter leaves out in words the guard can't read. */
function stepLines(cfg, charter) {
  const all = leftOut(charter), clear = (x) => !x.jobs || x.jobs.length > 0, left = all.filter(clear), bot = !noGreptile(cfg), framework = frameworkChecks(cfg).join(' or '), every = (step) => left.some((x) => x.step === step && !x.jobs)
  const name = (s) => CHECKS[s].name + (s === 'base-vs-head' ? ' (instead of gate 2, where one session plans and builds)' : '')
  const waits = Object.keys(CHECKS).filter((s) => s !== 'fix-review' && !every(s) && (s !== 'greptile' || bot)).map((s) => name(s) + (s === 'ledger' && framework ? ` (${framework} on the final diff is a row of it)` : ''))
  const out = [...left.map((x) => `${CHECKS[x.step].name} (${!x.jobs ? 'every job' : x.jobs === 'QUICK' ? 'every small job' : `job ${x.jobs.join(', ')}`})`), ...(bot ? [] : ['Greptile (the repo profile says none)'])]
  return [['Each merge', `waits for ${waits.join(', ')}`], ...(out.length ? [['Left out', out.join(', ')]] : []),
    ...all.filter((x) => !clear(x)).map((x) => ['Not clear', `${CHECKS[x.step].name}: the guard can't read for which jobs the charter leaves it out, so it stays in`]),
    ['After it', 'the job is closed before the next one goes on: the sign-off, the report, the next ticket and the research for it, the board and the handover']]
}

/** What the owner is shown of a commission before their go, as [label, text]. The goals and the money are the record's, not the charter's. */
function planOf(cfg, c, charter) {
  const merging = merges(charter), cap = (b) => (b.none ? 'none (anything that costs extra stops and asks them)' : b.limit)
  return [
    ['Commission', `${c.name} (${c.slug}): ${c.outcome}`],
    ...c.goals.map((x) => ['Goals', `${x.id}. ${x.name}: ${x.start} -> ${x.target} ${x.unit} (${x.how})`]),
    ['Budgets', `spend cap ${cap(c.budgets.extras)}, rehearsals ${cap(c.budgets.testing)}`],
    ['Merging', !hosted(cfg) ? 'not possible here: this project has no repository on GitHub, and code lands only through a pull request there. Branches can be built and pushed'
      : merging === 'covered by the grant' ? 'by itself, once every check has passed' : merging.replace(/^for the owner/, 'yours')],
    ...(hosted(cfg) ? stepLines(cfg, charter) : []),
    ['Charter', `${c.charter.path} @ ${c.charter.commit}`]
  ]
}
/** What a changed plan has different from the one of the owner's last go: { from, was, is }, both null when that charter can't be read. */
function different(cfg, c, plan) {
  const { from, before } = c.amend, old = git(cfg.records, 'show', `${from}:./${c.charter.path}`)
  if (old.status !== 0 || !before) return { from, was: null, is: null }
  const then = planOf(cfg, { ...c, ...before }, old.stdout)
  const only = (a, b) => a.filter(([k, v]) => !b.some(([l, w]) => l === k && w === v)).map((x) => x.join(': '))
  return { from, was: only(then, plan), is: only(plan, then) }
}

/**
 * Whether a commission's charter can be granted as it stands: { ok, slug, charter, commit, again, recorded, line, plan,
 * mark }, or { ok: false, why }. again: it was changed since the owner's last grant, and what of the plan with that.
 * recorded: a grant of this very charter is on record. line: what asks the owner for their go. plan: what they are shown
 * first, and mark says whether it still reads the same.
 */
export function grantable(cfg, slug) {
  const no = (why) => ({ ok: false, why })
  if (!/^[\w-]+$/.test(slug ?? '')) return no('Name the commission: the name of its folder in foreman/commissions/.')
  let c; try { c = readRecord(cfg, slug) } catch (e) { return no(`${e.message}. /f-commission makes it, in its step 4.`) }
  if (c.closed) return no('This commission is closed. A new goal takes a new one.')
  // commission.py refuses to record a grant for these two, and by then the owner has said go
  if (!c.goals?.length) return no('It has no goals yet.')
  if (!['extras', 'testing'].every((b) => c.budgets?.[b]?.limit > 0 || c.budgets?.[b]?.none === true)) return no('Its record has a budget without a limit, and both budgets need a limit first.')
  const a = readJson(pathsOf(cfg).active)
  if (a && a.slug !== slug) { let other = null; try { other = readRecord(cfg, a.slug) } catch {} if (other && !other.closed) return no(`The commission ${a.slug} is still open in this project, and a project has one at a time. Close that one first.`) }
  const { path, commit } = c.charter
  if (!/^[0-9a-f]{7,40}$/i.test(commit) || !new RegExp(`^foreman/commissions/${slug}/\\S+$`).test(path)) return no(`Its record names no charter in foreman/commissions/${slug}/ with the commit it is at.`)
  const d = git(cfg.records, 'diff', '--quiet', commit, '--', path)
  const file = `foreman/commissions/${slug}/COMMISSION.json`
  if (d.status === 1) return no(`The charter file differs from the commit in its record (${commit}). Commit it, and ${c.state === 'ready' ? `put that commit in the record: its "commit" under "charter", in ${file}` : `record it: \`commission.py ${file} amend --commit <commit> --approved <today>\``}. Put a changed goal or budget into the record too. None of this needs the owner's go.`)
  const recorded = c.state !== 'ready' && !c.amend
  if (d.status !== 0) return no(`Git couldn't compare the charter with the commit in its record (${commit}).`)
  let pairs; try { pairs = planOf(cfg, c, charterText(cfg, c)) } catch (e) { return no(`Its charter can't be read: ${e.message.split('\n')[0]}.`) }
  const plan = pairs.map(([k, v], n) => `  ${(k === 'Goals' && pairs[n - 1][0] === k ? '' : k).padEnd(12)}${v}`), again = c.amend ? different(cfg, c, pairs) : null, mark = createHash('sha256').update(plan.join('\n')).digest('hex').slice(0, 16)
  return { ok: true, slug, charter: path, commit, again, recorded, line: `Say "go" to ${again ? 'carry on with the change' : recorded ? 'carry on with it in this chat' : 'start'}.`, plan, mark }
}

// ---------- files the Superintendent reads and never writes ----------
const RECORD = [/(^|\/)foreman\/commissions\/[^/]+\/COMMISSION\.json$/i, 'The commission\'s record changes only through commission.py.']
const KEPT = [
  [/(^|\/)foreman\/commissions\/[^/]+\/OWNER-WORDS\.md$/i, 'The owner\'s words are written only by the hook, as they send them. Read them; never write them.'],
  [/(^|\/)foreman\/commissions\/\.active\.json$/i, 'The binding is written only by the hook, when the owner says go.'],
  RECORD,
  [/(^|\/)foreman\/commissions\/[^/]+\/\.hooks(\/|$)/i, 'The hooks\' own files are written only by the hooks.'],
  [/(^|\/)\.claude\/skills\/f-commission(\/|$)/i, 'The commission\'s hooks and tool change only through Topping Out\'s own setup.']
]
const OWN = 'The Superintendent\'s own setup (SOUL.md, its hooks, its links and crew/) is the owner\'s to change.'
const GLOB = /[*?[{]/
/** Whether a path, * ? [ab] and {a,b} included, is this file or a folder above it. */
function covers(path, file) {
  const p = path.replace(/\/+$/, '')
  if (!GLOB.test(p)) return file === p || file.startsWith(`${p}/`)
  const re = p.replace(/[.+^$()|\\]/g, '\\$&').replace(/\*+/g, (m) => (m.length > 1 ? '.*' : '[^/]*')).replace(/\?/g, '[^/]').replace(/\{([^{}]*)\}/g, (_, a) => `(${a.split(',').join('|')})`)
  try { return new RegExp(`^${re}(/|$)`).test(file) } catch { return false }               // an open [ or { is a plain letter to the shell
}

/** ms: the time it has for all it looks up. A guard that is stopped refuses without a word: Claude stops it after 30
 *  seconds, the other two after 90 (setup.mjs, gate.mjs). */
export function guardFacts(cfg, i, ms = (i.tool ?? 'claude') === 'claude' ? 25000 : 80000) {
  const p = pathsOf(cfg)
  const until = Date.now() + ms, within = (ms) => Math.max(Math.min(ms, until - Date.now()), 500)
  const active = once(() => readJson(p.active))
  const mine = () => { const a = active(); return !!a && a.tool === (i.tool ?? 'claude') && a.session === i.session_id }
  const record = once(() => openRecord(cfg, active().slug))
  const open = () => [...record().waiting, ...record().lost]
  const charter = once(() => charterText(cfg, record()))
  const allowed = once(() => readLines(join(cfg.home, 'log', 'guard.jsonl')).filter((e) => !e.deny && e.slug === active().slug))
  const pr = (item) => ['pr', 'view', item.pr.url || String(item.pr.number), '--json', 'headRefOid', '--jq', '.headRefOid']
  const ghIn = (cwd, ...args) => { const r = run(cfg.gh || 'gh', args, { cwd, timeout: within(20000) }); return r.status === 0 ? r.stdout.trim() : null }
  const own = dirname(cfg.home)                                 // the bot's folder
  const ourRepos = (cfg.repos || []).map(repoId)
  const top = (dir) => low((git(dir, 'rev-parse', '--show-toplevel').stdout || '').trim())
  const remotes = (dir) => (git(dir, 'remote', '-v').stdout || '').split('\n').map((l) => l.split('\t')[1]?.replace(/ \(\w+\)$/, '')).filter(Boolean).map(repoId)
  /** Where a push to this remote, or to this address, goes. */
  const goes = (dir, remote) => (/[/\\:]/.test(remote) ? [remote] : (git(dir, 'remote', 'get-url', '--push', '--all', remote).stdout || '').trim().split('\n')).map(repoId)
  /** The records' own repository: the remotes of their folder that share its history (a fork and its parent both do). The product's address
   *  can be there too, so of several, one that was never fetched is not theirs. */
  const ofRecords = once(() => {
    const all = (git(cfg.records, 'remote').stdout || '').split('\n').filter(Boolean)
    const kin = all.length < 2 ? all : all.filter((r) => cfg.main.some((b) => git(cfg.records, 'merge-base', 'HEAD', `refs/remotes/${r}/${b}`).status === 0))
    return kin.flatMap((r) => goes(cfg.records, r))
  })
  /** The folders that hold records in this repository: none in the product's, when the records have one of their own. */
  const recordsIn = (names) => (names.some((id) => ofRecords().includes(id)) ? cfg.records_dirs : [])
  /** The pull request with this number, or the one that is at this very commit (the open one, when others were closed), as GitHub has it; null when it can't be told. */
  const pulls = new Map()
  const pull = ({ pr: n = null, head = null, dir = null, spec = null }) => {
    const key = JSON.stringify([n, head, dir, spec])
    if (!pulls.has(key)) {
      const found = ghIn(spec ? cfg.records : dir || cfg.records, 'pr', ...(n === null ? ['list', '--state', 'all', '--search', head] : ['view', String(n)]), ...(spec ? ['--repo', spec] : []), '--json', 'number,url,state,headRefName,headRefOid,changedFiles,files')
      let p = null; try { p = JSON.parse(found) } catch {}
      if (n === null) { const at = (Array.isArray(p) ? p : []).filter((x) => sameCommit(x?.headRefOid, head)), open = at.filter((x) => x.state === 'OPEN'), one = open.length ? open : at; p = one.length === 1 ? one[0] : null }
      pulls.set(key, p)
    }
    return pulls.get(key)
  }
  /** A path as git writes it, from the top of the folder's own repository; null when it can't be told. */
  const inRepo = ({ dir, path }) => {
    const full = path.startsWith(':') ? null : nativePath(path, dir)
    const under = full && git(dir, 'rev-parse', '--show-prefix')
    return under?.status === 0 ? slash(relative(resolve(realpathSync.native(dir), under.stdout.trim().replace(/[^/]+/g, '..')), real(full))) : null
  }

  /** What this job still owes before its pull request may merge, as the project's own progress script reads the papers its steps leave. */
  const unfinished = (job, pr) => {
    const now = progressOf(cfg, job, within(45000))
    if (now.why) return now.why
    if (!now.bar) return `${job} is a decision job, and those have no merge.`
    if (!now.head) return `The guard can't find the code of ${job} here, so it can't compare the job's papers with it. Fetch its branch, and check "Base:", "Worktree:" and "Target repo:" in the job file.`
    if (!sameCommit(now.head, pr.headRefOid)) return `PR #${pr.number} is at ${String(pr.headRefOid).slice(0, 7)}, and its branch here is at ${now.head.slice(0, 7)}. Bring the two together, so that what merges is what was read.`
    const { left, skips, waits } = leaves(charter(), now)
    if ((waits && now.quick_check === undefined) || (now.framework_check === undefined && frameworkChecks(cfg).length)) return OLD
    const why = waits ? `a small job skips it once its diff is checked for risky paths at this very code (METHOD.md §4): list them with \`git diff --name-only <base>..<head>\`, and write \`lens inspection: SKIP (QUICK), QUICK check: no risky path at ${now.head}\` in the job file, or run it` : 'the job file skips it: write `lens inspection: run` there and run it'
    const steps = !skips ? now.steps : now.steps.flatMap((s) => (s.id === 'independent' ? [{ id: 'lens', why }, s] : [s]))
    const open = steps.filter((s) => CHECKS[s.id] && (s.state !== 'done' || s.pending) && !left.some((x) => x.step === s.id))
    const may = open.find((s) => CHECKS[s.id].as)
    return !open.length ? null : `${job} still owes, before its merge: ${open.map((s) => `${CHECKS[s.id].name}, ${CHECKS[s.id].by} (${s.why || (s.pending ? `${s.pending} row(s) still PENDING` : s.state)})`).join('; ')}. Do them now, in the method's order. A step counts by the line its template asks for in its paper (foreman/method/templates/), written once the step is done. ${may ? `Only the owner can leave one out: ask them, and their answer goes into the charter's "Steps left out", as this line: \`- ${CHECKS[may.id].name} (job ${now.board || now.job}): <what it protects>. The owner: "<their words>"\`.` : 'It is never left out.'}`
  }

  const its = once(() => itsJobs(cfg, active().slug, record()))
  /** The branches with a pull request that was merged since the grant and that the record doesn't have, as GitHub tells it:
   *  for a merge that nobody recorded. None when it doesn't answer in time. */
  const mergedThere = once(() => {
    const at = ourRepos.filter((r) => ON_GITHUB.test(r)), since = Date.parse(record().granted), known = (p) => (record().merged ?? []).some((m) => sameCommit(m.sha, p.mergeCommit?.oid))
    return (at.length ? at.map((r) => ['--repo', r]) : [[]]).flatMap((which) => {
      if (until - Date.now() < 2000) return []
      try { return JSON.parse(run(cfg.gh || 'gh', ['pr', 'list', ...which, '--state', 'merged', '--limit', '50', '--json', 'headRefName,mergedAt,mergeCommit'], { cwd: cfg.records, timeout: within(6000) }).stdout).filter((p) => Date.parse(p.mergedAt) >= since && !known(p)).map((p) => p.headRefName) } catch { return [] }
    })
  })
  /** A job that is merged and not closed: the method closes one before the next goes on. */
  const unclosed = (but) => {
    const RULE = 'One job is closed before the next goes on', all = its(), owed = endGames(cfg, all, record())[0], not = (j) => !but.includes(j.job)
    if (owed) return `The end game of ${nameOf(owed.job)} is still open${owed.owes.length ? `: it owes ${owed.owes.join(', ')}` : ''}. ${RULE}: finish it with /f-signoff.`
    const j = all.filter((x) => x.open && not(x)).find((x) => x.merged || mergedThere().includes(x.branch)), last = j ? null : halfClosed(cfg, all.filter(not), within(8000))
    return j ? `${j.job} is merged and not closed. ${RULE}: /f-signoff, which ends with the report, the next ticket, the research for it, the board and the handover. If ${j.job} itself still needs a repair, that is its own work: put the repair's branch in the Branch line of its job file (METHOD.md §10, step 3).`
      : last ? `${last.job} is signed off, and its end game isn't done. ${RULE}: open it (endgame.mjs open) and finish it, with /f-signoff.` : null
  }

  const facts = {
    main: cfg.main,
    bound: mine,
    kept(path, dir, whole = false) {
      const text = slash(path ?? ''), full = nativePath(text, dir), slug = active()?.slug
      if (!full) return KEPT.find(([re]) => re.test(text))?.[1] ?? null
      // the playbook's last step of closing a commission
      if (whole && slug && low(real(full)) === low(real(p.active)) && readJson(p.record(slug))?.closed) return null
      // as it is written, with the links above it followed, and where it ends when it is a link itself: kept under one, it is kept
      const same = (x) => x; let target = full; try { target = realpathSync.native(full) } catch {}
      for (const [name, by] of [[full, same], [real(full), real], [target, real]]) {
        const at = low(name), under = (...x) => low(by(join(own, ...x)))
        if (['SOUL.md', 'AGENTS.md', 'CLAUDE.md'].some((x) => at === under(x))) return OWN
        if (['.claude', '.codex', '.agents', 'skills', basename(cfg.home)].map((x) => under(x)).some((d) => at === d || at.startsWith(`${d}/`))) return OWN
        const kept = KEPT.find(([re]) => re.test(slash(name)))
        // until the owner says go to it, a commission's record is a draft: commission.py itself says to change it by hand then
        const draft = kept === RECORD && readJson(full)
        if (kept && !(draft && draft.state === 'ready' && !draft.closed && draft.slug !== slug)) return kept[1]
        if (!(whole || GLOB.test(at))) continue
        // a folder that holds one of them, or a pattern that matches one
        if (covers(at, under(basename(cfg.home)))) return OWN
        if ([p.tool, p.active, ...(slug ? [p.record(slug), p.words(slug)] : [])].some((f) => covers(at, low(by(f))))) return 'This holds the commission\'s own files: its record, the owner\'s words, the binding or the hooks. Name only what you want gone.'
      }
      return null
    },
    grant() {
      const no = (why) => ({ ok: false, why })
      if (!mine()) return no('This chat isn\'t bound to an open commission, so no grant covers this. The owner\'s go comes first (SOUL.md, "Starting").')
      let c; try { c = record() } catch (e) { return no(`No grant can be checked: ${e.message}.`) }
      // that it is closed is in its last records, so those are pushed after it
      if (c.closed) return { ...no('The commission is closed: its grant covers nothing any more but its last records on main, within the hour.'), closing: Date.now() - Date.parse(c.closed.at) < 3600000 }
      if (c.amend) return no('The charter was changed, and waits for the owner\'s go (SOUL.md, "Starting").')
      const stop = c.waiting.find((w) => w.kind === 'stop')
      if (stop) return no(`The commission is stopped for the owner (item ${stop.id}: ${stop.text}). Go on only when they say so. A record that isn't pushed yet waits until then as well, and they needn't hear of it.`)
      const lost = c.lost[0]
      if (lost) return no(`Item ${lost.id} (${lost.kind}${lost.text ? `: ${lost.text}` : ''}) was waiting for the owner, and it is gone from the record without their answer: an older record was put back. Find the newest one (\`git log -- ${slash(relative(cfg.records, p.record(active().slug)))}\`), or, once the owner has answered, run \`clear --id ${lost.id}\`.`)
      if (c.state !== 'working') return no('Record the owner\'s grant first: `commission.py <COMMISSION.json> grant`.')
      if (!sameCommit(active().commit, c.charter.commit)) return no(`The grant that bound this chat names commit ${active().commit}, and the record names ${c.charter.commit}. That is a stop: tell the owner.`)
      const d = git(cfg.records, 'diff', '--quiet', c.charter.commit, '--', c.charter.path)
      if (d.status === 1) return no(`The charter file differs from the commit the owner granted (${c.charter.commit}). That is a stop: tell the owner.`)
      if (d.status !== 0) return no(`The guard couldn't compare the charter with the commit the owner granted (${c.charter.commit}).`)
      return { ok: true, slug: active().slug }
    },
    elsewhere({ dir = null, remote = null, spec = null, gh: byGh = false }) {
      if (!ourRepos.length) return 'This project had no remote repository when the bot was set up, so no grant covers a push or a merge. The owner runs the setup\'s install step again once it has one.'
      const other = (ids) => { const id = ids.find((x) => !ourRepos.includes(x)); return id ? `This goes to ${id}, and the grant covers this project only (${ourRepos.join(', ')}).` : null }
      const named = spec || (byGh && process.env.GH_REPO) || null
      if (named) return computed(named) ? 'Write the repository out in the command, so the guard can read it.' : other([repoId(named)])
      if (remote && /[/\\:]/.test(remote)) return other([repoId(remote)])
      if (!dir) return `The guard can't tell which folder this runs in. Start the command with \`cd "<full path>" && ...\`, or use \`git -C "<full path>"\`.`
      const where = String(dir).replace(/\\/g, '/')
      if (remote) {
        const r = git(dir, 'remote', 'get-url', '--push', '--all', remote)
        return r.status === 0 ? other(r.stdout.trim().split('\n').map(repoId)) : `${where} has no remote called ${remote}, so the guard can't tell where this goes.`
      }
      // nothing named: git and gh pick one of the folder's remotes, so each has to be this project
      const all = remotes(dir)
      if (!all.length) return `${where} has no remote, so the guard can't tell where this goes.`
      return other(all) && `${where} has remotes of other projects too, so name the one this goes to: ${byGh ? `\`gh pr merge <number> --repo ${ourRepos[0]}\`` : '`git push <remote> <commit>:refs/heads/<branch>`'}.`
    },
    held({ pr: n = null, head = null, dir = null }) {
      const items = open().filter((w) => w.kind === 'held' && w.pr)
      if (!items.length) return null
      const say = (w) => `PR #${w.pr.number} is held for the owner (item ${w.id}). When they have answered, clear the item, then merge.`
      if (n !== null) { const w = items.find((x) => Number(x.pr.number) === n); return w ? say(w) : null }
      if (computed(head)) return 'A PR is held for the owner, so write the commit\'s own id here: the guard has to see it isn\'t that one.'
      for (const w of items) {
        const sha = ghIn(dir || cfg.records, ...pr(w))
        if (!sha) return `The guard couldn't look up PR #${w.pr.number}, which is held for the owner, so it can't tell whether this is that one. Try again.`
        if (sameCommit(sha, head)) return say(w)
      }
      return null
    },
    narrowed({ pr: n = null, head = null, dir = null }) {
      let cell; try { cell = charterCell(charter(), 'merging') } catch { return 'The charter can\'t be read, so the guard can\'t tell whether merging is covered.' }
      if (!cell) return null
      const answered = new Set(allowed().filter((e) => e.act === 'answer' && e.pr).map((e) => Number(e.pr)))
      if (n === null && !computed(head)) n = pull({ head, dir })?.number ?? null
      return answered.has(n) ? null : `The charter keeps merging for the owner ("${cell}"). Open a held item for this PR (\`wait held\`), and merge once they have answered it.`
    },
    /** What the job, or the jobs, behind this pull request still owe before its merge. */
    owes({ pr: n = null, head = null, dir = null, spec = null }) {
      if (n === null && computed(head)) return 'Write the commit\'s own id: the guard has to see which job this is.'
      const which = n === null ? 'the pull request of this commit' : `PR #${n}`
      const p = pull({ pr: n, head: n === null ? head : null, dir, spec })
      if (!p?.headRefName) return `The guard couldn't look up ${which}, so it can't tell whether its job is done with the steps before the merge. ${n === null ? 'Land the very commit its pull request is at, and only one may be at it.' : 'Try again.'}`
      const files = (p.files ?? []).map((f) => f.path)                                          // GitHub names the first hundred
      const its = repoId(String(p.url ?? '').replace(/\/pull\/\d+.*$/, ''))                       // the repository it is in, by its own address
      if (files.length && files.length === p.changedFiles && !productFiles(files, recordsIn([its])).length) return null
      const jobs = jobsOn(cfg, p.headRefName)
      if (!jobs.length) return `No job file in foreman/jobs/ names the branch of PR #${p.number} (${p.headRefName}), so nothing shows which steps it has been through. A job starts with its file: work order 1 writes it (METHOD.md §3). If another session ran this job, bring its records in first. A pull request that is no job of the board is the owner's to merge.`
      for (const job of jobs) { const why = unfinished(job, p); if (why) return why }
      return unclosed(jobs)
    },
    /** What holds a push of a job's branch: the job before it, while that one is merged and not closed. */
    before(branch) { const jobs = jobsOn(cfg, branch); return jobs.length ? unclosed(jobs) : null },
    /** A charter that keeps these pushes for the owner: each needs an answer of theirs since the one before. */
    keeps(act) {
      let cell; try { cell = charterCell(charter(), act) } catch { return 'The charter can\'t be read, so the guard can\'t tell whether pushing is covered.' }
      if (!cell) return null
      const last = allowed().findLastIndex((e) => e.act === (act === 'records' ? 'push-records' : 'push'))
      return allowed().slice(last + 1).some((e) => e.act === 'answer' && e.kind === 'call') ? null
        : `The charter keeps ${act === 'records' ? 'pushing records' : 'pushing branches'} for the owner ("${cell}"). Ask them (\`wait call\`), and push once they have answered and you have cleared the item.`
    },
    branch(dir) { const r = git(dir, 'symbolic-ref', '--short', '-q', 'HEAD'); return r.status === 0 ? r.stdout.trim() : null },
    isTag(dir, name) { const is = (kind) => git(dir, 'show-ref', '--verify', '-q', `refs/${kind}/${name}`).status === 0; return is('tags') && !is('heads') },
    /** Settings of the folder's git that send a push somewhere its own words don't say. */
    settings(dir, remote, { loose = false, tags = true } = {}) {
      const set = (git(dir, 'config', '--get-regexp', '^(push\\.(default|followtags)|remote\\.pushdefault|remote\\..*\\.(push|mirror)|branch\\..*\\.pushremote)$').stdout || '').split('\n').map((l) => /^(\S+)\s(.*)$/.exec(l)).filter(Boolean)
      if (tags && set.some(([, k, v]) => k === 'push.followtags' && ON.test(v))) return 'This folder\'s git sends tags along with every push (push.followTags), and tags are the owner\'s. Add --no-follow-tags.'
      const other = !loose ? null : set.find(([, k, v]) => (k === 'push.default' ? /^(upstream|tracking|matching)$/.test(v) : /^remote\..*\.push$/.test(k) || (/^remote\..*\.mirror$/.test(k) && ON.test(v)) || (!remote && /pushdefault|pushremote/.test(k) && /[/\\:]/.test(v))))
      return other ? `This folder's git has a setting that decides where a push goes (${other[1]} = ${other[2]}). Write it out: \`git push <remote> <commit>:refs/heads/<branch>\`.` : null
    },
    /** What a push of `src` would put on main that isn't a record: against main as the remote has it now, and with what the same line adds and commits first. */
    outgoing(dir, remote, main, src, { paths = [], commits = false } = {}) {
      const no = (why) => ({ ok: false, why })
      if (computed(src)) return no('the commit is worked out when the command runs; write its id')
      const asked = git(dir, 'ls-remote', remote, `refs/heads/${main}`)
      const sha = (asked.stdout || '').split(/\s/)[0]
      if (asked.status !== 0 || !sha) return no(asked.status === 0 ? `${remote} has no branch called ${main}` : `${remote} didn't say where ${main} is now: ${said(asked)}`)
      const here = () => git(dir, 'cat-file', '-e', `${sha}^{commit}`).status === 0
      // somebody else pushed since: get that commit to compare with, and move no branch, no tag and no FETCH_HEAD
      if (!here()) git(dir, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', 'fetch', '-q', '--no-tags', '--no-write-fetch-head', '--refmap=', remote, main)
      if (!here()) return no(`${main} has moved on ${remote}; run \`git fetch ${remote}\` first, as a command of its own`)
      const r = git(dir, 'diff', '--name-only', '--no-renames', '-z', `${sha}...${src}`)     // a moved file counts at both ends; names come unquoted
      if (r.status !== 0) return no(said(r))
      const files = names(r)
      if (commits) files.push(...names(git(dir, 'diff', '--cached', '--name-only', '--no-renames', '-z')))
      // what the line adds in another worktree goes to that one's branch, not to the one this folder is on
      const same = /^(HEAD|@)$/.test(src) || src === facts.branch(dir)
      for (const x of paths) {
        if (same && x.dir && top(x.dir) !== top(dir)) continue
        const at = computed(x.path) ? null : inRepo(x)
        if (at === null) return no(`it can't read which file \`${x.path}\` is; write its path out`)
        files.push(at)
      }
      return { ok: true, product: productFiles([...new Set(files)], recordsIn(goes(dir, remote))) }
    },
    /** Whether putting files back (stash, reset --hard, checkout, restore, clean) would take the owner's words or an open item with it.
     *  source: the version that comes back; paths: null for everything; loose: takes files git doesn't track; ignored: and the ones it ignores. */
    undoes(dir, { paths = null, source = null, tracked = true, loose = false, ignored = false }) {
      const slug = active()?.slug
      if (!slug || !top(dir) || top(dir) !== top(cfg.records)) return null
      const near = paths?.map((x) => (computed(x) || x.startsWith(':') ? null : nativePath(x, dir))).map((x) => x && low(real(x)))
      const files = [p.record(slug), p.words(slug), p.active].filter((f) => !near || near.some((x) => x === null || covers(x, low(real(f)))))
      if (!files.length) return null
      const at = files.map((f) => slash(relative(cfg.records, f)))
      const changed = names(git(cfg.records, 'status', '--porcelain', '-z', '--ignored', '-uall', '--', ...at)).map((l) => ({ how: l.slice(0, 2), file: l.slice(3) }))
      const hit = changed.find((c) => (c.how === '??' ? loose : c.how === '!!' ? ignored : tracked)) ?? (tracked && source && git(cfg.records, 'diff', '--quiet', source, '--', ...at).status === 1 ? { file: at[0] } : null)
      return hit ? `This would put back an older version of the commission's own files (${hit.file}), and the owner's words or an open item with them. Commit them first, or name only the files you want to put back.` : null
    },
    /** null when this is the open commission's own record and this is its chat. */
    notMine(file, dir) {
      if (!mine()) return 'This chat isn\'t the one the commission is bound to, so it records nothing for the owner. Their go comes first (SOUL.md, "Starting").'
      const at = computed(file) ? null : nativePath(String(file ?? ''), dir)
      return at && low(real(at)) === low(real(p.record(active().slug))) ? null : `Name the open commission's own record: \`cd "${slash(cfg.records)}" && python .claude/skills/f-commission/commission.py foreman/commissions/${active().slug}/COMMISSION.json ...\`.`
    },
    item(id) { return open().find((w) => w.id === id) ?? null },
    ownerSpokeSince(at) { return Date.parse(readState(cfg.home, i.session_id)?.typed_at) > Date.parse(at) },
    grantLine() {
      const c = record()
      return sameCommit(active().commit, c.charter.commit) ? null
        : `The owner granted the charter at ${active().commit}, and it is recorded at ${c.charter.commit}. Ask for their go on that one first (SOUL.md, "Starting").`
    }
  }
  return facts
}

/** Old session notes, so the folder never fills: the newest 50 are kept. */
export function tidyState(home) {
  const dir = join(home, 'state')
  const all = readdirSync(dir).filter((n) => n.endsWith('.json')).map((n) => ({ p: join(dir, n), t: statSync(join(dir, n)).mtimeMs })).sort((a, b) => b.t - a.t)
  for (const { p } of all.slice(50)) rmSync(p, { force: true })
}
