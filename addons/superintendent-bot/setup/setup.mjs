#!/usr/bin/env node
// Sets the crew up in the bot's folder with its timer, and takes it all away again.
//
//   node setup/setup.mjs install --records <project folder> [--bot <name>] [--repos owner/name,...] [--apply]
//                                                               everything the bot needs, its timer too; again to repair it
//   node setup/setup.mjs update --repo <project folder> [--apply]
//                                                               what /f-setup runs: this project's bot, brought up to this checkout once the project is
//   node setup/setup.mjs approve [--bot <name>] [--apply]      once, to use Codex: approves the bot's hooks in the owner's Codex settings
//   node setup/setup.mjs status  [--bot <name>]                 what is installed, bound and running
//   node setup/setup.mjs hold    [--bot <name>] [--why "..."]   stop waking; nothing else changes
//   node setup/setup.mjs resume  [--bot <name>]                 wake again
//   node setup/setup.mjs remove  [--bot <name>] [--apply]      takes the timer and every file of the crew's away
//
// install, update, approve and remove only say what they would do until --apply. The project is read, never written, but for
// one thing: `update` merges main into a working copy that is the bot's own, as the bot does itself before it pushes records.
// Everything the crew owns is in the bot's own folder, ~/.orca/bots/<bot>/, and named in crew/receipt.json. The one
// thing outside it is what `approve` adds to the owner's Codex settings, and `remove` takes that back.
import { copyFileSync, existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, readlinkSync, realpathSync, rmSync, rmdirSync, symlinkSync, unlinkSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { basename, dirname, join, resolve } from 'node:path'
import { homedir } from 'node:os'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { VERSION, hosted, loadConfig, low, mergingReads, nextUp, nowIso, openRecord, pathsOf, readJson, readLines, readState, reason, repoId, runOrca, slash, writeJson, writeText } from '../engine/crew.mjs'
import { COPY, freshen, rulesOf, theirs as otherRules } from '../engine/rules.mjs'
import { TOOLS, toolOf } from '../engine/tools.mjs'
import { approve as approveIn, approved, takeBack } from './codex.mjs'
import { botWaits, botsOf, receiptRevision } from '../../../skills/f-setup/install.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const REPO = resolve(HERE, '..')
const WIN = process.platform === 'win32'
const ENGINE = ['shell.mjs', 'message.mjs', 'tools.mjs', 'guard.mjs', 'wake.mjs', 'crew.mjs', 'rules.mjs', 'hook.mjs', 'gate.mjs', 'ready.mjs', 'should-wake.mjs']
const MINE = 'crew/engine/'                               // how the crew's own hook entries are told from anyone else's
const TOPPING = 'f-commission/hooks/hook.mjs'
const hash = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16)

export class Refused extends Error {}

// ---------- finding things ----------

/** The bot's folder, by that folder, or by the name or id in its bot.json. With none given: the one the crew is in, else the one called Superintendent. */
export function findBot(name, root = process.env.CREW_BOTS_ROOT || join(homedir(), '.orca', 'bots')) {
  const all = !existsSync(root) ? [] : readdirSync(root, { withFileTypes: true }).filter((d) => d.isDirectory())
    .map((d) => ({ folder: join(root, d.name), bot: readJson(join(root, d.name, 'bot.json')) })).filter((b) => b.bot)
  const low = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]/g, '')
  const mine = name ? [] : all.filter((b) => existsSync(join(b.folder, 'crew', 'receipt.json')))
  if (mine.length === 1) return mine[0]
  name ||= 'Superintendent'
  const hits = all.filter((b) => low(b.bot.name) === low(name) || low(basename(b.folder)) === low(name) || b.bot.id === name), itself = all.find((b) => b.folder === name)
  if (itself || hits.length === 1) return itself ?? hits[0]
  const there = all.map((b) => b.bot.name).join(', ') || 'none'
  throw new Refused(hits.length ? `More than one bot is called ${name}: use its id with --bot.` : `Orca has no bot called ${name} on this computer (bots here: ${there}). Create it in Orca first: New bot, name it ${name}, agent Claude.`)
}

/** What the project must already have. */
export function checkProject(records) {
  const need = ['.claude/skills/f-commission/hooks/hook.mjs', '.claude/skills/f-commission/commission.py', '.claude/skills/f-board/progress.mjs', 'foreman/method/Superintendent-Playbook.md', 'foreman/method/RULES.md', '.claude/agents']
  const missing = need.filter((n) => !existsSync(join(records, n)))
  if (missing.length) throw new Refused(`${slash(records)} isn't a project with Topping Out installed: it lacks ${missing.join(', ')}. Run /f-setup there first.`)
}
/** What Orca's command is called. On Linux a plain `orca` is the GNOME screen reader, which must never be started from here. */
export const orcaName = (platform = process.platform) => (platform === 'linux' ? 'orca-ide' : 'orca')
export const orcaProgram = (look = which, platform) => { const e = process.env.CREW_ORCA, set = e && (e.startsWith('[') ? JSON.parse(e) : e); return e ? (set.length ? set : null) : look(orcaName(platform)) }
const which = (name) => { const r = spawnSync(WIN ? 'where' : 'which', [name], { encoding: 'utf8', windowsHide: true }); return r.status === 0 ? (r.stdout.split(/\r?\n/).find((l) => (WIN ? /\.exe$/i.test(l) : l)) || '').trim() || null : null }

// ---------- the hooks ----------

const FILES = { claude: ['.claude', 'settings.local.json'], codex: ['.codex', 'hooks.json'], agy: ['.agents', 'hooks.json'] }
const GROUP = 'topping-out-crew'                          // agy keeps hooks in named groups: this one is the crew's, Topping Out's own among them

/** The hook entries for the bot's folder, by program: Topping Out's own, as the project's install would write them, with
 *  the crew's message hook in place of its words hook (which it calls for the owner's messages), and the crew's others. */
