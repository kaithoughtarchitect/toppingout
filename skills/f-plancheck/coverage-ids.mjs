#!/usr/bin/env node
// Does every numbered point of a blueprint's sources have its row in the blueprint's "## Coverage" table?
//   node coverage-ids.mjs <blueprint.md>
//   node coverage-ids.mjs --self-test
// It reads the Markdown files linked on the table's "Sources:" line or list. An id counts where a source defines it: at the
// start of a table row, a list item or a heading (D3, Q1, R12, PCD-04). A mention inside a sentence doesn't.
// It also reports a row with an empty last column, and a D, T or VP id there that the rest of the plan doesn't have.
// Points without an id, and sources that aren't Markdown, are left to the reader, and it says so.
// Exit: 0 = nothing missing, 1 = findings, 3 = usage or read error.
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, join, resolve } from 'node:path'

const ID = '[A-Z]{1,6}-?\\d{1,3}[a-z]?'
const lines = (text) => text.replace(/<!--[\s\S]*?-->/g, '').split(/\r?\n/)
const ids = (text) => text.match(new RegExp(`(?<![A-Za-z0-9-])${ID}(?![A-Za-z0-9-])`, 'g')) ?? []
const cells = (line) => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map((c) => c.trim())
const isRow = (line) => /^\s*\|/.test(line) && !/^[\s|:-]+$/.test(line)

/** The ids a source defines, in order. */
export function defined(text) {
  const at = new RegExp(`^\\s*(?:\\||[-*+]\\s|\\d+[.)]\\s|#{1,6}\\s)\\s*(?:\\[[ x]\\]\\s*)?[*_\`\\[]*(${ID})(?![A-Za-z0-9-])`)
  return [...new Set(lines(text).map((l) => at.exec(l)?.[1]).filter(Boolean))]
}

