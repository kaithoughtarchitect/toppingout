// A project's own rules stay in front of the bot, as in a session that runs in the project (engine/rules.mjs).
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { COPY, freshen, pieces, ruleFiles, rulesOf } from '../engine/rules.mjs'
import { project, script, slash } from './helpers.mjs'

const p = project()
after(() => p.done())
const copy = join(p.bot, ...COPY), cfg = p.configure(), has = () => (existsSync(copy) ? readFileSync(copy, 'utf8') : null)
const names = () => ruleFiles(p.records).files.map((f) => f.name), text = (n) => ruleFiles(p.records).files.find((f) => f.name === n)?.text
const clear = () => { for (const f of ['AGENTS.md', 'CLAUDE.md', 'CLAUDE.local.md', 'docs', '.claude/rules', '.claude/CLAUDE.md']) rmSync(join(p.records, f), { recursive: true, force: true }) }
const run = (tool, args, input) => { const r = script('engine/hook.mjs', [...args, '--tool', tool, '--home', p.home], { input }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out }
const known = (s) => p.json(join(p.home, 'state', `${s}.json`))
const AGAIN = /You don't have your project's rules in front of you as they are now\. Read them before you go on, in [^\n]*: AGENTS\.md\./

test('the files a session in the project has in front of it, each once, with what they bring in', () => {
  p.put('CLAUDE.md', '@AGENTS.md\n'); p.put('AGENTS.md', '\uFEFF# Rules\n\nSee @docs/style.md, and `@docs/no.md`.\n```\n@docs/no.md\n```\nMail a@docs/no.md, @types/node and @docs.\n'); p.put('docs/style.md', 'Short. @more.md\n'); p.put('docs/more.md', 'More: @style.md'); p.put('docs/no.md', 'NO')
  assert.deepEqual(names(), ['AGENTS.md', 'docs/style.md', 'docs/more.md'], 'a file that only brings in another says nothing itself, and a circle ends')
  assert.equal(text('AGENTS.md'), '# Rules\n\nSee `docs/style.md`, and `@docs/no.md`.\n```\n@docs/no.md\n```\nMail a@docs/no.md, @types/node and @docs.'); assert.equal(text('docs/style.md'), 'Short. `more.md`')
  p.put('CLAUDE.md', 'For Claude.\n'); p.put('CLAUDE.local.md', 'Mine.\n'); p.put('.claude/rules/b/two.md', '---\ndescription: x\n---\nTwo.\n'); p.put('.claude/rules/one.md', 'One.\n'); p.put('.claude/rules/not.txt', 'x')
  assert.deepEqual(names(), ['CLAUDE.md', 'AGENTS.md', 'docs/style.md', 'docs/more.md', 'CLAUDE.local.md', '.claude/rules/b/two.md', '.claude/rules/one.md']); assert.equal(text('.claude/rules/b/two.md'), 'Two.')
  // six in a row: four are brought in, as deep as Claude Code goes
  clear(); p.put('AGENTS.md', 'top @docs/1.md'); for (let k = 1; k < 7; k++) p.put(`docs/${k}.md`, `file ${k} @${k + 1}.md`); assert.deepEqual(names(), ['AGENTS.md', 'docs/1.md', 'docs/2.md', 'docs/3.md', 'docs/4.md']); clear()
})
test('a file outside the project is named, and never copied', () => {
  const theirs = slash(join(p.top, 'secret.md')); writeFileSync(theirs, 'THEIRS'); p.put('docs/two words.md', 'Two words.')
  p.put('AGENTS.md', `See @../secret.md, @${theirs.replaceAll(' ', '\\ ')} and @docs/two\\ words.md.`)
  assert.deepEqual(names(), ['AGENTS.md', 'docs/two words.md']); assert.equal(text('AGENTS.md'), `See \`../secret.md\`, \`${theirs}\` and \`docs/two words.md\`.`); assert.doesNotMatch(rulesOf(cfg).text, /THEIRS/); clear()
})
test('rules for some files only are named with those files', () => {
  p.put('.claude/rules/api.md', '---\npaths:\n  - "src/api/**"\n  - src/x.ts\n---\nONLY THERE\n'); p.put('.claude/rules/py.md', '---\nname: py\npaths: ["*.py"]\n---\nONLY THERE\n')
  const { text: all, names: from } = rulesOf(cfg); assert.deepEqual(from, ['.claude/rules/api.md', '.claude/rules/py.md']); assert.match(all, /\nThese hold for some files only\. [^\n]*\n- \.claude\/rules\/api\.md: src\/api\/\*\*, src\/x\.ts\n- \.claude\/rules\/py\.md: \*\.py\n$/); assert.doesNotMatch(all, /ONLY THERE/); clear()
})
test('Claude has a copy where it loads it by itself, at the start and after each compaction', () => {
  p.put('AGENTS.md', '# Rules\n\nRun /deep before you plan.\n'); assert.equal(freshen(cfg), true); assert.equal(freshen(cfg), false)
  assert.ok(has().startsWith(`# The rules of app\n\nEvery session that works in ${slash(p.records)} has these in front of it, and they bind you as they bind it.`)); assert.ok(has().endsWith('\n===== AGENTS.md =====\n\n# Rules\n\nRun /deep before you plan.\n'))
  assert.deepEqual(readdirSync(join(copy, '..')), [COPY.at(-1)], 'nothing else is left there')
})
const claude = (use, more, session = 'c1') => run('claude', use, { session_id: session, cwd: p.bot, transcript_path: 'none', ...more })
const starts = (source, session) => claude(['state', 'SessionStart'], { source }, session), say = (prompt, session) => claude(['prompt'], { prompt }, session)
test('so it hears of them only when they change', () => {
  assert.doesNotMatch(starts('startup'), AGAIN); assert.equal(known('c1').rules, rulesOf(cfg).mark); assert.doesNotMatch(say('hello'), AGAIN)
  p.put('AGENTS.md', '# Rules\n\nA new one.\n'); assert.match(say('hello'), AGAIN); assert.match(has(), /A new one\./); assert.doesNotMatch(say('hello'), AGAIN, 'once')
  // the copy it loaded a moment ago was still the old one
  p.put('AGENTS.md', '# Rules\n\nA newer one.\n'); assert.match(starts('compact'), AGAIN); assert.match(has(), /A newer one\./); assert.doesNotMatch(starts('compact'), AGAIN)
  // its program was closed for a while
  assert.doesNotMatch(starts('resume'), AGAIN); p.put('AGENTS.md', '# Rules\n\nThe newest.\n'); assert.match(starts('resume'), AGAIN); assert.doesNotMatch(say('hello'), AGAIN)
})
test('a chat from before this version hears of them once, with its next message', () => {
  writeFileSync(join(p.home, 'state', 'c2.json'), JSON.stringify({ session: 'c2', phase: 'idle', at: new Date().toISOString() })); assert.match(say('hello', 'c2'), AGAIN); assert.doesNotMatch(say('hello', 'c2'), AGAIN)
})
test('Codex is told them whole at the start and after a compaction, and not again when a chat goes on', () => {
  writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ codex: { hooks: [], waiting: 0 } }))
  const cx = (use, more) => { const out = run('codex', use, { session_id: 'x1', cwd: p.bot, transcript_path: 'none', ...more }); return out ? JSON.parse(out).hookSpecificOutput.additionalContext : '' }, begins = (source) => cx(['state', 'SessionStart'], { source })
  p.put('AGENTS.md', `# Rules\n\n${'A line of the rules.\n'.repeat(900)}The last line.\n`); const all = rulesOf(cfg).text; assert.ok(all.length > 18000)
  for (const source of ['startup', 'compact']) assert.ok(begins(source).includes(all), source)
  assert.doesNotMatch(begins('resume'), /The last line/); assert.doesNotMatch(cx(['prompt'], { prompt: 'hello' }), /rules/)
  p.put('AGENTS.md', '# Rules\n\nChanged.\n'); assert.match(cx(['prompt'], { prompt: 'hello' }), AGAIN); assert.doesNotMatch(cx(['prompt'], { prompt: 'hello' }), /rules/); assert.match(begins('compact'), /Changed\./)
})
test('Antigravity is told them in pieces, once', () => {
  const transcript = join(p.top, 'agy.jsonl'), says = (t) => appendFileSync(transcript, `${JSON.stringify({ type: 'USER_INPUT', content: t })}\n`)
  const call = (t) => (JSON.parse(run('agy', ['invocation'], { conversationId: 'a1', rootConversationId: 'a1', cwd: p.bot, transcriptPath: transcript, lastUserInput: t })).injectSteps ?? []).map((s) => s.systemMessage.systemMessage)
  p.put('AGENTS.md', `# Rules\n\n${'A line of the rules.\n'.repeat(900)}The last line.\n`); says('hello')
  const steps = call('hello'), told = steps.filter((s) => /A line of the rules/.test(s)); assert.equal(told.length, 3); assert.ok(steps.every((s) => s.length <= 9000)); assert.equal(told.join(''), rulesOf(cfg).text); assert.equal(known('a1').rules, rulesOf(cfg).mark)
  assert.deepEqual(call('hello'), []); says('go on'); assert.doesNotMatch(call('go on').join('\n'), /rules/); p.put('AGENTS.md', '# Rules\n\nChanged.\n'); says('and now'); assert.match(call('and now').join('\n'), AGAIN)
})
test('a long text is cut only where a line ends', () => {
  const long = `${'x'.repeat(30)}\n`.repeat(10); assert.deepEqual(pieces(long, 100).map((s) => s.length), [93, 93, 93, 31]); assert.equal(pieces(long, 100).join(''), long); assert.deepEqual(pieces(`${'y'.repeat(300)}\nz\n`, 100), [`${'y'.repeat(300)}\n`, 'z\n'], 'a line is never cut'); assert.deepEqual(pieces('a', 100), ['a'])
})
test('a project without rules has none, and one that can\'t be reached keeps them', () => {
  const away = `${p.records} away`; renameSync(p.records, away); try { assert.equal(freshen(cfg), false); assert.ok(has()) } finally { renameSync(away, p.records) }
  clear(); assert.equal(rulesOf(cfg), null); assert.equal(freshen(cfg), true); assert.equal(has(), null); assert.equal(freshen(cfg), false); assert.doesNotMatch(starts('compact'), /rules/); assert.equal(known('c1').rules, null)
})
test('the copy is not the Superintendent\'s to change', () => {
  const out = claude(['guard'], { tool_name: 'Write', tool_input: { file_path: copy, content: 'x' } }); assert.match(JSON.parse(out).hookSpecificOutput.permissionDecisionReason, /own setup/)
})