export async function hookEntries(records, home) {
  const { configFor } = await import(pathToFileURL(join(records, '.claude', 'skills', 'f-commission', 'hooks', 'hook.mjs')).href)
  const theirs = (tool, words) => {
    let h; try { h = configFor(tool, records).hooks } catch {}
    if (![words, 'SessionStart', 'PreToolUse'].every((ev) => h?.[ev])) throw new Refused('The project\'s Topping Out and this add-on don\'t fit together: its hooks have another shape. Update the older of the two.')
    return Object.fromEntries(Object.entries(h).filter(([ev]) => ev !== words).map(([ev, list]) => [ev, [...list]]))
  }
  const at = (file) => slash(join(home, 'engine', file))
  return { claude: claudeEntries(theirs('claude', 'UserPromptSubmit'), at), codex: codexEntries(theirs('codex', 'UserPromptSubmit'), at), agy: agyEntries(theirs('agy', 'PreInvocation'), at) }
}
function claudeEntries(out, at) {
  const mine = (args, { timeout = 30, ...more } = {}) => ({ hooks: [{ type: 'command', command: 'node', args: [at('hook.mjs'), ...args], timeout, ...more }] })
  out.UserPromptSubmit = [mine(['prompt'])]
  for (const ev of ['SessionStart', 'Stop', 'StopFailure', 'Interrupt']) out[ev] = [...(out[ev] || []), mine(['state', ev], { timeout: 15 })]
  out.SessionEnd = [mine(['state', 'SessionEnd'], { timeout: 5 })]
  // a guard that crashes refuses the call: only this hook fails closed. It sees every tool, not a list of them: Monitor
  // runs shell commands too, and so may a tool Claude Code gets later
  out.PreToolUse = [mine(['guard'], { onFailure: 'block' }), ...(out.PreToolUse || [])]
  return out
}
// neither of these two refuses a call when its hook breaks, so there the guard is reached through engine/gate.mjs; and
// neither has a hook for a turn that was stopped or failed: the wake check asks Orca about those
function codexEntries(out, at) {
  const mine = (command, more) => ({ hooks: [{ type: 'command', command, commandWindows: command, timeout: 30, ...more }] })
  const whole = { additionalContextLimit: 0 }                                              // what these two say is never cut short
  out.UserPromptSubmit = [mine(`node "${at('hook.mjs')}" prompt --tool codex`, whole)]
  out.SessionStart = [...out.SessionStart, mine(`node "${at('hook.mjs')}" state SessionStart --tool codex`, whole)]
  out.PreToolUse = [mine(`node "${at('gate.mjs')}" codex`, { timeout: 120 }), ...out.PreToolUse]
  out.Stop = [...(out.Stop || []), mine(`node "${at('hook.mjs')}" state Stop --tool codex`)]
  return out
}
function agyEntries(out, at) {
  const mine = (command, timeout = 30) => ({ type: 'command', command, timeout })
  out.PreInvocation = [mine(`node "${at('hook.mjs')}" invocation --tool agy`)]
  out.PreToolUse = [{ matcher: '.*', hooks: [mine(`node "${at('gate.mjs')}" agy`, 120)] }, ...out.PreToolUse]
  out.Stop = [...(out.Stop || []), mine(`node "${at('hook.mjs')}" state Stop --tool agy`)]
  return out
}
const ours = (command) => { const t = JSON.stringify(command); return t.includes(MINE) || t.includes(TOPPING) }
/** A hook entry without the crew's commands: the entry itself when it holds none, nothing when it holds no other. */
const without = (entry) => { const left = Array.isArray(entry?.hooks) ? entry.hooks.filter((h) => !ours(h)) : null; return !left || left.length === entry.hooks.length ? [entry] : left.length ? [{ ...entry, hooks: left }] : [] }
/** The bot's settings with the crew's entries put in (or, with none, taken out), and everybody else's left as they are. */
export function withHooks(settings, entries) {
  const out = { ...(settings || {}) }
  const hooks = {}
  for (const [ev, list] of Object.entries(out.hooks || {})) { const kept = list.flatMap(without); if (kept.length) hooks[ev] = kept }
  for (const [ev, list] of Object.entries(entries || {})) hooks[ev] = [...(hooks[ev] || []), ...list]
  if (Object.keys(hooks).length) out.hooks = hooks; else delete out.hooks
  return out
}
/** The same for any of the three files. */
const withEntries = (tool, file, entries) => { if (tool !== 'agy') return withHooks(file, entries); const { [GROUP]: _, ...rest } = file || {}; return entries ? { ...rest, [GROUP]: entries } : rest }
const hookFile = (folder, tool) => join(folder, ...FILES[tool])

// ---------- links ----------

const linkAt = (p) => { try { return lstatSync(p).isSymbolicLink() ? realpathSync(p) : null } catch { return undefined } }   // undefined: nothing there or a dead link
const samePath = (a, b) => low(a) === low(b)
function wantedLinks(records, folder) {
  const skills = join(records, '.claude', 'skills')
  const names = readdirSync(skills, { withFileTypes: true }).filter((d) => existsSync(join(skills, d.name, 'SKILL.md'))).map((d) => d.name)
  return [{ at: join(folder, '.claude', 'agents'), to: join(records, '.claude', 'agents') }, ...names.map((n) => ({ at: join(folder, 'skills', n), to: join(skills, n) }))]
}
/** A name in this folder that nothing has yet, so no text of the owner's is ever written over: SOUL.before.md, SOUL.before-2.md, ... */
const freeName = (dir) => { for (let n = 1; ; n++) { const f = join(dir, `SOUL.before${n > 1 ? `-${n}` : ''}.md`); if (!existsSync(f)) return f } }
const befores = (home) => readdirSync(home).filter((n) => /^SOUL\.before(-\d+)?\.md$/.test(n)).sort((a, b) => parseInt(a.slice(12), 10) - parseInt(b.slice(12), 10) || a.length - b.length)
/** What each remote calls its main branch, asked of the remote itself: a push to that one is a push to main, whatever its name. */
function mainBranches(records, remotes) {
  return remotes.map((r) => /^ref: refs\/heads\/(\S+)\s+HEAD/m.exec(spawnSync('git', ['-C', records, 'ls-remote', '--symref', r, 'HEAD'], { encoding: 'utf8', timeout: 20000, windowsHide: true, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } }).stdout || '')?.[1] ?? null)
}
// removes a link, never what it points at
function dropLink(p) { let st; try { st = lstatSync(p) } catch { return } if (st.isSymbolicLink()) { try { unlinkSync(p) } catch { rmdirSync(p) } } }

