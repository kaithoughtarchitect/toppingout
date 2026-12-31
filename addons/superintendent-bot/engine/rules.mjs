// The rules a project gives whoever works in it, for a chat that runs outside its folder. A normal session has them in
// front of it all the time, after a compaction too, because its program loads the rule files of the folder it runs in.
// The bot runs in a folder of its own. So Claude gets a copy there, which it loads the same way, and for the other two
// the hook says them (engine/hook.mjs).
import { lstatSync, readFileSync, readdirSync, realpathSync, rmSync, statSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { homedir } from 'node:os'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'
import { low, pause, real, slash, writeText } from './crew.mjs'

export const COPY = ['.claude', 'rules', 'project-rules.md']                                // in the bot's folder
const LOCAL = 'CLAUDE.local.md'                                                             // written for Claude alone, and never told to the other two
const TOP = ['CLAUDE.md', '.claude/CLAUDE.md', 'AGENTS.md', LOCAL]
const CODE = /(```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]*`)/                        // where an @ brings nothing in
const DEEP = 4                                                                              // how far one file brings in another, as in Claude Code
const GONE = /^(ENOENT|ENOTDIR|ELOOP)$/                                                    // a file that isn't there, and no other fault
const ROOM = 400000                                                                         // characters in all: a session pays for them, and a hook has seconds
const NAMED = 40                                                                            // folders with rules of their own that are listed

/** What is in a file: null when it isn't there. Any other fault is thrown, since a file that can't be read now still holds.
 *  One that is empty may be half written, so it is looked at once more. */
export function textIn(path, wait = () => pause(120)) {
  const now = () => { try { return statSync(path).isFile() ? readFileSync(path, 'utf8').replace(/^\uFEFF/, '') : null } catch (e) { if (GONE.test(e.code)) return null; throw e } }
  const text = now()
  if (text !== '') return text
  wait()
  return now()
}

/** The files with the project's rules, each once: { files: [{ name, text }], some: [{ name, paths }], apart: [name] }. `some`
 *  hold for some paths only. `apart` are named and never copied: what is outside the project, by a link as well, and what
 *  is too long. What a file brings in with @ follows it. */
export function ruleFiles(records, tool = 'claude', run = spawnSync) {
  const root = realpathSync.native(records), files = [], some = [], apart = new Set(), seen = new Map()
  const own = (p) => { const r = relative(root, p); return !!r && !/^\.\.([\\/]|$)/.test(r) && !isAbsolute(r) }
  const at = (path, sure) => { try { return realpathSync.native(path) } catch (e) { if (sure && !GONE.test(e.code)) throw e; return null } }
  let room = ROOM
  const one = (path, depth) => {
    const file = at(path, true), known = file && seen.get(low(file))
    if (!file || known <= depth) return []
    seen.set(low(file), depth)
    if (!own(file)) { if (statSync(file).isFile()) apart.add(slash(file)); return [] }
    if (statSync(file).size > 4 * ROOM) { apart.add(slash(relative(root, file))); return [] }           // not even read
    let text = textIn(file)
    if (text === null) return []
    const name = slash(relative(root, file)), rule = /^\.claude\/rules\//.test(name), head = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(text)
    const paths = rule && /^paths:[ \t]*((?:.*)(?:\r?\n[ \t]*-.*)*)/m.exec(head?.[1] ?? '')?.[1]
    if (paths) { if (known === undefined) some.push({ name, paths: paths.split(/\r?\n/).map((l) => l.replace(/^\s*-\s*/, '').replace(/["'[\]]/g, '').trim()).filter(Boolean).join(', ') }); return [] }
    if (known === undefined && text.length > room) { apart.add(name); return [] }
    if (head && rule) text = text.slice(head[0].length)
    const brought = [], links = []
    text = text.split(CODE).map((part, k) => (k % 2 ? part : part.replace(/(^|\s)@((?:\\ |\S)+)/g, (all, gap, word) => {
      const as = word.replace(/[.,;:!?)\]]+$/, ''), said = as.replaceAll('\\ ', ' '), to = at(/^~[\\/]/.test(said) ? join(homedir(), said.slice(2)) : resolve(dirname(file), said))
      if (!to || !statSync(to).isFile()) return all
      if (depth < DEEP) brought.push(to)
      links.push(`\`${said}\``)
      return `${gap}${links.at(-1)}${word.slice(as.length)}`                              // no @ is left that the program would look up from the copy's own place
    }))).join('').trim()
    if (known === undefined) { room -= text.length; if (links.reduce((t, l) => t.replace(l, ''), text).trim()) files.push({ name, text }) }      // a file that only brings in others says nothing itself
    return brought
  }
  // the nearest first: a file that is reached by a short way and a long one brings in what the short one allows
  const add = (path) => { for (let next = [path], depth = 0; next.length; depth++) next = next.flatMap((p) => one(p, depth)) }
  for (const f of TOP) if (f !== LOCAL || tool === 'claude') add(join(root, f))
  let more = []; try { more = readdirSync(join(root, '.claude', 'rules'), { recursive: true }) } catch (e) { if (!GONE.test(e.code)) throw e }
  for (const f of more.filter((x) => /\.md$/i.test(x)).sort()) add(join(root, '.claude', 'rules', f))
  // a folder's own rules: Claude Code loads them when it reads there, though only below the folder it runs in
  const listed = run('git', ['-C', root, 'ls-files', '-z', '--', ':(glob)**/CLAUDE.md', ':(glob)**/AGENTS.md'], { encoding: 'utf8', timeout: 4000, windowsHide: true })
  if (listed.error?.code === 'ETIMEDOUT') some.push({ name: 'the CLAUDE.md and AGENTS.md in its folders', paths: 'git didn\'t list them in time, so look for one in the folder you work in' })
  const inner = (listed.stdout || '').split('\0').filter((f) => f.includes('/') && !seen.has(low(at(join(root, f)) ?? '')))
  for (const f of inner.slice(0, NAMED)) some.push({ name: f, paths: `what is under ${dirname(f)}/` })
  if (inner.length > NAMED) some.push({ name: `${inner.length - NAMED} more`, paths: 'git ls-files "*CLAUDE.md" "*AGENTS.md"' })
  return { files, some, apart: [...apart] }
}

/** The project's rules: { text, names, mark }, one text that says which file each part is from, those files, and a mark
 *  that changes with them. Null when it has none, and undefined when that can't be told now. */
export function rulesOf(cfg, tool = 'claude') {
  let all; try { all = ruleFiles(cfg.records, tool) } catch { return undefined }
  if (![all.files, all.some, all.apart].some((x) => x.length)) return null
  const text = [`# The rules of ${cfg.project}`, '',
    `Every session that works in ${slash(cfg.records)} has these in front of it, and they bind you as they bind it. Paths in them are relative to that folder. This copy keeps itself up to date: a rule is changed in the project, never here.`,
    ...(all.apart.length ? ['', 'These belong to them too, and aren\'t copied here, since they are outside the project or too long. Read them where they are before you begin:', ...all.apart.map((f) => `- ${f}`)] : []),
    ...all.files.flatMap(({ name, text }) => ['', `===== ${name} =====`, '', text]),
    ...(all.some.length ? ['', 'These hold for some files only. Read one before you plan, change or review such a file:', ...all.some.map((s) => `- ${s.name}: ${s.paths}`)] : [])].join('\n') + '\n'
  return { text, names: [...all.files.map((f) => f.name), ...all.apart, ...all.some.map((f) => f.name)], mark: createHash('sha256').update(text).digest('hex').slice(0, 12) }
}

/** Whether what stands where Claude's copy goes is somebody else's: a file of the owner's, or a folder that a link takes out
 *  of the bot's own. Then nothing is written there, and nothing removed. */
export function theirs(cfg) {
  const folder = resolve(cfg.home, '..'), file = join(folder, ...COPY)
  if (low(real(file)) !== low(join(realpathSync.native(folder), ...COPY))) return true
  try { if (lstatSync(file).isSymbolicLink()) return true } catch {}
  try { return !/^# The rules of [^\n]*\n\nEvery session that works in /.test(readFileSync(file, 'utf8')) } catch (e) { return e.code !== 'ENOENT' }
}

/** Brings Claude's copy in the bot's folder up to date. True when it said something else until now, or can't be kept there. */
export function freshen(cfg, rules = rulesOf(cfg)) {
  const file = join(cfg.home, '..', ...COPY), text = rules?.text ?? null
  if (rules === undefined) return false                                                     // the last good copy stays
  if (theirs(cfg)) return text !== null
  let now = null; try { now = readFileSync(file, 'utf8') } catch {}
  if (now === text) return false
  if (text !== null) writeText(file, text)
  else rmSync(file, { force: true })
  return true
}

/** A long text in pieces that end with a line where they can, for a program that takes only so much at a time. */
export function pieces(text, size = 9000) {
  const out = ['']
  for (const line of text.split(/(?<=\n)/).flatMap((l) => (l.length > size ? l.match(new RegExp(`[^]{1,${size}}`, 'g')) : [l]))) {
    if (out.at(-1) && out.at(-1).length + line.length > size) out.push('')
    out[out.length - 1] += line
  }
  return out
}
