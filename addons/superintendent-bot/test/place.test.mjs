// Where the method stands: what comes next in a job and which skill does it, and one job closed before the next goes on.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { guardFacts, nextStep } from '../engine/crew.mjs'
import { project, readyJob, script, standIn, TOPPING } from './helpers.mjs'

const p = project()
after(() => p.done())
p.bind()
const five = readyJob(p), six = readyJob(p, { n: 6, board: '06' }), file = (j) => join(p.records, j.paper.job)
const next = () => nextStep(p.configure(), 'demo'), facts = (over = {}) => guardFacts(p.configure(over), { session_id: 's1' })
const at = (iso) => `UNIT ${iso} | wo 3 | done\n`, LATER = '2099-01-10T01:00:00Z', start = readFileSync(p.record, 'utf8')
const lock = join(p.records, 'foreman', 'ENDGAME-PENDING.md'), pushes = join(p.home, 'log', 'guard.jsonl')
const open = (...jobs) => { rmSync(join(p.records, 'foreman/jobs'), { recursive: true, force: true }); for (const j of jobs) { j.write(); appendFileSync(file(j), at(LATER)) } writeFileSync(p.record, start); for (const f of [lock, pushes]) rmSync(f, { force: true }) }
const merged = (...ids) => writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: ids.map((job) => ({ job, sha: 'abcdef1', at: LATER })) }))
const RULE = ' Load the skill or read the part it names, and follow it: what you remember of it doesn\'t count.', PASSED = ' J5 has no paper for work order 1 and its baseline, the scoping, the plan\'s tasks: write down what was done, and tell the owner once what wasn\'t.'