// ---------- install ----------

// only what changed, and each file whole: an update may come while the bot works, and its hooks start anew at every call
const same = (file, content) => existsSync(file) && readFileSync(file).equals(Buffer.from(content))
const put = (file, content) => { if (!same(file, content)) writeText(file, content) }
/** A value as text, whatever order its names stand in. */
const flat = (v) => JSON.stringify(v, (_, x) => (x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.entries(x).sort()) : x))
const fill = (text, cfg) => text.replaceAll('{{PROJECT}}', cfg.project).replaceAll('{{RECORDS}}', slash(cfg.records)).replaceAll('{{HOME}}', slash(cfg.home)).replaceAll('{{SETUP}}', cfg.setup).replaceAll('{{PYTHON}}', cfg.python).replaceAll('{{ORCA}}', orcaName())

export async function install({ bot: name, records, project, main, recordsDirs, repos: more = [], apply = false, root, say = console.log }) {
  if (!records) throw new Refused('Say which project: --records <the folder that holds foreman/>.')
  records = realpathSync(resolve(records))
  checkProject(records)
  const { folder, bot } = findBot(name, root)
  if (bot.agent && !toolOf(bot.agent)) throw new Refused(`${bot.name} runs on ${bot.agent}, and there is no guard for that one. Change the bot's agent in Orca to Claude, Codex or Antigravity first.`)
  const home = join(folder, 'crew')
  const old = readJson(join(home, 'receipt.json'))
  if (old && !samePath(old.records, records)) throw new Refused(`${bot.name} is set up for ${old.records}. For another project, make another bot in Orca and add --bot <its name>. To move this one there, run setup.mjs remove first, so that its timer and its guard never look at two projects.`)
  const was = old ? readJson(join(home, 'crew.json'), {}) : {}
  const extra = more.length ? more : was.extra_repos || []
  const remotes = (spawnSync('git', ['-C', records, 'remote', '-v'], { encoding: 'utf8', windowsHide: true }).stdout || '').split('\n').map((l) => l.split('\t')).filter((l) => l[1])
  const named = [...new Set(remotes.map((l) => l[0]))], branches = mainBranches(records, named)
  const cfg = {
    version: VERSION, bot: bot.name, project: project || old?.project || basename(records), records: slash(records),
    // the only repositories a grant covers: the project's own remotes as they are now, and any named with --repos
    repos: [...new Set([...remotes.map((l) => l[1].replace(/ \((fetch|push)\)$/, '')), ...extra].map(repoId))], extra_repos: extra,
    main: [...new Set([...(main || was.main || ['main', 'master']), ...branches.filter(Boolean)])], records_dirs: recordsDirs || was.records_dirs || ['foreman', 'work-sessions'],
    setup: slash(join(REPO, 'setup', 'setup.mjs')), orca: orcaProgram(), python: process.env.FOREMAN_PYTHON || (WIN ? 'python' : 'python3'), limits: was.limits || {}
  }
  const entries = await hookEntries(records, home)
  const files = Object.keys(FILES).map((tool) => {
    const file = hookFile(folder, tool), now = existsSync(file) ? readJson(file) : {}
    if (!now || typeof now !== 'object' || Array.isArray(now)) throw new Refused(`${slash(file)} isn't a JSON object. Fix it by hand first; nothing was written.`)
    return { tool, file, now }
  })
  const soul = fill(readFileSync(join(REPO, 'bot', 'SOUL.md'), 'utf8'), { ...cfg, home })
  const texts = ['WAKE.md', 'FRESH-LOOK.md'].map((f) => [f, fill(readFileSync(join(REPO, 'bot', f), 'utf8'), { ...cfg, home })])
  const soulFile = join(folder, 'SOUL.md')
  const soulNow = existsSync(soulFile) ? readFileSync(soulFile, 'utf8') : null
  const links = wantedLinks(records, folder)
  const blocked = links.filter((l) => { const t = linkAt(l.at); return t === null || (t && !samePath(t, realpathSync(l.to))) })   // a real folder, or a link of someone else's
  if (blocked.length) throw new Refused(`${slash(blocked[0].at)} is already there, and this setup didn't make it${blocked.length > 1 ? ` (and ${blocked.length - 1} more)` : ''}. Move it away first; nothing was written.`)
  if (otherRules({ home })) throw new Refused(`${slash(join(folder, ...COPY))} is where the bot's copy of the project's rules goes, and what is there now isn't that copy. Give it another name, or take the link away that leads there; nothing was written.`)

  // what is not yet as this checkout has it, in the owner's words
  const told = [...(soulNow === soul ? [] : ['SOUL.md']), ...texts.filter(([f, text]) => !same(join(home, f), text)).map(([f]) => f)]
  const scripts = ENGINE.filter((f) => !same(join(home, 'engine', f), readFileSync(join(REPO, 'engine', f)))).length
  const hooks = files.filter(({ tool, now }) => flat(now) !== flat(withEntries(tool, now, entries[tool]))).map(({ tool }) => TOOLS[tool].name)
  const has = readJson(join(home, 'crew.json')), set = has && [...new Set([...Object.keys(has), ...Object.keys(cfg)])].filter((k) => flat(has[k]) !== flat(cfg[k]))
  const rules = rulesOf(cfg), copy = join(folder, ...COPY), read = rules ? !same(copy, rules.text) : rules === null && existsSync(copy)
  const linked = links.filter((l) => !linkAt(l.at)).length + (old?.links || []).filter((at) => !links.some((l) => samePath(l.at, at))).length
  const changes = [told.length && `its instructions (${told.join(', ')})`, scripts && `${scripts} of its ${ENGINE.length} scripts`, hooks.length && `its hooks for ${hooks.join(', ')}`,
    linked && `${linked} of its links to the project's skills`, read && 'its copy of the project\'s rules', set ? set.length && `its settings (${set.join(', ')})` : 'its settings', !old?.automation && 'its timer, which is missing'].filter(Boolean)

  const verb = apply ? '' : 'would '
  const theirs = soulNow !== null && soulNow !== soul && !(old && hash(soulNow) === old.soul), keepAs = freeName(home)
  say(`${bot.name} (${slash(folder)}) for ${cfg.project} (${cfg.records})`)
  say(`  ${verb}write crew/: ${ENGINE.length} scripts, ${texts.map((t) => t[0]).join(', ')}, crew.json, receipt.json`)
  say(`  ${verb}${soulNow === null || soulNow === soul ? 'write' : 'replace'} SOUL.md${theirs ? ` (the one there now is kept as crew/${basename(keepAs)})` : ''}`)
  say(`  ${verb}link the project's ${links.length - 1} skills and its inspectors`)
  if (rules) say(`  ${verb}keep the project's rules in front of it, as every session in the project has them (${rules.names.join(', ')})`)
  say(`  ${verb}let a grant cover merges and pushes in ${cfg.repos.join(', ') || 'no repository (the project has no remote)'} only`)
  if (!hosted(cfg)) say('  note: the project has no repository on GitHub. The bot can build there and push branches, but it can\'t merge: code lands only through a pull request')
  say(`  ${verb}treat a push to ${cfg.main.join(', ')} as a push to main`)
  named.forEach((r, k) => { if (!branches[k]) say(`  note: ${r} didn't say what its main branch is called. If it is none of those, add --main <name>`) })
  for (const { tool } of files) say(`  ${verb}add hooks for ${TOOLS[tool].name} to ${FILES[tool].join('/')}: ${Object.keys(entries[tool]).join(', ')}`)
  // a session that ran with the crew's hooks has left its notes: then the bot has a chat that knows these files, and it is left alone
  let fresh = true; try { fresh = !readdirSync(join(home, 'state')).length } catch {}
  if (!old?.automation) say(`  ${verb}make its timer: every 10 minutes it looks whether ${bot.name} has stopped with work left, and only then wakes it`)
  if (fresh) say(`  ${verb}switch "Look around" off for it, which would wake it for nothing, and ${verb}open a new chat with it (the one there now stays in its history)`)
  if (!cfg.orca) say('  note: no orca program was found, so alerts stay in the log')
  if (!apply) { say('Nothing was written. Add --apply to do it.'); return { applied: false, folder, home, cfg, changes } }

  mkdirSync(join(home, 'engine'), { recursive: true })
  for (const f of ENGINE) put(join(home, 'engine', f), readFileSync(join(REPO, 'engine', f)))
  for (const [f, text] of texts) put(join(home, f), text)
  writeJson(join(home, 'crew.json'), cfg)
  if (theirs) writeFileSync(keepAs, soulNow)
  put(soulFile, soul)
  freshen({ ...cfg, home }, rules)
  const made = []
  for (const l of links) {
    if (linkAt(l.at)) { made.push(l.at); continue }
    dropLink(l.at)
    mkdirSync(dirname(l.at), { recursive: true })
    symlinkSync(l.to, l.at, WIN ? 'junction' : 'dir'); made.push(l.at)
  }
  for (const gone of (old?.links || []).filter((p) => !made.some((m) => samePath(m, p)))) dropLink(gone)
  for (const { tool, file, now } of files) put(file, JSON.stringify(withEntries(tool, now, entries[tool]), null, 2) + '\n')
  const head = spawnSync('git', ['-C', REPO, 'rev-parse', '--short', 'HEAD'], { encoding: 'utf8', windowsHide: true })
  const { ours: mine, total } = codexHooks(entries); let given = null; if (old?.codex) try { given = await approved(folder, mine, total) } catch {}
  writeJson(join(home, 'receipt.json'), {
    version: VERSION, bot: bot.name, bot_id: bot.id ?? null, project: cfg.project, records: cfg.records, installed: nowIso(), crew_commit: head.status === 0 ? head.stdout.trim() : null,
    soul: hash(soul), links: made.map(slash), engine: Object.fromEntries(ENGINE.map((f) => [f, hash(readFileSync(join(home, 'engine', f)))])), automation: old?.automation ?? null, codex: old?.codex ? { ...old.codex, waiting: given?.waiting ?? 0 } : null
  })
  // what only Orca can do. The files are in place whatever it answers, and running this again does what is left
  const now = loadConfig(home), left = []
  const ask = (what, instead) => { const r = orca(now, [...what, '--json']); if (r.status !== 0) left.push(`${instead} (Orca said: ${said(r)}).`) }
  try { makeTimer(now) } catch (e) { if (!(e instanceof Refused)) throw e; left.push(`${e.message} Run this again once that is put right: until then nothing wakes ${bot.name}.`) }
  if (fresh && now.orca) {
    ask(['bot', 'look-around', 'set', '--bot', now.bot, '--off'], 'Switch "Look around" off yourself, in its settings under Schedule')
    ask(['bot', 'new-chat', '--bot', now.bot], `Open a new chat with ${bot.name} yourself, so that it starts with these files`)
  }
  if (left.length) say(`${old ? 'Updated' : 'Installed'}, but for this:\n${left.map((l) => `  - ${l}`).join('\n')}`)
  else if (!fresh) say(`Updated. ${bot.name} goes on in the chat it has.`)
  if (fresh) say(`${left.length ? 'Then two' : `Installed, and a new chat with ${bot.name} is open. Two`} things are left, both in Orca:\n  1. Check that it has full access: the bot's settings, Permissions. Orca gives a new bot that, and it needs it to work while nobody is there. The guard that checks its merges and pushes is in place now.\n  2. In its chat, say what you want done. It shows you the plan first, and starts when you say "go".`)
  if (!old?.codex) say('To switch it to Codex (GPT) one day, run `setup.mjs approve --apply` once first: until then Codex skips these hooks without a word.')
  else if (given?.waiting) say(`${given.waiting} of its hooks for Codex changed. Codex skips those until you approve them: run \`setup.mjs approve --apply\` again before you switch it there.`)
  return { applied: true, folder, home, cfg, changes, left: left.length, todo: left, unapproved: old?.codex ? given?.waiting ?? 0 : 0 }
}

