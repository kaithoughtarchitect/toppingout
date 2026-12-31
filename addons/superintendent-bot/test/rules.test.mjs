// A project's own rules stay in front of the bot, as in a session that runs in the project (engine/rules.mjs).
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, chmodSync, existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, symlinkSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { COPY, freshen, pieces, ruleFiles, rulesOf, textIn } from '../engine/rules.mjs'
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
  clear(); p.put('AGENTS.md', 'top @docs/1.md'); for (let k = 1; k < 7; k++) p.put(`docs/${k}.md`, `file ${k} @${k + 1}.md`); assert.deepEqual(names(), ['AGENTS.md', 'docs/1.md', 'docs/2.md', 'docs/3.md', 'docs/4.md'])
  // the fourth in that row is brought in by the first file too, and from there what it brings in is near enough
  p.put('AGENTS.md', 'top @docs/1.md @docs/4.md'); const ALL = [1, 2, 3, 4, 5, 6].map((k) => `docs/${k}.md`); assert.deepEqual(names().sort(), ['AGENTS.md', ...ALL])
  p.put('CLAUDE.md', 'one @docs/1.md'); p.put('AGENTS.md', 'two @docs/4.md'); assert.deepEqual(names().sort(), ['AGENTS.md', 'CLAUDE.md', ...ALL], 'or by another of them'); clear()
})
test('a file outside the project is named, and never copied', () => {
  const theirs = slash(join(p.top, 'secret.md')); writeFileSync(theirs, 'THEIRS'); p.put('docs/two words.md', 'Two words.')
  p.put('AGENTS.md', `See @../secret.md, @${theirs.replaceAll(' ', '\\ ')} and @docs/two\\ words.md.`)
  assert.deepEqual(names(), ['AGENTS.md', 'docs/two words.md']); assert.equal(text('AGENTS.md'), `See \`../secret.md\`, \`${theirs}\` and \`docs/two words.md\`.`); assert.doesNotMatch(rulesOf(cfg).text, /THEIRS/)
  // also when a file says nothing but that, and when a link leads there: it is named, with where it is
  const far = slash(realpathSync.native(join(p.top, 'secret.md'))), NAMED = new RegExp(`\\nThese belong to them too, and aren't copied here[^\\n]*\\n- ${far.replace(/[.()+]/g, '\\$&')}\\n`)
  p.put('AGENTS.md', '@../secret.md\n'); assert.deepEqual(rulesOf(cfg).names, [far]); assert.match(rulesOf(cfg).text, NAMED)
  const shared = join(p.top, 'shared'), link = join(p.records, '.claude', 'rules'); mkdirSync(shared); writeFileSync(join(shared, 'all.md'), 'THEIRS'); mkdirSync(join(link, '..'), { recursive: true }); symlinkSync(shared, link, 'junction')
  p.put('AGENTS.md', 'Ours.\n'); assert.deepEqual(rulesOf(cfg).names, ['AGENTS.md', slash(realpathSync.native(join(shared, 'all.md')))]); assert.doesNotMatch(rulesOf(cfg).text, /THEIRS/); unlinkSync(link)
  rmSync(join(p.records, 'AGENTS.md')); let linked = true; try { symlinkSync(join(p.top, 'secret.md'), join(p.records, 'AGENTS.md'), 'file') } catch { linked = false }        // Windows lets only some users make one
  if (linked) { assert.deepEqual(rulesOf(cfg).names, [far]); assert.doesNotMatch(rulesOf(cfg).text, /THEIRS/); rmSync(join(p.records, 'AGENTS.md')) }
  clear()
})
test('a rule in a code span is a rule, and one for some files is named once', () => {
  p.put('AGENTS.md', '`npm test` `npm run lint`\n'); assert.deepEqual(rulesOf(cfg).names, ['AGENTS.md']); p.put('AGENTS.md', '@docs/a.md `npm test`\n'); p.put('docs/a.md', 'A.\n'); assert.deepEqual(rulesOf(cfg).names, ['AGENTS.md', 'docs/a.md']); p.put('AGENTS.md', ' @docs/a.md\n@docs/a.md\n'); assert.deepEqual(rulesOf(cfg).names, ['docs/a.md'], 'one that only brings in another')
  // brought in by a long way first, and then by a short one
  p.put('.claude/rules/api.md', '---\npaths: "src/api/**"\n---\nFor the API.\n'); p.put('docs/b.md', 'B. @c.md\n'); p.put('docs/c.md', 'C. @../.claude/rules/api.md\n'); p.put('AGENTS.md', 'Ours. @docs/b.md\n'); assert.deepEqual(rulesOf(cfg).names, ['AGENTS.md', 'docs/b.md', 'docs/c.md', '.claude/rules/api.md']); rmSync(join(p.records, '.claude', 'rules'), { recursive: true }); clear()
})
test('one that is too long to carry along is named, and a folder\'s own rules are too', () => {
  p.put('AGENTS.md', 'Ours. @docs/big.md\n'); p.put('docs/big.md', 'x'.repeat(400001)); assert.deepEqual(rulesOf(cfg).names, ['AGENTS.md', 'docs/big.md']); assert.ok(rulesOf(cfg).text.length < 2000); assert.match(rulesOf(cfg).text, /or too long\. Read them where they are before you begin:\n- docs\/big\.md\n/); clear()
  p.put('CLAUDE.md', 'Ours. @api/AGENTS.md\n'); for (const f of ['api/AGENTS.md', 'web/app/CLAUDE.md', 'web/AGENTS.md', 'web/NOTAGENTS.md']) p.put(f, 'THERE'); p.git('add', '-A', 'api', 'web')
  const { names: all, text: told } = rulesOf(cfg); assert.deepEqual(all, ['CLAUDE.md', 'api/AGENTS.md', 'web/AGENTS.md', 'web/app/CLAUDE.md']); assert.match(told, /\nThese hold for some files only\. [^\n]*\n- web\/AGENTS\.md: what is under web\/\n- web\/app\/CLAUDE\.md: what is under web\/app\/\n$/)
  for (let k = 0; k < 45; k++) p.put(`many/${k}/CLAUDE.md`, 'x'); p.git('add', '-A', 'many'); const many = rulesOf(cfg); assert.equal(many.names.length, 2 + 40 + 1); assert.match(many.text, /\n- 7 more: git ls-files /); p.git('rm', '-rqf', '--cached', 'api', 'web', 'many'); for (const f of ['api', 'web', 'many']) rmSync(join(p.records, f), { recursive: true })
  const late = ruleFiles(p.records, 'claude', () => ({ error: { code: 'ETIMEDOUT' }, stdout: null })); assert.deepEqual(late.files.map((f) => f.name), ['CLAUDE.md'], 'the rest is told all the same'); assert.match(late.some[0].paths, /git didn't list them in time/); clear()
})
test('what is written for Claude alone is told to no other program', () => {
  p.put('AGENTS.md', 'Ours.\n'); p.put('CLAUDE.local.md', 'My own notes.\n'); assert.match(rulesOf(cfg).text, /My own notes/)
  for (const tool of ['codex', 'agy']) { assert.deepEqual(rulesOf(cfg, tool).names, ['AGENTS.md']); assert.doesNotMatch(rulesOf(cfg, tool).text, /My own notes/) }
  writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ codex: { hooks: [], waiting: 0 } })); const out = run('codex', ['state', 'SessionStart'], { session_id: 'x9', cwd: p.bot, transcript_path: 'none', source: 'startup' }); assert.match(out, /Ours\./); assert.doesNotMatch(out, /My own notes/); clear()
})
test('a file that is empty is looked at once more, and one that can\'t be read takes nothing away', () => {
  const f = join(p.records, 'AGENTS.md'); let waits = 0; writeFileSync(f, ''); assert.equal(textIn(f, () => { waits++; writeFileSync(f, 'whole again\n') }), 'whole again\n'); assert.equal(textIn(f, () => { waits++ }), 'whole again\n'); assert.equal(waits, 1); assert.equal(textIn(join(p.records, 'none.md')), null)
  freshen(cfg); const was = has(); assert.match(was, /whole again/)
  if (process.platform !== 'win32' && process.getuid() !== 0) { chmodSync(f, 0); try { assert.equal(rulesOf(cfg), undefined); assert.equal(freshen(cfg), false); assert.equal(has(), was) } finally { chmodSync(f, 0o644) } const dir = join(p.records, '.claude', 'rules'); mkdirSync(dir, { recursive: true }); chmodSync(dir, 0); try { assert.equal(rulesOf(cfg), undefined); assert.equal(has(), was) } finally { chmodSync(dir, 0o755); rmSync(dir, { recursive: true }) } }
  assert.equal(freshen(cfg, undefined), false); clear(); freshen(cfg)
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
test('a long text is cut where a line ends, and a line only when it is too long itself', () => {
  const long = `${'x'.repeat(30)}\n`.repeat(10); assert.deepEqual(pieces(long, 100).map((s) => s.length), [93, 93, 93, 31]); assert.equal(pieces(long, 100).join(''), long); assert.deepEqual(pieces(`${'y'.repeat(250)}\nz\n`, 100), ['y'.repeat(100), 'y'.repeat(100), `${'y'.repeat(50)}\nz\n`]); assert.deepEqual(pieces('a', 100), ['a'])
})
test('a project without rules has none, and one that can\'t be reached keeps them', () => {
  const away = `${p.records} away`; renameSync(p.records, away); try { assert.equal(freshen(cfg), false); assert.ok(has()) } finally { renameSync(away, p.records) }
  clear(); assert.equal(rulesOf(cfg), null); assert.equal(freshen(cfg), true); assert.equal(has(), null); assert.equal(freshen(cfg), false)
  // a chat that was given them hears once that they are gone
  const GONE = /Your project has no rules of its own any more: what you were given of them [^\n]* no longer holds\./; assert.match(say('hello'), GONE); assert.doesNotMatch(say('hello'), /rules/); assert.doesNotMatch(starts('compact'), /rules/); assert.equal(known('c1').rules, null)
})
test('a file of the owner\'s where the copy goes is left alone, and the bot reads the rules in the project', () => {
  p.put('AGENTS.md', '# Rules\n'); mkdirSync(join(copy, '..'), { recursive: true }); writeFileSync(copy, 'Mine.\n'); assert.equal(freshen(cfg), true); assert.equal(has(), 'Mine.\n'); assert.match(starts('startup', 'c7'), AGAIN); clear(); assert.equal(freshen(cfg), false); assert.equal(has(), 'Mine.\n'); rmSync(copy)
  // or a link leads out of the bot's folder
  const far = join(p.top, 'elsewhere'), rules = join(copy, '..'); rmSync(rules, { recursive: true }); mkdirSync(far); symlinkSync(far, rules, 'junction'); p.put('AGENTS.md', '# Rules\n'); assert.equal(freshen(cfg), true); assert.deepEqual(readdirSync(far), []); unlinkSync(rules); assert.equal(freshen(cfg), true); assert.match(has(), /# Rules/)
  // or it is a link itself, whether there is something behind it or not
  const text = has(); rmSync(copy); writeFileSync(join(far, 'copy.md'), text); for (const to of [join(far, 'copy.md'), join(far, 'none.md')]) {
    try { symlinkSync(to, copy, 'file') } catch { return clear() }                            // Windows lets only some users make one
    p.put('AGENTS.md', '# Other rules\n'); assert.equal(freshen(cfg), true); assert.ok(lstatSync(copy).isSymbolicLink()); unlinkSync(copy)
  }
  assert.equal(readFileSync(join(far, 'copy.md'), 'utf8'), text); clear()
})
test('the copy is not the Superintendent\'s to change', () => {
  const out = claude(['guard'], { tool_name: 'Write', tool_input: { file_path: copy, content: 'x' } }); assert.match(JSON.parse(out).hookSpecificOutput.permissionDecisionReason, /own setup/)
})
