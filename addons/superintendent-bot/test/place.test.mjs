// Where the method stands: what comes next in a job and which skill does it, and one job closed before the next goes on.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { guardFacts, nextStep } from '../engine/crew.mjs'
import { project, readyJob, script, standIn, TOPPING } from './helpers.mjs'

const p = project()
after(() => p.done())
p.bind()
const five = readyJob(p), six = readyJob(p, { n: 6, board: '06' }), file = (j) => join(p.records, j.paper.job)
const next = () => nextStep(p.configure(), 'demo'), facts = (over = {}, ms) => guardFacts(p.configure(over), { session_id: 's1' }, ms)
const change = (j, from, to) => { const t = readFileSync(file(j), 'utf8'), n = t.replace(from, to); assert.notEqual(n, t, `the job file has ${from}`); writeFileSync(file(j), n) }
const at = (iso) => `UNIT ${iso} | wo 3 | done\n`, LATER = '2099-01-10T01:00:00Z', start = readFileSync(p.record, 'utf8')
const lock = join(p.records, 'foreman', 'ENDGAME-PENDING.md'), pushes = join(p.home, 'log', 'guard.jsonl'), BOARD = join(p.records, 'foreman/projects/demo/BOARD.json')
// GitHub, which has a pull request for each of the two
const view = (n, j) => ({ number: n, headRefName: j.branch, headRefOid: j.head, changedFiles: 1, files: [{ path: `src/thing-${n}.ts` }] }), hub = standIn(p.top, 'gh-hub', `(a) => (${JSON.stringify({ 5: view(5, five), 6: view(6, six) })})[a[2]] ?? []`).program
const open = (...jobs) => { p.configure({ gh: hub }); rmSync(join(p.records, 'foreman/jobs'), { recursive: true, force: true }); for (const j of jobs) { j.write(); appendFileSync(file(j), at(LATER)) } writeFileSync(p.record, start); for (const f of [lock, `${lock.slice(0, -3)}-B.md`, pushes, BOARD, join(p.home, 'open.json'), join(p.records, 'foreman/completed-jobs')]) rmSync(f, { force: true, recursive: true }) }
// signed off: its file is in completed-jobs, with the commit it was merged as, where that is given
const signOff = (j, merge) => { if (merge) appendFileSync(file(j), `\n**PR:** #5 · **Merge:** \`${merge}\` · **Closed:** today\n`); const to = join(p.records, 'foreman/completed-jobs/2026-01', basename(file(j))); mkdirSync(dirname(to), { recursive: true }); renameSync(file(j), to) }
const onBoard = (...jobs) => { mkdirSync(dirname(BOARD), { recursive: true }); writeFileSync(BOARD, JSON.stringify({ jobs: jobs.map(([id, run, state, ...notes]) => ({ id, run, state, notes })) })) }
const merged = (...ids) => writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: ids.map((job) => ({ job, sha: 'abcdef1', at: LATER })) }))
const MERGE = 'the pull request with CI green at its head, then the merge', RULE = ' Load the skill or read the part it names, and follow it: what you remember of it doesn\'t count.', PASSED = ' J5 has no paper for work order 1 and its baseline, the scoping, the plan\'s tasks: write down what was done, and tell the owner once what wasn\'t.'