// ---------- update ----------

const TOPPING_OUT = resolve(REPO, '..', '..')
const git = (dir, ...a) => { const r = spawnSync('git', ['-C', dir, ...a], { encoding: 'utf8', windowsHide: true, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } }); return r.status === 0 ? r.stdout.trim() : null }
// what the bot works by: its instructions name these files, and its hooks call them
const WORKS_BY = ['skills', 'agents', 'templates', 'snippets', 'METHOD.md', 'RULES.md', 'REHEARSAL.md', 'Superintendent-Playbook.md']

/** The bot and its project's Topping Out go together, and the project goes first. So: { why } while something else has to be
 *  done before this bot can be updated, { from } when its own working copy still has to take that update in from main, else {}. */
function before(b, repo) {
  if (git(b.records, 'rev-parse', '-q', '--verify', 'MERGE_HEAD')) return { why: `a merge is unfinished in ${slash(b.records)}, so its files are half one version and half another. Ask it in its chat to finish that` }
  const head = git(TOPPING_OUT, 'rev-parse', 'HEAD'), remotes = (git(repo, 'remote') ?? '').split('\n'), remote = remotes.includes('origin') ? 'origin' : remotes[0]
  const main = `${remote}/${(remote && mainBranches(repo, [remote])[0]) ?? 'main'}`
  const old = (rev) => !!rev && git(TOPPING_OUT, 'cat-file', '-t', rev) === 'commit' && !!git(TOPPING_OUT, 'diff', '--name-only', rev, head, '--', ...WORKS_BY)
  const has = receiptRevision(b.records), pushed = { why: `the project's update isn't on ${main} yet. Commit and push it, or merge its pull request, and run this again` }
  if (!old(has)) return !b.own && git(repo, 'diff', '--name-only', main, '--', 'foreman/INSTALL-RECEIPT.txt') ? pushed : {}        // the bot's guard lets only records go to main: its next push would be refused
  if (git(TOPPING_OUT, 'merge-base', '--is-ancestor', head, has) !== null) return { why: `this copy of Topping Out is older than the project's. Bring it up to date: git -C "${slash(TOPPING_OUT)}" pull --ff-only` }
  if (!b.own || old(receiptRevision(repo))) return { why: 'the project\'s own Topping Out comes first: type /f-setup in the project' }
  git(b.records, 'fetch', '-q', remote)
  return old(/^revision: (\w+)/m.exec(git(b.records, 'show', `${main}:./foreman/INSTALL-RECEIPT.txt`) ?? '')?.[1] ?? has) ? pushed : { from: main }
}
/** Merges main into the bot's own working copy; when that can't be done, the copy is left as it was, and this says why. */
function takeIn(dir, main) {
  const r = spawnSync('git', ['-C', dir, 'merge', '--ff', '--no-edit', main], { encoding: 'utf8', windowsHide: true })
  if (r.status === 0) return null
  git(dir, 'merge', '--abort')
  const said = `${r.stderr}\n${r.stdout}`.split('\n').map((l) => l.trim()).filter((l) => l && !/^Auto-merging/.test(l)).slice(0, 2).join(' ')
  return `${main} couldn't be merged into its working copy, ${slash(dir)}, which is as it was. Git said: ${said}`
}