export function check(path) {
  const all = lines(readFileSync(path, 'utf8')), from = all.findIndex((l) => /^## (?:\d+\.? *)?Coverage\b/i.test(l)), findings = [], notes = []
  if (from < 0) return { findings: ['the blueprint has no "## Coverage" section'], notes }
  const after = all.findIndex((l, i) => i > from && /^## /.test(l)), to = after < 0 ? all.length : after
  const part = all.slice(from + 1, to), plan = new Set(ids([...all.slice(0, from), ...all.slice(to)].join('\n')))
  const first = part.findIndex(isRow)
  if (first < 0) {
    const why = /Coverage:\**\s*not needed,\s*(\S.*)/i.exec(part.join('\n'))
    return why ? { findings, notes: [`not needed: ${why[1]} (the reader judges the reason)`] } : { findings: ['the Coverage section has no table and no "not needed" line'], notes }
  }
  const rows = part.slice(first).filter(isRow).slice(1).map(cells)                              // the first row is the header
  for (const r of rows) {
    const last = r.length >= 3 ? r.at(-1) : ''
    if (!last) findings.push(`no last column: ${r[0]}`)
    else if (!/^\W*dropped\b/i.test(last)) for (const id of ids(last)) if (/^(?:D|T|VP)\d/.test(id) && !plan.has(id)) findings.push(`${r[0]}: the plan has no ${id}`)
  }
  const head = part.slice(0, first).join('\n'), links = [...head.matchAll(/\]\(<?([^)>]+)>?\)/g)].map((m) => m[1].trim())
  if (!links.length) findings.push('the Coverage section links no source')
  const where = new Map()                                                                       // id -> the sources that define it
  for (const file of new Set(links.map((l) => decodeURI(l.split('#')[0])).filter(Boolean))) {
    if (/^[a-z]+:\/\//i.test(file) || !/\.md$/i.test(file)) { notes.push(`read by hand: ${file}`); continue }
    const at = resolve(dirname(path), file)
    if (!existsSync(at)) { findings.push(`the source isn't there: ${file}`); continue }
    const its = defined(readFileSync(at, 'utf8'))
    notes.push(its.length ? `${basename(file)}: ${its.length} numbered points; the ones without a number are the reader's` : `read by hand, it has no numbered points: ${file}`)
    for (const id of its) where.set(id, [...(where.get(id) ?? []), basename(file)])
  }
  // Only the first two columns count: in the last one D3 is the plan's own. Two sources with a D3 each need a row of their own.
  for (const [id, files] of where) {
    const have = rows.filter((r) => ids(r.slice(0, 2).join(' ')).includes(id)).length
    if (have < files.length) findings.push(have ? `${id} is in ${files.join(' and ')}, and has ${have} row` : `no row for ${id} (${files.join(', ')})`)
  }
  return { findings, notes }
}

function selfTest() {
  const dir = mkdtempSync(join(tmpdir(), 'coverage-ids-')); let bad = 0
  const t = (name, files, want) => {
    for (const [f, text] of Object.entries(files)) { mkdirSync(dirname(join(dir, f)), { recursive: true }); writeFileSync(join(dir, f), text) }
    const got = check(join(dir, 'plans', 'b.md')).findings.join('; '), ok = got === want
    if (!ok) bad++
    console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : `\n  got:  ${got}\n  want: ${want}`}`)
  }
  const plan = (rows, src = '[survey](../ideas/s%20v.md#top), [drawing](../d.html)') => `# P\n\n| D1 | x |\n\n**T2.** VP3\n\n## 12. Coverage\n\nSources: ${src}\n\n| Settled point | Source | Where it went |\n|---|---|---|\n${rows}\n\n## Plan check findings\n`
  const survey = '# S\n\n| Decision | State |\n|---|---|\n| PCD-01 Calls | Locked |\n| **PCD-02** Order | Locked |\n\n- Q1: one\n\nAs ADR-9 and PCD-07 say.\n'
  const full = '| PCD-01 calls | survey | D1 |\n| order | survey PCD-02 | T2, VP3 |\n| Q1 | survey | dropped: "no", D9 |'
  t('every numbered point has its row', { 'ideas/s v.md': survey, 'plans/b.md': plan(full) }, '')
  t('a point without a row is named', { 'plans/b.md': plan(full.replace('PCD-02', '')) }, 'no row for PCD-02 (s v.md)')
  t('an id in the last column is no row for it', { 'plans/b.md': plan(full.replace('| Q1 |', '| one |').replace('T2, VP3', 'T2, Q1')) }, 'no row for Q1 (s v.md)')
  t('an empty last column', { 'plans/b.md': plan(full.replace('| D1 |', '| |')) }, 'no last column: PCD-01 calls')
  t('an id the plan doesn\'t have', { 'plans/b.md': plan(full.replace('VP3 |', 'VP4 |')) }, 'order: the plan has no VP4')
  t('two sources with the same id need two rows', { 'ideas/t.md': '- Q1. other\n', 'plans/b.md': plan(full, '[s](<../ideas/s v.md>) [t](../ideas/t.md)') }, 'Q1 is in s v.md and t.md, and has 1 row')
  t('a source that isn\'t there', { 'plans/b.md': plan(full, '[s](../ideas/s%20v.md), [x](../x.md)') }, "the source isn't there: ../x.md")
  t('no source linked', { 'plans/b.md': plan(full, 'the survey') }, 'the Coverage section links no source')
  t('no section', { 'plans/b.md': '# P\n' }, 'the blueprint has no "## Coverage" section')
  t('not needed, with its reason', { 'plans/b.md': '## Coverage\n\nCoverage: not needed, one small job\n' }, '')
  t('not needed, with no reason', { 'plans/b.md': '## Coverage\n\nCoverage: not needed\n' }, 'the Coverage section has no table and no "not needed" line')
  rmSync(dir, { recursive: true, force: true })
  console.log(bad ? `${bad} FAILED` : 'ALL PASS'); process.exitCode = bad ? 1 : 0
}

if (process.argv[2] === '--self-test') selfTest()
else if (process.argv.length !== 3) { console.error('usage: node coverage-ids.mjs <blueprint.md> | --self-test'); process.exitCode = 3 }
else try {
  const { findings, notes } = check(resolve(process.argv[2]))
  for (const n of notes) console.log(`note: ${n}`)
  for (const f of findings) console.log(`FINDING ${f}`)
  console.log(findings.length ? `COVERAGE: ${findings.length} findings` : 'COVERAGE: ok')
  process.exitCode = findings.length ? 1 : 0
} catch (e) { console.error(`coverage-ids: ${e.message}`); process.exitCode = 3 }