test('what comes next is the first step without its paper, with the skill that does it', () => {
  open(five); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is ${MERGE}, with METHOD.md §10.${RULE}${PASSED}`)
  five.lose('greptile', 'lens'); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is the lens inspection, with /f-inspect.${RULE}${PASSED}`)
  five.lose('gate-1'); assert.match(next(), /J5 \(board 05\) is the plan check, with \/f-plancheck\./, 'owed however late it is'); five.write(); appendFileSync(file(five), at(LATER))
  open(five, six); six.lose('independent'); writeFileSync(file(six), readFileSync(file(six), 'utf8').replace(LATER, '2099-01-11T01:00:00Z')); assert.match(next(), /what comes next in J6 \(board 06\) is the independent inspection, with \/pack-review, then \/adjudicate; in J5 \(board 05\) is the pull request with CI green at its head, then the merge, with/, 'the one worked on last comes first'); six.write()
})
test('a master builder in a session of its own does the steps before the merge', () => {
  const master = readyJob(p, { n: 11, board: '11', size: 'MASTER BUILDER' }), THEIRS = / J11 has a master builder: when that is a session of its own, this step is its too, so wait for its files instead \(the playbook, "Delegating one ticket to a Master Builder"\)\./
  open(master); assert.match(next(), /J11 \(board 11\) is base-vs-head, with/); assert.match(next(), THEIRS)
  appendFileSync(file(master), `\n## Phase 7: Verification\n\n**base-vs-head:** red-at-head-only 0 at \`${master.head}\`\n`); assert.match(next(), new RegExp(`J11 \\(board 11\\) is ${MERGE}`)); assert.doesNotMatch(next(), THEIRS, 'the merge is the Superintendent\'s')
  open(five); five.lose('lens'); assert.doesNotMatch(next(), /master builder/); five.write(); appendFileSync(file(five), at(LATER))
})
test('a job of another session is none of its business', () => {
  open(five); writeFileSync(file(five), readFileSync(file(five), 'utf8').replace(LATER, '2026-01-01T01:00:00Z')); assert.equal(next(), '', 'its unit line is from before the grant'); five.write(); assert.equal(next(), '', 'and here it has none')
  const pushed = (e) => { mkdirSync(join(p.home, 'log'), { recursive: true }); writeFileSync(pushes, `${JSON.stringify({ act: 'push', slug: 'demo', branch: `x, ${five.branch}`, ...e })}\n`) }
  pushed({ deny: 'no' }); assert.equal(next(), ''); pushed({ slug: 'other' }); assert.equal(next(), ''); pushed(); assert.match(next(), /J5/, 'the bot pushed its branch under this grant')
})
test('with no job open, the next one starts at the start', () => {
  open(); assert.match(next(), /^No job has its file in foreman\/jobs\/\. A job in hand needs one, and work order 1 writes it \(METHOD\.md §4\); a master builder's is in its own folder until you take its papers over\. Otherwise what comes next is the start of a job, with its site walk \(METHOD\.md §2\), or the end of the commission/)
})
test('after a merge come the sign-off and the end game', () => {
  open(five); for (const id of ['05', '5', 'J5', 'J05']) { merged(id); assert.equal(next(), `By its papers, what comes next in J5 (board 05) is its sign-off and end game, with /f-signoff.${RULE}`, id) }
  open(); writeFileSync(lock, '# End-game pending\n\njob: J5\n\n- [x] dev-report · a.md\n- [ ] board\n- [ ] handover\n'); assert.equal(next(), 'The end game of J5 is still open, and owes: board, handover. It comes before anything of the next job: load /f-signoff and finish it. With no job left on the board it waits for the owner, who adds one or tops the board out (METHOD.md §11b): ask them.')
})
test('with an older Topping Out in the project, or papers it can\'t read, it says nothing', () => {
  for (const done of [[], ['05']]) {
    open(five); merged(...done); const s = join(p.records, '.claude/skills/f-board/progress.mjs'), was = readFileSync(s, 'utf8')
    for (const other of [was.replace('framework_check: prof.framework, repair: repair ? job.branch : null, next, ', 'next: { label: "x", by: "y" }, '), 'process.exit(3)\n']) { assert.notEqual(other, was); writeFileSync(s, other); try { assert.equal(next(), '') } finally { writeFileSync(s, was) } }
  }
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
  const WHY = /^J5 is merged and not closed\. One job is closed before the next goes on: \/f-signoff, which ends with the report, the next ticket, the research for it, the board and the handover\. If J5 itself still needs a repair, that is its own work: put the repair's branch in the Branch line of its job file \(METHOD\.md §10, step 3\)\.$/
  open(five, six); assert.equal(facts().before(six.branch), null, 'nothing is merged yet'); merged('05'); assert.match(facts().before(six.branch), WHY)
  assert.equal(facts().before(five.branch), null, 'its own branch'); assert.equal(facts().before('notes'), null, 'no job\'s branch')
  assert.match(facts().owes({ pr: 6, dir: p.records }), WHY, 'a merge waits as well, with every paper of its own there')
  // signed off, its file is in completed-jobs; then the end game's lock counts until it is cleared
  onBoard(['05', 'J5', 'merged']); signOff(five); assert.equal(facts().before(six.branch), null); assert.equal(facts().owes({ pr: 6, dir: p.records }), null)
  writeFileSync(lock, 'job: 05\n\n- [x] dev-report · a.md\n- [ ] ground-investigation\n- [ ] board\n'); assert.equal(facts().before(six.branch), 'The end game of job 05 is still open: it owes ground-investigation, board. One job is closed before the next goes on: finish it with /f-signoff.')
  assert.match(facts().owes({ pr: 6, dir: p.records }), /^The end game of job 05 is still open/); writeFileSync(lock, ''); assert.match(facts().before(six.branch), /^The end game of \? is still open\. One job/, 'one that can\'t be read is open'); rmSync(lock)
})
test('a repair that the merged job itself still needs is its own work, on a branch its file names', () => {
  const REPAIR = 'job-5-repair', hub7 = standIn(p.top, 'gh-repair', `() => (${JSON.stringify({ ...view(7, five), headRefName: REPAIR })})`).program; p.git('branch', REPAIR, five.head); open(five, six); merged('05')
  try {
    assert.match(facts({ gh: hub7 }).owes({ pr: 7, dir: p.records }), /^No job file in foreman\/jobs\/ names the branch of PR #7/, 'not yet'); change(five, five.branch, REPAIR); assert.equal(facts().before(REPAIR), null); assert.match(facts().before(six.branch), /^J5 is merged/, 'the next job waits all the same')
    assert.equal(facts().owes({ pr: 7, dir: p.records }), null, 'its papers are there, at that very code'); five.lose('independent'); assert.match(facts().owes({ pr: 7, dir: p.records }), /^J5 still owes, before its merge: the independent inspection/, 'a repair is checked like the rest')
  } finally { p.git('branch', '-D', REPAIR); open() }
})
test('also once its file has the merge commit: the repair is what gets checked, merged and named next', () => {
  // a real merge, and the repair's branch cut from it
  const main = p.git('rev-parse', 'main'), tree = p.git('rev-parse', `${five.head}^{tree}`), made = (...a) => p.git('commit-tree', tree, ...a), one = made('-p', main, '-p', five.head, '-m', 'J5'), REPAIR = 'job-5-mend', two = made('-p', one, '-m', 'the repair')
  p.git('update-ref', 'refs/heads/main', one); p.git('update-ref', `refs/heads/${REPAIR}`, two); open(five, six); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: [{ job: '05', sha: one, at: LATER }] })); change(five, '**Base:**', `**Merge:** \`${one}\` · **Base:**`)
  const gh = standIn(p.top, 'gh-mend', `() => (${JSON.stringify({ ...view(7, five), headRefName: REPAIR, headRefOid: two })})`).program, owes = () => facts({ gh }).owes({ pr: 7, dir: p.records })
  try {
    assert.match(next(), /in J5 \(board 05\) is its sign-off and end game/, 'merged, and nothing more to do'); change(five, five.branch, REPAIR); assert.match(owes(), /^J5 still owes, before its merge: .*the head moved after/, 'what was read is the code before the repair'); assert.doesNotMatch(owes(), /Bring the two together/)
    assert.match(next(), /in J5 \(board 05\) is the gate 2 review/, 'and no sign-off yet'); p.put('work-sessions/2026-01-10/JOB-5-FIX-REVIEW.md', five.pass(two)); for (const s of ['ledger', 'greptile']) p.put(five.paper[s], readFileSync(join(p.records, five.paper[s]), 'utf8').replaceAll(five.head, two)); assert.equal(owes(), null); assert.match(next(), /in J5 \(board 05\) is the pull request with CI green at its head, then the merge/)
    p.git('update-ref', 'refs/heads/main', made('-p', one, '-p', two, '-m', 'J5, the repair')); change(five, `\`${one}\``, `\`${one}\`, the repair \`${p.git('rev-parse', 'main')}\``); assert.match(next(), /in J5 \(board 05\) is its sign-off and end game/); assert.match(facts().before(six.branch), /^J5 is merged/)
  } finally { p.git('update-ref', 'refs/heads/main', main); p.git('branch', '-D', REPAIR); rmSync(join(p.records, 'work-sessions/2026-01-10/JOB-5-FIX-REVIEW.md')); open() }
})
test('a close that broke off before its end game opened still holds', () => {
  // the job file is filed away, and the program stopped before endgame.mjs open: only the board can tell (skills/f-board/progress.mjs)
  for (const merge of ['abcdef1', null]) {
    open(five, six); merged('05'); signOff(five, merge); onBoard(['05', 'J5', 'in-progress'], ['06', 'J6', 'in-progress'])
    const WHY = 'J5 is signed off, and its end game isn\'t done. One job is closed before the next goes on: open it (endgame.mjs open) and finish it, with /f-signoff.'
    assert.equal(facts().before(six.branch), WHY); assert.equal(facts().owes({ pr: 6, dir: p.records }), WHY); assert.equal(next(), 'J5 is signed off, and its end game isn\'t done. It comes before anything of the next job: load /f-signoff, open it (endgame.mjs open), and finish it.')
    onBoard(['05', 'J5', 'merged'], ['06', 'J6', 'in-progress']); assert.equal(facts().before(six.branch), null); assert.match(next(), /what comes next in J6/)
  }
})
test('an attempt that was stopped isn\'t merged when the one that took its place is', () => {
  const again = readyJob(p, { n: 7, board: '05' })
  for (const merge of ['abcdef1', null]) {
    open(five, again, six); if (!merge) change(again, '**Board:** 05', '**Board:** 5'); merged('05'); assert.match(facts().before(six.branch), /^J7 is merged and not closed/, 'the newest with that number'); assert.match(next(), /^By its papers, what comes next in J7 \(board 0?5\) is its sign-off/); assert.doesNotMatch(next(), /J5/)
    onBoard(['05', 'J7', 'merged'], ['06', 'J6', 'in-progress']); signOff(again, merge); assert.equal(facts().before(six.branch), null, 'and J5 has no merge to sign off'); assert.match(next(), /what comes next in J6/); assert.doesNotMatch(next(), /J5/, 'nor any step left')
  }
  // a repair of J7 was merged after it, and the record has that one by the J-number
  open(five, again, six); signOff(again, 'abcdef1, the repair `bcdef12`'); onBoard(['05', 'J7', 'merged'], ['06', 'J6', 'in-progress']); for (const job of ['J7', '05']) { writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: [{ job: '05', sha: 'abcdef1', at: LATER }, { job, sha: 'bcdef12', at: LATER }] })); assert.equal(facts().before(six.branch), null, job); assert.doesNotMatch(next(), /J5/) }
  open(five, again, six); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: ['abcdef1', 'bcdef12'].map((sha) => ({ job: '05', sha, at: LATER })) })); assert.match(facts().before(six.branch), /^J7 is merged/); assert.match(next(), /in J7 \(board 05\) is its sign-off/); assert.doesNotMatch(next(), /J5/, 'nor before its file names them')
  open()
})
test('a job is found however its file writes its number, as the progress script finds it', () => {
  for (const [from, to] of [['**J-number:** J5', '**J-number:** `J5`'], ['# J5 (board 05): the thing\n\n**J-number:** J5', '# Job 05\n\n**Run:** J5'], ['**J-number:** J5 · ', ''], ['**Board:** 05', '**Board:** `demo/05` (its place on the board)']]) {
    open(five, six); change(five, from, to); assert.match(next(), /in J5 \(board 05\) is the pull request/, to); assert.equal(facts().owes({ pr: 5, dir: p.records }), null, to); merged('05'); assert.match(facts().before(six.branch), /^J5 is merged/, to)
  }
  open()
})
test('a merge the record has by its own number counts, also for a job handed over with no line of this commission', () => {
  open(six); five.write(); assert.equal(facts().before(six.branch), null); merged('J5'); assert.match(facts().before(six.branch), /^J5 is merged/); merged('05'); assert.equal(facts().before(six.branch), null, 'a number on the board alone could be another board\'s')
  // its first line is from just after the merge
  open(five, six); merged('J5'); writeFileSync(p.record, readFileSync(p.record, 'utf8').replace(LATER, '2099-01-09T01:00:00Z')); assert.match(facts().before(six.branch), /^J5 is merged/); open()
})
test('what the owner decided stands in what comes next', () => {
  const CH = join(p.records, p.charter), charter = readFileSync(CH, 'utf8'), left = (line) => writeFileSync(CH, `${charter}\n## Steps left out\n\n- ${line}: a second look. The owner: "skip it"\n\n## End\n`), waits = (kind, more) => writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), waiting: [{ id: 3, kind, text: 'x', ...more }] }))
  const is = (want, why) => assert.ok(next().startsWith(`By its papers, what comes next in J5 (board 05) is ${want}.`), `${why ?? want}: ${next().slice(0, 220)}`)
  try {
    open(five); five.lose('lens'); left('The lens inspection (job 05)'); is(`${MERGE}, with METHOD.md §10`, 'left out for this job'); left('The lens inspection (job 06)'); is('the lens inspection, with /f-inspect', 'for another'); left('The lens inspection (small jobs)'); is('the lens inspection, with /f-inspect', 'this one is no small job')
    change(five, '**Size:** STANDARD', '**Size:** QUICK'); is('the lens inspection, with /f-inspect', 'a small one whose file says run touched a risky path'); change(five, 'lens inspection: run', 'lens inspection: SKIP (QUICK)'); is('its QUICK check at the final head, which stands in for the lens inspection, with METHOD.md §4', 'its file skips it, and nothing says that the check was made')
    change(five, 'SKIP (QUICK)', `SKIP (QUICK), QUICK check: no risky path at ${five.head}`); is(`${MERGE}, with METHOD.md §10`); left('The lens inspection (small jobs)'.replace('small jobs', 'job 06')); is('the lens inspection, which its job file skips without the owner\'s word, with /f-inspect'); assert.match(facts().owes({ pr: 5, dir: p.records }), /^J5 still owes, before its merge: the lens inspection/, 'as the merge check has it'); five.lose('gate-2'); is('the gate 2 review, with METHOD.md §8', 'each in its place'); five.lose('independent'); five.write('gate-2'); is('the lens inspection, which its job file skips without the owner\'s word, with /f-inspect')
    open(five); five.lose('greptile'); left('Greptile (every job)'); is(`${MERGE}, with METHOD.md §10`); left('Greptile (small jobs)'); is('the pull request, if it isn\'t open yet, then the Greptile rounds, with /f-greploop'); change(five, '**Size:** STANDARD', '**Size:** QUICK'); is(`${MERGE}, with METHOD.md §10`, 'and this is a small one')
    writeFileSync(CH, charter); open(five); waits('held', { job: '05', pr: { number: 5 } }); is('the merge, and that waits for the owner (item 3)'); waits('held', { job: '06', pr: { number: 6 } }); is(`${MERGE}, with METHOD.md §10`, 'another job is held')
    const cell = /\| Merging each job[^|]*\| ([^|]*) \|/.exec(charter)[1]; writeFileSync(p.record, start); writeFileSync(CH, charter.replace(cell, 'ask me each time')); is(`${MERGE}, with METHOD.md §10, and only on the owner's word for this pull request (the charter: "ask me each time")`)
    writeFileSync(CH, charter); five.lose('lens'); waits('stop'); assert.equal(next(), '', 'nothing goes on before the owner\'s word'); writeFileSync(p.record, start); assert.equal(next(), '', 'nor when the stop got lost from the record'); open(five); five.lose('lens'); waits('call'); is('the lens inspection, with /f-inspect'); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), amend: { at: LATER } })); assert.equal(next(), '', 'nor while the changed charter waits for their go')
  } finally { writeFileSync(CH, charter); open() }
})
test('a job that is halted on its board gets no next step, and the other one does', () => {
  open(five, six); onBoard(['05', 'J5', 'open', 'HALTED in J5: repair budget spent'], ['06', 'J6', 'in-progress']); five.lose('lens'); const HALT = 'J5 (board 05) is halted on its board: repair budget spent. What settles that comes before any step of it.'
  assert.match(next(), /^By its papers, what comes next in J6 \(board 06\) is the pull request/); assert.ok(next().endsWith(HALT)); open(five); onBoard(['05', 'J5', 'open', 'HALTED in J5: repair budget spent']); assert.equal(next(), HALT); open()
})
test('a merged job comes before the one in hand', () => {
  open(five, six); change(six, LATER, '2099-01-11T01:00:00Z'); merged('05'); assert.match(next(), /^By its papers, what comes next in J5 \(board 05\) is its sign-off and end game, with \/f-signoff; in J6/); open()
})
test('the merge check asks for the framework check only from a project that can read it', () => {
  const s = join(p.records, '.claude/skills/f-board/progress.mjs'), was = readFileSync(s, 'utf8'), profile = join(p.records, 'foreman/REPO-PROFILE-app.md'); open(five); assert.equal(facts().owes({ pr: 5, dir: p.records }), null)
  try {
    writeFileSync(s, was.replace('framework_check: prof.framework, ', '').replace('prof.framework && !L.framework', 'false')); assert.equal(facts().owes({ pr: 5, dir: p.records }), null, 'no profile names one'); writeFileSync(profile, '| Field | Value |\n|---|---|\n| Framework check | `/deep` |\n')
    assert.match(facts().owes({ pr: 5, dir: p.records }), /that one is too old\. The owner updates it with \/f-setup/); writeFileSync(s, was); assert.match(facts().owes({ pr: 5, dir: p.records }), /no Framework row in the ledger: the repo profile's framework check is \/deep/)
  } finally { writeFileSync(s, was); rmSync(profile, { force: true }) }
})
test('a merge that was never recorded shows on GitHub, and another session\'s job holds nothing', () => {
  const gh = (...branches) => standIn(p.top, `gh-merged-${branches.join('-')}`, `() => (${JSON.stringify(branches.map((b) => ({ headRefName: b, mergedAt: '2099-01-10T01:00:00Z', mergeCommit: { oid: 'fedcba9876' } })))})`), repos = p.cfg.repos
  open(five, six); const its = gh('x', five.branch); assert.match(facts({ gh: its.program }).before(six.branch), /^J5 is merged and not closed/); assert.deepEqual(its.calls(), [['pr', 'list', '--state', 'merged', '--limit', '50', '--json', 'headRefName,mergedAt,mergeCommit']])
  assert.match(facts({ gh: its.program, repos: ['me/app'] }).before(six.branch), /^J5 is merged/); assert.deepEqual(its.calls().at(-1).slice(0, 4), ['pr', 'list', '--repo', 'me/app']); p.configure({ repos })               // it keeps what it was given
  assert.equal(facts({ gh: gh().program }).before(six.branch), null); assert.equal(facts({ gh: gh('other').program }).before(six.branch), null)
  assert.equal(facts({ gh: ['no-such-program'] }).before(six.branch), null, 'a question GitHub didn\'t answer holds no push')
  const one = (more) => standIn(p.top, 'gh-one', `() => (${JSON.stringify([{ headRefName: five.branch, mergedAt: '2099-01-10T01:00:00Z', mergeCommit: { oid: 'fedcba9876' }, ...more }])})`).program
  assert.equal(facts({ gh: one({ mergedAt: '2025-01-01T00:00:00Z' }) }).before(six.branch), null, 'an old pull request with that branch name'); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(start), merged: [{ job: '99', sha: 'fedcba9', at: LATER }] })); assert.equal(facts({ gh: one() }).before(six.branch), null, 'the record has that merge as another job\'s'); writeFileSync(p.record, start)
  const all = gh('x'); facts({ gh: all.program, repos: ['me/a', 'me/b', 'me/c'] }).before(six.branch); assert.deepEqual(all.calls().map((c) => c[3]), ['me/a', 'me/b', 'me/c']); p.configure({ repos })
  open(six); five.write(); merged('05'); assert.equal(facts({ gh: gh(five.branch).program }).before(six.branch), null, 'no unit line since the grant, and never pushed from here'); open(); p.configure({ gh: gh().program })
})
test('what it looks up ends before the guard would be stopped', () => {
  const slow = standIn(p.top, 'gh-slow', '() => { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 15000); return [] }').program, was = p.cfg.gh; open(five, six); const t = Date.now()
  assert.equal(facts({ gh: slow }, 2500).before(six.branch), null); assert.ok(Date.now() - t < 9000, `${Date.now() - t} ms`); const u = Date.now(); assert.match(facts({ gh: slow }, 1500).owes({ pr: 6, dir: p.records }), /couldn't look up PR #6/); assert.ok(Date.now() - u < 8000, `${Date.now() - u} ms`); p.configure({ gh: was }); open()
})
test('the second part of a board\'s job isn\'t merged with the first', () => {
  open(five, six); merged('05'); writeFileSync(p.record, readFileSync(p.record, 'utf8').replace(LATER, '2099-01-09T01:00:00Z'))
  assert.equal(facts().before(six.branch), null, 'its first unit line is from after that merge'); assert.match(next(), /in J5 \(board 05\) is the pull request with CI green at its head, then the merge, with/)
  writeFileSync(file(five), readFileSync(file(five), 'utf8').replace(at(LATER), at('2099-01-08T01:00:00Z') + at(LATER))); assert.match(facts().before(six.branch), /^J5 is merged/); assert.match(next(), /in J5 \(board 05\) is its sign-off/); open()
})
test('one that is known to have begun by then comes before one that says nothing of when', () => {
  const later = readyJob(p, { n: 9, board: '5' }); open(five, six); merged('05'); signOff(five); onBoard(['05', 'J5', 'merged']); later.write(); mkdirSync(join(p.home, 'log'), { recursive: true }); writeFileSync(pushes, `${JSON.stringify({ act: 'push', slug: 'demo', branch: later.branch })}\n`)
  assert.equal(facts().before(six.branch), null, 'J5 was signed off, with no commit in its file; J9 has the same number and no line'); assert.match(next(), /in J9 \(board 5\) is the pull request/); open(); rmSync(file(later), { force: true })
})
test('the commit a job file names settles which of two the merge was', () => {
  const later = readyJob(p, { n: 8, board: '05' }); open(five, six); merged('05'); signOff(five, 'abcdef1'); onBoard(['05', 'J5', 'merged']); later.write(); appendFileSync(file(later), at('2099-01-09T01:00:00Z'))
  assert.equal(facts().before(six.branch), null, 'J8 is newer, has the same number and had begun by then'); assert.match(next(), /in J8 \(board 05\) is the pull request/); open()
})
test('another lane\'s end game is another session\'s', () => {
  const lane = join(p.records, 'foreman', 'ENDGAME-PENDING-B.md'); open(six); writeFileSync(lane, 'job: 05\nlane: B\n\n- [ ] board\n'); assert.equal(facts().before(six.branch), null); assert.doesNotMatch(next(), /end game of job 05/)
  merged('05'); assert.match(facts().before(six.branch), /^The end game of job 05 is still open: it owes board/); assert.match(next(), /^The end game of job 05 is still open, and owes: board/)
  open(five, six); merged('J5'); signOff(five); writeFileSync(lane, 'job: 05\nlane: B\n\n- [ ] board\n'); assert.match(facts().before(six.branch), /^The end game of job 05/, 'the record has its J-number, and the lock its number on the board'); writeFileSync(lane, 'job: 07\nlane: B\n\n- [ ] board\n'); onBoard(['05', 'J5', 'merged']); assert.equal(facts().before(six.branch), null)
  for (const text of ['', 'job:   \nlane: B\n\n- [ ] board\n']) { writeFileSync(lane, text); assert.match(facts().before(six.branch), /^The end game of \? is still open/, 'one that can\'t be read may be its own') }
  // a decision job of this commission has no merge, and its end game counts all the same
  open(five, six); change(five, '**Kind:** build', '**Kind:** decision'); signOff(five); writeFileSync(lane, 'job: 05\nlane: B\n\n- [ ] board\n'); assert.match(facts().before(six.branch), /^The end game of job 05/); rmSync(lane); open()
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