export async function update({ repo, apply = false, root, say = console.log }) {
  if (!repo || !existsSync(repo)) throw new Refused('Say which project: --repo <its folder>.')
  const bots = botsOf(resolve(repo), root)
  if (!bots.length) say('No Orca bot on this computer is set up for this project.')
  let left = 0
  for (const b of bots) {
    const o = { bot: b.folder, records: b.records, root, say: () => {} }
    try {
      const stop = (why) => { if (why) throw new Refused(why) }
      stop(botWaits(b)); const { why, from } = before(b, resolve(repo)); stop(why)
      const { changes } = await install(o), all = [from && `${from} is merged into its working copy, for the project's update`, ...changes].filter(Boolean).join('; ')
      if (!all) { say(`${b.name} is up to date.`); continue }
      if (!apply) { say(`An update is ready for ${b.name}. What changes: ${all}. It keeps its chat and its work. Nothing was written: add --apply to do it.`); continue }
      if (from) stop(takeIn(b.records, from))
      const done = await install({ ...o, apply: true })
      say(`${b.name} is updated. What changed: ${all}. It keeps its chat and its work. If it stopped for this, type in its chat: go on`)
      if (done.left) { left++; say(`Still to do:\n${done.todo.map((l) => `  - ${l}`).join('\n')}`) }
      if (done.unapproved) say(`${done.unapproved} of its hooks for Codex changed. Codex skips those until its owner approves them, which changes their own Codex settings: node "${slash(join(REPO, 'setup', 'setup.mjs'))}" approve --bot "${b.name}" --apply`)
    } catch (e) { if (!(e instanceof Refused)) throw e; left++; say(`${b.name} can't be updated yet: ${e.message.replace(/\.$/, '')}.`) }
  }
  return { left }
}