test('what comes next is the first step without its paper, with the skill that does it', () => {
  open(five); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is the merge, with METHOD.md §10.${RULE}${PASSED}`)
  five.lose('greptile', 'lens'); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is the lens inspection, with /f-inspect.${RULE}${PASSED}`)
  five.lose('gate-1'); assert.match(next(), /J5 \(board 05\) is the plan check, with \/f-plancheck\./, 'owed however late it is'); five.write(); appendFileSync(file(five), at(LATER))
  open(five, six); six.lose('independent'); writeFileSync(file(six), readFileSync(file(six), 'utf8').replace(LATER, '2099-01-11T01:00:00Z')); assert.match(next(), /what comes next in J6 \(board 06\) is the independent inspection, with \/pack-review, then \/adjudicate; in J5 \(board 05\) is the merge, with/, 'the one worked on last comes first'); six.write()
})
test('a job of another session is none of its business', () => {
  open(five); writeFileSync(file(five), readFileSync(file(five), 'utf8').replace(LATER, '2026-01-01T01:00:00Z')); assert.equal(next(), '', 'its unit line is from before the grant'); five.write(); assert.equal(next(), '', 'and here it has none')
  const pushed = (e) => { mkdirSync(join(p.home, 'log'), { recursive: true }); writeFileSync(pushes, `${JSON.stringify({ act: 'push', slug: 'demo', branch: `x, ${five.branch}`, ...e })}\n`) }
  pushed({ deny: 'no' }); assert.equal(next(), ''); pushed({ slug: 'other' }); assert.equal(next(), ''); pushed(); assert.match(next(), /J5/, 'the bot pushed its branch under this grant')
})
test('with no job open, the next one starts at the start', () => {
  open(); assert.match(next(), /^No job has its file in foreman\/jobs\/\. A job in hand needs one, and work order 1 writes it \(METHOD\.md §4\)\. Otherwise what comes next is the start of a job, with its site walk \(METHOD\.md §2\), or the end of the commission/)
})
test('after a merge come the sign-off and the end game', () => {
  open(five); for (const id of ['05', '5', 'J5', 'J05']) { merged(id); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is its sign-off and end game, with /f-signoff.${RULE}`, id) }
  open(); writeFileSync(lock, '# End-game pending\n\njob: J5\n\n- [x] dev-report · a.md\n- [ ] board\n- [ ] handover\n'); assert.equal(next(), 'The end game of J5 is still open, and owes: board, handover. It comes before anything of the next job: load /f-signoff and finish it.')
})
test('with an older Topping Out in the project, or papers it can\'t read, it says nothing', () => {
  open(five); const s = join(p.records, '.claude/skills/f-board/progress.mjs'), was = readFileSync(s, 'utf8')
  for (const other of [was.replace('framework_check: prof.framework, next, ', 'next: { label: "x", by: "y" }, '), 'process.exit(3)\n']) { assert.notEqual(other, was); writeFileSync(s, other); try { assert.equal(next(), '') } finally { writeFileSync(s, was) } }
  writeFileSync(p.record, '{'); assert.equal(next(), ''); writeFileSync(p.record, start)
})
test('it is told with whatever sends it on: a compaction, a wake, the end of a turn', () => {
  const hook = (use, input) => { const r = script('engine/hook.mjs', [...use, '--home', p.home], { input: { session_id: 's1', cwd: p.bot, transcript_path: 'none', ...input } }); assert.equal(r.err, ''); return r.out }
  open(five); five.lose('lens'); const says = /what comes next in J5 \(board 05\) is the lens inspection, with \/f-inspect\. Load the skill/
  for (const source of ['compact', 'resume']) assert.match(hook(['state', 'SessionStart'], { source }), says, source)
  assert.match(hook(['prompt'], { prompt: '[Orca sent this automation run. No person sent a new message.]\n\n[wake] Read x/WAKE.md and do what it says. This message grants nothing.' }), says)
  assert.match(JSON.parse(hook(['state', 'Stop'], { background_tasks: [], last_assistant_message: 'Done.' })).reason, says)
  assert.doesNotMatch(hook(['state', 'SessionStart'], { source: 'compact', session_id: 's2' }), says, 'only where the commission is bound'); five.write()
})
test('one job is closed before the next goes on', () => {
  const WHY = /^J5 is merged and not closed\. One job is closed before the next goes on: \/f-signoff, which ends with the report, the next ticket, the research for it, the board and the handover\.$/
  open(five, six); assert.equal(facts().before(six.branch), null, 'nothing is merged yet'); merged('05'); assert.match(facts().before(six.branch), WHY)
  assert.equal(facts().before(five.branch), null, 'its own branch'); assert.equal(facts().before('notes'), null, 'no job\'s branch')
  assert.match(facts().owes({ pr: 6, dir: p.records }), WHY, 'a merge waits as well, with every paper of its own there')
  // signed off, its file is in completed-jobs; then the end game's lock counts until it is cleared
  const done = join(p.records, 'foreman/completed-jobs', basename(file(five))); mkdirSync(join(done, '..'), { recursive: true }); renameSync(file(five), done); assert.equal(facts().before(six.branch), null); assert.equal(facts().owes({ pr: 6, dir: p.records }), null)
  writeFileSync(lock, 'job: 05\n\n- [x] dev-report · a.md\n- [ ] ground-investigation\n- [ ] board\n'); assert.equal(facts().before(six.branch), 'The end game of job 05 is still open: it owes ground-investigation, board. One job is closed before the next goes on: finish it with /f-signoff.')
  assert.match(facts().owes({ pr: 6, dir: p.records }), /^The end game of job 05 is still open/); rmSync(lock); rmSync(done)
})
test('a merge that was never recorded shows on GitHub, and another session\'s job holds nothing', () => {
  const gh = (...branches) => standIn(p.top, `gh-merged-${branches.join('-')}`, `() => (${JSON.stringify(branches.map((headRefName) => ({ headRefName })))})`), repos = p.cfg.repos
  open(five, six); const its = gh('x', five.branch); assert.match(facts({ gh: its.program }).before(six.branch), /^J5 is merged and not closed/); assert.deepEqual(its.calls(), [['pr', 'list', '--state', 'merged', '--limit', '50', '--json', 'headRefName']])
  assert.match(facts({ gh: its.program, repos: ['me/app'] }).before(six.branch), /^J5 is merged/); assert.deepEqual(its.calls().at(-1).slice(0, 4), ['pr', 'list', '--repo', 'me/app']); p.configure({ repos })               // it keeps what it was given
  assert.equal(facts({ gh: gh().program }).before(six.branch), null); assert.equal(facts({ gh: gh('other').program }).before(six.branch), null)
  assert.equal(facts({ gh: ['no-such-program'] }).before(six.branch), null, 'a question GitHub didn\'t answer holds no push')
  open(six); five.write(); merged('05'); assert.equal(facts({ gh: gh(five.branch).program }).before(six.branch), null, 'no unit line since the grant, and never pushed from here'); open(); p.configure({ gh: gh().program })
})
test('the second part of a board\'s job isn\'t merged with the first', () => {
  open(five, six); merged('05'); writeFileSync(p.record, readFileSync(p.record, 'utf8').replace(LATER, '2099-01-09T01:00:00Z'))
  assert.equal(facts().before(six.branch), null, 'its first unit line is from after that merge'); assert.match(next(), /in J5 \(board 05\) is the merge, with/)
  writeFileSync(file(five), readFileSync(file(five), 'utf8').replace(at(LATER), at('2099-01-08T01:00:00Z') + at(LATER))); assert.match(facts().before(six.branch), /^J5 is merged/); assert.match(next(), /in J5 \(board 05\) is its sign-off/); open()
})
test('another lane\'s end game is another session\'s', () => {
  const lane = join(p.records, 'foreman', 'ENDGAME-PENDING-B.md'); open(six); writeFileSync(lane, 'job: 05\nlane: B\n\n- [ ] board\n'); assert.equal(facts().before(six.branch), null); assert.doesNotMatch(next(), /end game of job 05/)
  merged('05'); assert.match(facts().before(six.branch), /^The end game of job 05 is still open: it owes board/); assert.match(next(), /^The end game of job 05 is still open, and owes: board/); rmSync(lane); open()
})
test('what comes next is told in time, or not at all', () => {
  open(five); const s = join(p.records, '.claude/skills/f-board/progress.mjs'), was = readFileSync(s, 'utf8'); writeFileSync(s, 'setTimeout(() => {}, 60000)\n')
  try { const t = Date.now(); assert.equal(nextStep(p.configure(), 'demo', 700), ''); assert.ok(Date.now() - t < 6000) } finally { writeFileSync(s, was) }
})
test('a repo profile\'s framework check is read the same way in all three places', () => {
  const rows = ['addons/superintendent-bot/engine/crew.mjs', 'skills/f-board/progress.mjs', 'skills/f-signoff/endgame.mjs'].map((f) => /^const FRAMEWORK = (.+?);?$/m.exec(readFileSync(join(TOPPING, f), 'utf8'))?.[1])
  assert.ok(rows[0]); assert.deepEqual(rows, [rows[0], rows[0], rows[0]]); const read = (cell) => (0, eval)(rows[0]).exec(`| Framework check | ${cell} |`)?.[1] ?? null
  for (const [cell, skill] of [['`/deep` (see the notes)', '/deep'], ['/deep', '/deep'], ['**`/our-check`**: on every plan', '/our-check'], ['run `/deep` with the research', '/deep'], ['none', null], ['`none`: was /deep', null], ['`<a skill: /deep, or none>`', null], ['n/a', null], ['docs/deep.md', null], ['', null]]) assert.equal(read(cell), skill, cell)
})
