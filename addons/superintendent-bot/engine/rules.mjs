// The rules a project gives whoever works in it, for a chat that runs outside its folder. A normal session has them in
// front of it all the time, after a compaction too, because its program loads the rule files of the folder it runs in.
// The bot runs in a folder of its own. So Claude gets a copy there, which it loads the same way, and for the other two
// the hook says them (engine/hook.mjs).
import { readFileSync, readdirSync, realpathSync, rmSync, statSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { homedir } from 'node:os'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'
import { low, slash, writeText } from './crew.mjs'

export const COPY = ['.claude', 'rules', 'project-rules.md']                                // in the bot's folder
const TOP = ['CLAUDE.md', '.claude/CLAUDE.md', 'AGENTS.md', 'CLAUDE.local.md']
const CODE = /(```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]*`)/                        // where an @ brings nothing in
const DEEP = 4                                                                              // how far one file brings in another, as in Claude Code

/** The files with the project's rules, each once: { files: [{ name, text }], some: [{ name, paths }] }, the second for those
 *  that hold for some paths only. What a file brings in with @ follows it; from outside the project it is only named. */
export function ruleFiles(records) {
  const root = realpathSync.native(records), files = [], some = [], seen = new Set()
  const own = (p) => { const r = relative(root, p); return !!r && !/^\.\.([\\/]|$)/.test(r) && !isAbsolute(r) }
  const add = (path, depth = 0) => {
    let at, text; try { at = realpathSync.native(path); text = statSync(at).isFile() ? readFileSync(at, 'utf8').replace(/^\uFEFF/, '') : null } catch { return }
    if (text === null || seen.has(low(at))) return
    seen.add(low(at))
    const name = own(at) ? slash(relative(root, at)) : slash(at), head = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(text)
    const paths = /^\.claude\/rules\//.test(name) && /^paths:[ \t]*((?:.*)(?:\r?\n[ \t]*-.*)*)/m.exec(head?.[1] ?? '')?.[1]
    if (paths) return void some.push({ name, paths: paths.split(/\r?\n/).map((l) => l.replace(/^\s*-\s*/, '').replace(/["'[\]]/g, '').trim()).filter(Boolean).join(', ') })
    if (head && /^\.claude\/rules\//.test(name)) text = text.slice(head[0].length)
    const brought = []
    text = text.split(CODE).map((part, k) => (k % 2 ? part : part.replace(/(^|\s)@((?:\\ |\S)+)/g, (all, gap, word) => {
      const as = word.replace(/[.,;:!?)\]]+$/, ''), said = as.replaceAll('\\ ', ' '); let to
      try { to = realpathSync.native(/^~[\\/]/.test(said) ? join(homedir(), said.slice(2)) : resolve(dirname(at), said)); if (!statSync(to).isFile()) return all } catch { return all }
      if (own(to) && depth < DEEP) brought.push(to)
      return `${gap}\`${said}\`${word.slice(as.length)}`                                  // no @ is left that the program would look up from the copy's own place
    }))).join('').trim()
    if (text.replace(/`[^`\n]+`/g, '').trim()) files.push({ name, text })                   // a file that only brings in others says nothing itself
    for (const b of brought) add(b, depth + 1)
  }
  for (const f of TOP) add(join(root, f))
  let more = []; try { more = readdirSync(join(root, '.claude', 'rules'), { recursive: true }) } catch {}
  for (const f of more.filter((x) => /\.md$/i.test(x)).sort()) add(join(root, '.claude', 'rules', f))
  return { files, some }
}

/** The project's rules: { text, names, mark }, one text that says which file each part is from, those files, and a mark
 *  that changes with them. Null when it has none. */
export function rulesOf(cfg) {
  let all; try { all = ruleFiles(cfg.records) } catch { return null }
  if (!all.files.length && !all.some.length) return null
  const text = [`# The rules of ${cfg.project}`, '',
    `Every session that works in ${slash(cfg.records)} has these in front of it, and they bind you as they bind it. Paths in them are relative to that folder. This copy keeps itself up to date: a rule is changed in the project, never here.`,
    ...all.files.flatMap(({ name, text }) => ['', `===== ${name} =====`, '', text]),
    ...(all.some.length ? ['', 'These hold for some files only. Read one before you plan, change or review such a file:', ...all.some.map((s) => `- ${s.name}: ${s.paths}`)] : [])].join('\n') + '\n'
  return { text, names: [...all.files, ...all.some].map((f) => f.name), mark: createHash('sha256').update(text).digest('hex').slice(0, 12) }
}

/** Brings Claude's copy in the bot's folder up to date. True when it said something else until now. */
export function freshen(cfg, rules = rulesOf(cfg)) {
  const file = join(cfg.home, '..', ...COPY), text = rules?.text ?? null
  let now = null; try { now = readFileSync(file, 'utf8') } catch {}
  if (now === text) return false
  if (text !== null) writeText(file, text)
  else { try { if (!statSync(cfg.records).isDirectory()) return false } catch { return false } rmSync(file, { force: true }) }      // a project that can't be reached keeps its rules
  return true
}

/** A long text in pieces that end with a line, for a program that takes only so much at a time. */
export function pieces(text, size = 9000) {
  const out = ['']
  for (const line of text.split(/(?<=\n)/)) {
    if (out.at(-1) && out.at(-1).length + line.length > size) out.push('')
    out[out.length - 1] += line
  }
  return out
}