// ---------- Codex's approval ----------

const CODEX = 'Codex skips a folder\'s hooks, without a word, until its owner has approved them in their own Codex settings.'
/** Which hooks in the bot's Codex file are the crew's, and how many there are. */
const codexHooks = (entries) => ({ ours: (command) => ours(command ?? ''), total: Object.values(entries.codex).flat().flatMap((e) => e.hooks).length })

export async function approve({ bot: name, apply = false, root, say = console.log }) {
  const { folder, bot, home, cfg, receipt } = homeFor(name, root)
  const { ours: mine, total } = codexHooks(await hookEntries(cfg.records, home))
  if (!existsSync(hookFile(folder, 'codex'))) throw new Refused(`${bot.name} has no hooks for Codex yet: run \`setup.mjs install\` again first.`)
  const now = await approved(folder, mine, total)
  if (!now) throw new Refused('No codex program was found on this computer.')
  if (now.ok) {
    // approved in Codex itself: nothing of that is the crew's to take back
    if (apply && (!receipt.codex || receipt.codex.waiting)) writeJson(join(home, 'receipt.json'), { ...receipt, codex: { folder: null, hooks: [], ...receipt.codex, waiting: 0 } })
    say(`Codex already runs ${bot.name}'s ${total} hooks.`); return { approved: false }
  }
  say(`${CODEX} ${apply ? 'Approving' : 'This would approve'} ${now.waiting} of ${bot.name}'s ${total} hooks (its guard, its message hook, and Topping Out's own), and its folder ${slash(folder)} as one Codex may trust.`)
  if (!apply) { say('Nothing was approved. Add --apply to do it.'); return { approved: false } }
  const added = await approveIn(folder, mine, total)
  // what was approved before is kept in the list, so that remove takes all of it back
  writeJson(join(home, 'receipt.json'), { ...receipt, codex: { folder: added.folder ?? receipt.codex?.folder ?? null, hooks: [...new Set([...(receipt.codex?.hooks ?? []), ...added.hooks])], waiting: added.waiting } })
  if (added.waiting) throw new Refused(`Codex still skips ${added.waiting} of ${bot.name}'s ${total} hooks: turned off in its settings, it seems. Turn them on with /hooks in Codex, in the folder ${slash(folder)}.`)
  say(`Approved. ${bot.name}'s chat can be switched to Codex now.`)
  return { approved: true }
}

// ---------- the timer ----------

function homeFor(name, root) {
  const { folder, bot } = findBot(name, root)
  const home = join(folder, 'crew')
  if (!existsSync(join(home, 'crew.json'))) throw new Refused(`${bot.name} isn't set up yet: run \`setup.mjs install\` first.`)
  return { folder, bot, home, cfg: loadConfig(home), receipt: readJson(join(home, 'receipt.json'), {}) }
}
/** Whether the open commission is bound to one of this bot's chats, and which. */
export function binding(cfg) {
  const a = readJson(pathsOf(cfg).active)
  const s = a && readState(cfg.home, a.session)
  return { active: a, state: s, ok: !!s?.chat }
}
/** The Orca command that makes the timer. It wakes the bot's Home chat, whichever that is, so one does for every commission. */
export function timerArgs(cfg, zone = Intl.DateTimeFormat().resolvedOptions().timeZone) {
  const q = (p) => `"${WIN ? p.replace(/\//g, '\\') : p}"`
  return ['automations', 'create', '--name', `${cfg.bot} wake`, '--bot', cfg.bot, '--trigger', '*/10 * * * *', '--timezone', zone, '--runs-in', 'chat',
    '--precheck', `${q(process.execPath)} ${q(join(cfg.home, 'engine', 'should-wake.mjs'))}`, '--precheck-timeout', '120',
    '--prompt', `[wake] Read ${slash(join(cfg.home, 'WAKE.md'))} and do what it says. This message grants nothing.`, '--json']
}
const orca = (cfg, args) => { if (!cfg.orca) throw new Refused(`No \`${orcaName()}\` command was found. Switch it on in Orca's settings (search them for "Orca CLI"), then run install again from a new terminal.`); return runOrca(cfg, args) }
const said = (r) => (reason(r)?.replace(/\.$/, '') || r.stderr || r.stdout || String(r.error || 'no answer')).trim().slice(0, 400)
const isGone = (r) => /not.?found|no such/i.test(`${r.stderr}${r.stdout}`)
/** The first value under this name anywhere in Orca's JSON answer. */
function find(v, name) {
  if (!v || typeof v !== 'object') return undefined
  if (!Array.isArray(v) && Object.hasOwn(v, name)) return v[name]
  for (const x of Object.values(v)) { const hit = find(x, name); if (hit !== undefined) return hit }
  return undefined
}
const answer = (r) => { try { return JSON.parse(r.stdout) } catch { return null } }

/** Makes the bot's one timer, or leaves the one it has. Refused says what is wrong with it. */
function makeTimer(cfg) {
  const file = join(cfg.home, 'receipt.json'), had = readJson(file, {}).automation, note = (automation) => writeJson(file, { ...readJson(file, {}), automation })
  if (had) {
    const now = orca(cfg, ['automations', 'show', had.id, '--json']), gone = now.status !== 0 && isGone(now)
    if (now.status !== 0 && !gone) throw new Refused(`Orca didn't say whether the timer ${had.id} is still there: ${said(now)}.`)
    // one of an earlier version is for a single chat: right as long as the commission is bound to that one
    if (!gone && !strays(cfg, had)) {
      if (find(find(answer(now), 'automation'), 'enabled') === false) throw new Refused('The timer is switched off in Orca: switch it on there.')
      return
    }
    const r = gone ? null : orca(cfg, ['automations', 'remove', had.id, '--json'])
    if (r && r.status !== 0) throw new Refused(`Orca didn't remove the old timer: ${said(r)}.`)
    note(null)
  }
  const args = timerArgs(cfg), check = args[args.indexOf('--precheck') + 1]
  // the check has to work the way Orca runs it: from a shell, with a chat's id
  const tried = spawnSync(`${check} --dry`, { shell: true, encoding: 'utf8', timeout: 60000, windowsHide: true, env: { ...process.env, ORCA_AGENT_SESSION_ID: binding(cfg).state?.chat ?? 'none yet' } })
  if (![0, 3].includes(tried.status)) throw new Refused(`The wake check doesn't run: ${said(tried)}.`)
  const r = orca(cfg, args), id = find(find(answer(r), 'automation'), 'id')
  if (r.status !== 0 || !id) throw new Refused(`Orca didn't make the timer: ${said(r)}. Look at \`${orcaName()} automations list\` first, so there is never a second one.`)
  note({ id, made: nowIso() })
  // a timer whose check was mangled on the way in would never wake, or always would: read it back
  const kept = find(find(answer(orca(cfg, ['automations', 'show', id, '--json'])), 'precheck'), 'command')
  if (kept === check) return
  const gone = orca(cfg, ['automations', 'remove', id, '--json']).status === 0
  if (gone) note(null)
  throw new Refused(`Orca kept another check command than the one asked for, so the timer was ${gone ? 'removed again' : `left in place and must be removed by hand (${id})`}. Asked: ${check}. Kept: ${kept ?? 'none'}.`)
}
/** Whether a timer made for a single chat points at another than the commission's. */
const strays = (cfg, { chat }) => !!chat && binding(cfg).state?.chat !== chat

// ---------- status, hold, resume, remove ----------

export async function status({ bot: name, root, say = console.log }) {
  const { folder, bot, home, cfg, receipt } = homeFor(name, root)
  const line = (k, v) => say(`${`${k}:`.padEnd(13)}${v}`)
  const changed = ENGINE.filter((f) => { try { return hash(readFileSync(join(home, 'engine', f))) !== receipt.engine?.[f] } catch { return true } })
  const newer = ENGINE.filter((f) => hash(readFileSync(join(REPO, 'engine', f))) !== receipt.engine?.[f])
  const entries = await hookEntries(cfg.records, home)
  const lost = Object.keys(FILES).flatMap((tool) => {
    const now = readJson(hookFile(folder, tool), {}), hooks = (tool === 'agy' ? now[GROUP] : now.hooks) || {}
    const there = (ev, e) => (hooks[ev] || []).some((x) => JSON.stringify(x) === JSON.stringify(e))
    return Object.entries(entries[tool]).filter(([ev, list]) => list.some((e) => !there(ev, e))).map(([ev]) => `${ev} (${TOOLS[tool].name})`)
  })
  const { ours: mine, total } = codexHooks(entries); let codex; try { codex = await approved(folder, mine, total) } catch (e) { codex = { why: e.message } }
  const on = toolOf(cfg.agent), unready = codex?.ok ? null : !codex ? 'it isn\'t on this computer' : codex.why ?? 'its hooks wait for your approval (`setup.mjs approve`)'
  const links = wantedLinks(cfg.records, folder).filter((l) => !linkAt(l.at))
  const b = binding(cfg)
  const last = readJson(join(home, 'log', 'last-check.json'))
  const problems = [...(changed.length ? [`changed since the install: ${changed.join(', ')}`] : []), ...(lost.length ? [`hooks missing or changed: ${lost.join(', ')}`] : []), ...(links.length ? [`${links.length} of the project's skills or inspectors aren't linked: run install again`] : []), ...(on === 'codex' && unready ? [`Codex runs without the guard now: ${unready}`] : [])]
  line('bot', `${bot.name} (${slash(folder)})`)
  line('project', `${cfg.project} (${cfg.records})`)
  line('installed', `${receipt.installed || 'unknown'}, from commit ${receipt.crew_commit || 'unknown'}${newer.length ? '; this checkout is newer: type /f-setup in the project, between two jobs' : ''}`)
  line('files', problems.length ? problems.join('; ') : 'as installed')
  line('rules', rulesOf(cfg)?.names.join(', ') ?? 'the project has none (no AGENTS.md or CLAUDE.md)')
  line('runs on', `${TOOLS[on]?.name ?? cfg.agent ?? 'unknown'}, and can be switched to ${Object.keys(TOOLS).filter((t) => t !== on && (t !== 'codex' || !unready)).map((t) => TOOLS[t].name).join(' and ')}${unready && on !== 'codex' ? `. Not to Codex (GPT) yet: ${unready}` : ''}`)
  line('commission', !b.active ? 'none bound' : b.ok ? `${b.active.slug}, bound to this bot's chat ${b.state.chat}` : `${b.active.slug}, bound to another session (${b.active.tool} ${b.active.session})`)
  const next = nextUp(cfg); if (next) line('next', `${next.slug} is drafted to come after ${next.after}, and waits for your go`)
  if (b.active) {
    line('merging', mergingReads(cfg, b.active.slug))
    let open; try { const c = openRecord(cfg, b.active.slug); open = [...c.waiting, ...c.lost.map((w) => ({ ...w, lost: true }))].map((w) => `${w.id} (${w.kind}${w.pr ? ` PR #${w.pr.number}` : ''}${w.lost ? ', gone from the record without an answer' : ''})`).join(', ') } catch (e) { open = e.message }
    line('for you', open || 'nothing waits')
  }
  line('timer', receipt.automation ? `${receipt.automation.id}${strays(cfg, receipt.automation) ? ', but it points at another chat: run install again' : ''}` : 'not made: run install again')
  line('hold', existsSync(join(home, 'HOLD')) ? `on: ${readFileSync(join(home, 'HOLD'), 'utf8').trim() || 'no reason given'}` : 'off')
  const old = receipt.automation && Date.now() - Date.parse(last?.at ?? receipt.automation.made) > 30 * 60000
  line('last check', `${last ? `${last.at}: ${last.outcome}: ${last.why}` : 'never'}${old ? '. That is over 30 minutes ago: is Orca open, and does its run list show an error?' : ''}`)
  const wakes = readLines(join(home, 'log', 'wakes.jsonl')).filter((e) => e.event === 'wake')
  line('wakes', wakes.length ? `${wakes.length}, last ${wakes.at(-1).at}: ${wakes.at(-1).why}` : 'none yet')
  const refused = readLines(join(home, 'log', 'guard.jsonl')).filter((e) => e.deny)
  line('refused', refused.length ? `${refused.length}, last ${refused.at(-1).at}: ${refused.at(-1).deny}` : 'nothing yet')
  return { ok: !problems.length, problems, bound: b.ok }
}

export function hold({ bot: name, why = '', root, say = console.log }) {
  const { home, bot } = homeFor(name, root)
  writeFileSync(join(home, 'HOLD'), `${why || 'by the owner'} (${nowIso()})\n`)
  say(`On hold: nothing wakes ${bot.name}. A turn already running carries on; press Stop in its chat to end it.`)
}
export function resume({ bot: name, root, say = console.log }) {
  const { home, bot } = homeFor(name, root)
  rmSync(join(home, 'HOLD'), { force: true })
  say(`Off hold: the timer may wake ${bot.name} again.`)
}

export async function remove({ bot: name, apply = false, root, say = console.log }) {
  const { folder, bot, home, cfg, receipt } = homeFor(name, root)
  const verb = apply ? '' : 'would '
  const soulFile = join(folder, 'SOUL.md')
  const soulIsOurs = existsSync(soulFile) && hash(readFileSync(soulFile, 'utf8')) === receipt.soul
  const kept = befores(home), back = soulIsOurs ? kept.shift() : undefined               // the first is the one from before the crew
  say(`${bot.name}: ${verb}remove ${receipt.automation ? `the timer ${receipt.automation.id}, ` : ''}its hooks${receipt.codex ? ' and Codex\'s approval of them' : ''}, ${(receipt.links || []).length} links and its crew folder with the logs`)
  say(`  SOUL.md: ${!soulIsOurs ? 'changed since the install, so it stays as it is' : back ? `the one from before ${apply ? 'is put back' : 'would be put back'}` : `${apply ? 'removed' : 'would be removed'} (Orca writes a fresh one)`}`)
  if (kept.length) say(`  ${kept.length} other text${kept.length === 1 ? '' : 's'} of yours that the setup had put away ${apply ? 'is' : 'would be'} kept beside it, as SOUL.before*.md`)
  if (!apply) { say('Nothing was removed. Add --apply to do it.'); return { removed: false } }
  if (receipt.automation) {
    const r = orca(cfg, ['automations', 'remove', receipt.automation.id, '--json'])
    if (r.status !== 0 && !isGone(r)) throw new Refused(`Orca didn't remove the timer (${said(r)}), so nothing was removed. Open Orca and try again.`)
  }
  if (receipt.codex) {
    let gone; try { gone = await takeBack(receipt.codex) } catch {}
    say(gone ? '  Codex: the approval is taken back' : '  Codex: its approval of these hooks couldn\'t be taken back. It names files that are gone now, so it does nothing')
  }
  for (const tool of Object.keys(FILES)) {
    const file = hookFile(folder, tool), now = readJson(file)
    if (!now) continue
    const next = withEntries(tool, now, null)
    if (Object.keys(next).length) writeJson(file, next); else rmSync(file, { force: true })
    try { rmdirSync(dirname(file)) } catch {}                                             // only when nothing else is in it
  }
  for (const p of receipt.links || []) dropLink(p)
  if (!otherRules({ home })) { rmSync(join(folder, ...COPY), { force: true }); try { rmdirSync(dirname(join(folder, ...COPY))) } catch {} }
  if (back) copyFileSync(join(home, back), soulFile); else if (soulIsOurs) rmSync(soulFile, { force: true })
  for (const f of kept) copyFileSync(join(home, f), freeName(folder))
  rmSync(home, { recursive: true, force: true })
  say('Removed. The bot itself is still in Orca: delete it there if you no longer want it.')
  return { removed: true }
}

// ---------- command line ----------

async function main(argv) {
  const opt = (k) => { const n = argv.indexOf(k); return n >= 0 ? argv[n + 1] : undefined }
  const list = (k) => opt(k)?.split(',').map((s) => s.trim()).filter(Boolean)
  const o = { bot: opt('--bot'), records: opt('--records'), repo: opt('--repo'), project: opt('--project'), main: list('--main'), recordsDirs: list('--records-dirs'), repos: list('--repos'), why: opt('--why'), apply: argv.includes('--apply') }
  const run = { install, update, approve, status, hold, resume, remove }[argv[0]]
  if (!run) { console.error('usage: setup.mjs install --records <project folder> | update --repo <project folder> | approve | status | hold | resume | remove   [--bot <name>] [--apply]'); return 2 }
  try { const r = await run(o); return (argv[0] === 'status' && r && !r.ok) || r?.left ? 1 : 0 } catch (e) {
    if (e instanceof Refused) { console.error(`setup: ${e.message}`); return 2 }
    throw e
  }
}
// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)) } catch { return false } })()
if (isMain) process.exitCode = await main(process.argv.slice(2))
