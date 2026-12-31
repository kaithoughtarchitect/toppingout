// A merge waits for the method's own sequence: Topping Out's real progress script reads the papers of a real job.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { grantable, guardFacts, leftOut } from '../engine/crew.mjs'
import { project, readyJob, standIn, TOPPING } from './helpers.mjs'

const p = project()
after(() => p.done())
p.bind()
const owes = (over = {}, more = {}) => guardFacts(p.configure(over), { session_id: 's1' }).owes({ pr: 5, dir: p.records, ...more })
const CHARTER = join(p.records, p.charter), charter = readFileSync(CHARTER, 'utf8')
/** What the owner is shown before their go, in a project that has a repository on GitHub. */
const plan = () => { const folder = p.cfg.repos, g = grantable(p.configure({ repos: ['me/app'] }), 'demo'); p.configure({ repos: folder }); return g.plan.join('\n') }
/** The charter with these lines under "Steps left out", for one check. */
const with_ = (lines, check) => { writeFileSync(CHARTER, `${charter}\n## Steps left out\n\n${lines}\n\n## Check-in triggers\n\n- Greptile: "none"\n`); try { check() } finally { writeFileSync(CHARTER, charter) } }

const job = readyJob(p), readyAgain = () => p.configure({ gh: [process.execPath, join(p.top, 'gh-5.mjs')] })

test('without a job file there is nothing to go by', () => {
  job.lose('job'); assert.match(owes(), /No job file in foreman\/jobs\/ names the branch of PR #5 \(job-5-thing\).*work order 1/)
  p.put('foreman/jobs/JOB_other.md', '**J-number:** J5 · **Branch:** `job-5-thing-2`\n'); assert.match(owes(), /No job file/); rmSync(join(p.records, 'foreman/jobs/JOB_other.md')); job.write()
})
test('a job with every step done may merge', () => {
  assert.equal(owes(), null)
  assert.deepEqual(job.calls().at(-1), ['pr', 'view', '5', '--json', 'number,url,state,headRefName,headRefOid,changedFiles,files'])
  assert.equal(owes({}, { spec: 'me/app' }), null); assert.deepEqual(job.calls().at(-1).slice(0, 5), ['pr', 'view', '5', '--repo', 'me/app'])
})
test('each step that is missing is named, with what does it', () => {
  for (const [step, name] of [['gate-1', /the plan check, \/f-plancheck/], ['gate-2', /the gate 2 review, METHOD\.md §8/], ['lens', /the lens inspection, \/f-inspect/], ['independent', /the independent inspection, \/pack-review/], ['ledger', /the acceptance ledger, METHOD\.md §10/], ['greptile', /Greptile, \/f-greploop/]]) {
    job.lose(step); const why = owes()
    assert.match(why, /^J5 still owes/, step); assert.match(why, name); assert.equal(/before its merge: (.*)\. Do them now/.exec(why)[1].split('; ').length, 1, `only that one: ${why}`); job.write(step)
  }
  job.lose('lens', 'greptile'); const why = owes(); assert.match(why, /as this line: `- the lens inspection \(job 05\): <what it protects>\. The owner: "<their words>"`/)
  assert.ok(why.indexOf('/f-inspect') < why.indexOf('/f-greploop'), 'in the order of the method'); assert.match(why, /Only the owner can leave one out.*"Steps left out"/); job.write()
})
test('a paper that isn\'t finished, says fail, or is about older code is no pass', () => {
  p.put(job.paper.lens, '**result:** <pass | fail>\n'); assert.match(owes(), /the lens inspection.*no result line/)
  p.put(job.paper.independent, job.pass().replace('pass', 'fail')); job.write('lens'); assert.match(owes(), /the independent inspection.*says fail/); job.write()
  p.put(job.paper.greptile, job.pass(job.base)); assert.match(owes(), /Greptile.*checked at/); job.write()
  const led = join(p.records, job.paper.ledger), was = readFileSync(led, 'utf8'); writeFileSync(led, was.replace('| PASS |', '| PENDING (CI on the PR) |')); assert.match(owes(), /the acceptance ledger, METHOD\.md §10 \(1 row\(s\) still PENDING\)/); writeFileSync(led, was); assert.equal(owes(), null)
})
test('what merges is what was read', () => {
  const gh = standIn(p.top, 'gh-later', `() => ({ number: 5, headRefName: ${JSON.stringify(job.branch)}, headRefOid: "b".repeat(40), changedFiles: 1, files: [{ path: "src/a.ts" }] })`)
  assert.match(owes({ gh: gh.program }), new RegExp(`PR #5 is at bbbbbbb, and its branch here is at ${job.head.slice(0, 7)}`)); readyAgain()
})
test('a late repair waits for its own review', () => {
  const at = 'work-sessions/2026-01-10/JOB-5-FIX-REVIEW-1.md', say = (line) => p.put(at, `# J5: fix review 1\n\n${line}\n`)
  say(`Range ${job.base}..${job.head}, findings still open`); assert.match(owes(), /^J5 still owes, before its merge: the review of the last repairs, METHOD\.md §8 \(JOB-5-FIX-REVIEW-1\.md has no result line/)
  say(job.pass().replace('pass', 'fail')); assert.match(owes(), /the review of the last repairs.*says fail.*It is never left out/); say(job.pass()); assert.equal(owes(), null); rmSync(join(p.records, at))
})
test('papers that can\'t be compared with the code are no pass', () => {
  const at = join(p.records, job.paper.job), was = readFileSync(at, 'utf8')
  writeFileSync(at, was.replace(job.base, 'f'.repeat(40))); assert.match(owes(), /can't find the code of J5 here/); writeFileSync(at, was); assert.equal(owes(), null)
})
test('every job on the branch has to be ready, not only the first', () => {
  const other = 'foreman/jobs/JOB_2026-01-11_other-6.md'
  p.put(other, `# J6 (board 06): more\n\n**J-number:** J6 · **Board:** 06 · **Kind:** build\n**Size:** STANDARD\n**Inspections:** lens inspection: run\n**Branch:** \`${job.branch}\`\n**Base:** ${job.base}\n`)
  const why = owes(); assert.match(why, /^J6 still owes/); assert.match(why, /its template asks for/); rmSync(join(p.records, other)); assert.equal(owes(), null)
})
test('a small job skips the lens inspection only on the owner\'s word', () => {
  const at = join(p.records, job.paper.job), was = readFileSync(at, 'utf8'), bare = was.replace('STANDARD', 'QUICK (agreed at "go")').replace('lens inspection: run', 'lens inspection: SKIP (QUICK)'), small = bare.replace('SKIP (QUICK)', `SKIP (QUICK), QUICK check: no risky path at ${job.head}`)
  job.lose('lens'); writeFileSync(at, small); assert.match(owes(), /^J5 still owes, before its merge: the lens inspection, \/f-inspect \(the job file skips it/)
  for (const scope of ['every small job', 'QUICK jobs', 'job 5']) with_(`- The lens inspection (${scope}): fresh eyes on the code. The owner: "small ones can skip it"`, () => assert.equal(owes(), null, scope))
  // the check for risky paths is made on the final diff, and one made before a later change says nothing about it
  for (const old of [bare, small.replace(job.head, job.base), bare.replace('lens inspection: SKIP (QUICK) · ', '')]) { writeFileSync(at, old); with_('- The lens inspection (every small job): fresh eyes. The owner: "small ones can skip it"', () => assert.match(owes() ?? 'may merge', /the lens inspection, \/f-inspect \(a small job skips it once its diff is checked for risky paths at this very code \(METHOD\.md §4\)/)); with_('- The lens inspection (job 5): fresh eyes. The owner: "this one too"', () => assert.equal(owes(), null)) }
  const s = join(p.records, '.claude/skills/f-board/progress.mjs'), script = readFileSync(s, 'utf8'); writeFileSync(at, small); writeFileSync(s, script.replace('quick_check:', 'before_it:')); try { with_('- The lens inspection (every small job): fresh eyes. The owner: "small ones can skip it"', () => assert.match(owes() ?? 'may merge', /too old.*\/f-setup/)) } finally { writeFileSync(s, script) }
  // a small job whose diff turns out to touch a risky path runs it after all (METHOD.md §4), and its job file says so
  writeFileSync(at, bare.replace('SKIP (QUICK)', 'run (QUICK check: `.github/workflows/ci.yml`)')); with_('- The lens inspection (every small job): fresh eyes. The owner: "small ones can skip it"', () => assert.match(owes(), /the lens inspection, \/f-inspect \(no JOB-5-LENS-INSPECTION\.md\)/))
  with_('- The lens inspection (job 5): fresh eyes. The owner: "this one too"', () => assert.equal(owes(), null))
  writeFileSync(at, was); with_('- The lens inspection (every small job): fresh eyes. The owner: "small ones can skip it"', () => assert.match(owes(), /lens inspection/, 'this one isn\'t small'))
  writeFileSync(at, was.replace('lens inspection: run', 'lens inspection: SKIP')); assert.match(owes(), /the job file skips it/); writeFileSync(at, was); job.write()
})
test('a project without Greptile has no Greptile step', () => {
  job.lose('greptile'); p.put('foreman/REPO-PROFILE-app.md', '| Field | Value |\n|---|---|\n| PR review bot | `none` (the owner: "too dear") |\n'); assert.equal(owes(), null)
  assert.match(plan(), /Left out +Greptile \(the repo profile says none\)/)
  const text = readFileSync(join(p.records, 'foreman/REPO-PROFILE-app.md'), 'utf8'); rmSync(join(p.records, 'foreman/REPO-PROFILE-app.md')); assert.match(owes(), /Greptile/)
  p.put('REPO-PROFILE-app.md', text); assert.equal(owes(), null); assert.match(plan(), /Left out +Greptile \(the repo profile says none\)/, 'also where a repository of records keeps it')
  p.put('foreman/REPO-PROFILE-a.md', text.replace('none', 'Greptile')); assert.doesNotMatch(plan(), /Left out/, 'two products, and one has it'); for (const f of ['REPO-PROFILE-app.md', 'foreman/REPO-PROFILE-a.md']) rmSync(join(p.records, f)); job.write()
})
test('only a line with the owner\'s answer leaves a step out, for the jobs it names', () => {
  const read = (l) => leftOut(`# C\n\n## Steps left out\n\n${l}\n\n## End\n\n- Greptile (every job): x. The owner: "no"\n`)
  for (const l of ['- Greptile (every job): a second reader. The owner: "skip it"', '- **Greptile**: a second reader. The owner: “skip it”', '* /f-greploop (all jobs): x: «no»']) assert.deepEqual(read(l), [{ step: 'greptile', jobs: null }], l)
  for (const id of ['T2', '45a', '05', 'auth', 'a.1-b']) assert.deepEqual(read(`- The acceptance ledger (job ${id}): x. The owner: "y"`), [{ step: 'ledger', jobs: [id] }], `every number a board takes: ${id}`)
  for (const [scope, ids] of [['jobs T2 and 7', ['T2', '7']], ['jobs auth-1, auth-2', ['auth-1', 'auth-2']], ['jobs a.1-b, c.2-d and T-1', ['a.1-b', 'c.2-d', 'T-1']], ['jobs auth, billing, and x-and-y', ['auth', 'billing', 'x-and-y']], ['jobs 48; 52 & 37', ['48', '52', '37']]]) assert.deepEqual(read(`- Greptile (${scope}): x. The owner: "y"`), [{ step: 'greptile', jobs: ids }], scope)
  assert.deepEqual(read('- Greptile (job 48): x. The owner: "y"'), [{ step: 'greptile', jobs: ['48'] }]); assert.deepEqual(read('- The plan check, gate 1 (jobs 33, J48 and 45a): x. "y"'), [{ step: 'gate-1', jobs: ['33', 'J48', '45a'] }])
  for (const l of ['None.', '<None. Or one line for each step>', '- Greptile (every job): a second reader', '- The independent inspection (every job): x. The owner: "skip it"', '- The separate builder (job 5): x. The owner: "you do it"', '- Few papers: Greptile and the lens inspection too. The owner: "few papers"', '| Greptile | "skip it" |', '']) assert.deepEqual(read(l), [], l)
  for (const l of ['- Greptile\'s second and third round (every job): x. The owner: "keep it to one"', '- Greptile, more than one round: x. The owner: "one is enough"', '- Base-vs-head run 2 (every job): x. The owner: "no"', '- Greptile and the lens inspection (every job): x. The owner: "skip both"', '- The lens inspection of small jobs: x. The owner: "skip it"']) assert.deepEqual(read(l), [], `a part of a step, or two in one line, leaves none out: ${l}`)
  for (const [l, step] of [['Gate 1', 'gate-1'], ['`/f-plancheck`', 'gate-1'], ['The gate 2 review', 'gate-2'], ['Base-vs-head', 'base-vs-head'], ['The lens inspectors', 'lens'], ['The acceptance ledger', 'ledger'], ['The Greptile review', 'greptile']]) assert.deepEqual(read(`- ${l} (every job): x. The owner: "skip it"`), [{ step, jobs: null }], l)
  assert.deepEqual(read('- The lens inspection (small jobs): x. The owner: "y"'), [{ step: 'lens', jobs: 'QUICK' }])
  for (const scope of ['jobs 48 and the docs', 'job 48 for now', 'jobs except 48', 'every job except 48', 'most jobs', 'jobs without a page', 'when in a hurry']) assert.deepEqual(read(`- The lens inspection (${scope}): x. The owner: "y"`), [{ step: 'lens', jobs: [] }], `a limit it can't read lets nothing through: ${scope}`)
  assert.deepEqual(leftOut(readFileSync(join(TOPPING, 'templates', 'COMMISSION-CHARTER.md'), 'utf8')), [], 'the template as it comes leaves nothing out'); assert.deepEqual(read('- Greptile (<every job>): x. The owner: "<their answer>"'), [])
  assert.deepEqual(leftOut('# no such part\n- Greptile (every job): x. "y"'), []); assert.deepEqual(leftOut(null), [])
})
test('how many Greptile rounds there are is the owner\'s to say: one is enough, at 4 of 5 too, once what it found is dealt with', () => {
  const round = (line) => p.put(job.paper.greptile, `# J5: Greptile round 1 (f-greploop, on the open PR): adjudication\n\n${line}\nThe owner: "one round only for now"\n\nScore 4/5, one finding: accepted, repaired, the fix read by a fix review.\n`)
  round(job.pass()); assert.equal(owes(), null)
  round('**result:** <pass | fail>'); assert.match(owes(), /Greptile, \/f-greploop \(round 1 has no result line/, 'while its repair is still out')
  job.write(); assert.equal(owes(), null)
})
test('what the owner left out is not owed, and what they see before their go says so', () => {
  const G = '- Greptile (every job): a second reader on the open pull request. The owner: "skip it"'
  assert.match(plan(), /Each merge +waits for the plan check, the gate 2 review, base-vs-head \(instead of gate 2, where one session plans and builds\), the lens inspection, the independent inspection, the acceptance ledger, Greptile\n/); assert.doesNotMatch(plan(), /Left out/)
  assert.match(plan(), /After it +the job is closed before the next one goes on: the sign-off, the report, the next ticket and the research for it, the board and the handover/)
  assert.doesNotMatch(grantable(p.configure(), 'demo').plan.join('\n'), /Each merge/, 'nothing merges without a repository on GitHub')
  job.lose('greptile', 'lens')
  with_(G, () => { const why = owes(); assert.match(why, /lens inspection/); assert.doesNotMatch(why, /Greptile,/) })
  job.write('lens'); with_(G, () => assert.equal(owes(), null))
  for (const [jobs, ok] of [['job 5', true], ['job 05', true], ['job J5', true], ['jobs 4, 5', true], ['job 6', false], ['job J05x', false], ['the small jobs', false], ['every small job', false]]) with_(G.replace('every job', jobs), () => assert.equal(owes() === null, ok, jobs))
  job.write(); job.lose('independent'); with_('- The independent inspection (every job): another company\'s eyes. The owner: "skip it"', () => assert.match(owes(), /the independent inspection, \/pack-review/)); job.write()
  writeFileSync(CHARTER, `${charter}\n## Steps left out\n\n${G}\n- The lens inspection (job 5): x. The owner: "y"\n`); p.git('add', p.charter); p.git('commit', '-qm', 'charter'); const c = p.json(p.record), was = JSON.stringify(c); c.charter.commit = p.git('rev-parse', '--short=9', 'HEAD'); writeFileSync(p.record, JSON.stringify(c))
  assert.match(plan(), /Each merge +waits for the plan check, the gate 2 review, base-vs-head \(.*\), the lens inspection, the independent inspection, the acceptance ledger\n.*Left out +Greptile \(every job\), the lens inspection \(job 5\)/); assert.doesNotMatch(plan(), /Not clear/)
  writeFileSync(CHARTER, `${charter}\n## Steps left out\n\n- The lens inspection (every job except 48): x. The owner: "y"\n`); p.git('commit', '-qam', 'charter'); const again = p.json(p.record); again.charter.commit = p.git('rev-parse', '--short=9', 'HEAD'); writeFileSync(p.record, JSON.stringify(again))
  assert.match(plan(), /Not clear +the lens inspection: the guard can't read for which jobs the charter leaves it out, so it stays in/); assert.doesNotMatch(plan(), /Left out/); p.git('reset', '-q', '--soft', 'HEAD~1')
  p.git('reset', '-q', '--soft', 'HEAD~1'); p.git('restore', '--staged', p.charter); writeFileSync(CHARTER, charter); writeFileSync(p.record, was)
})
test('a decision job has no merge', () => {
  const at = join(p.records, job.paper.job), was = readFileSync(at, 'utf8'); writeFileSync(at, was.replace('**Kind:** build', '**Kind:** decision')); assert.match(owes(), /J5 is a decision job/); writeFileSync(at, was); assert.equal(owes(), null)
})
test('a pull request that holds only records owes nothing', () => {
  const gh = (files, changed = files.length) => standIn(p.top, `gh-r${changed}${files.length}${files[0].length}`, `() => ({ number: 7, url: ${JSON.stringify(`${p.origin}/pull/7`)}, headRefName: "records", headRefOid: "c".repeat(40), changedFiles: ${changed}, files: ${JSON.stringify(files.map((path) => ({ path })))} })`).program
  assert.equal(owes({ gh: gh(['foreman/projects/x/BOARD.json', 'work-sessions/a.md']) }), null)
  for (const [files, n] of [[['foreman/a.md', 'src/a.ts']], [['foreman/tool.py']], [['foreman/a.md'], 101]]) assert.match(owes({ gh: gh(files, n) }), /No job file/, String(files))
  readyAgain()
})
test('where the records have a repository of their own, a pull request of the product is never only records', () => {
  const app = join(p.top, 'product'), git = (...a) => { const r = spawnSync('git', ['-C', app, ...a], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr) }; mkdirSync(app); git('init', '-q'); git('remote', 'add', 'origin', 'https://github.com/me/app.git')
  const at = (url) => standIn(p.top, `gh-two-${url.length}`, `() => ({ number: 8, url: ${JSON.stringify(url)}, headRefName: "job-9-auth", headRefOid: "d".repeat(40), changedFiles: 1, files: [{ path: "foreman/auth.md" }] })`).program, gh = at('https://github.com/me/app/pull/8')
  p.git('remote', 'add', 'product', 'https://github.com/me/app.git')                // the product's address in the records' own folder doesn't make it theirs
  for (const dirs of [['.'], ['foreman', 'work-sessions']]) {
    for (const from of [{ dir: app }, { dir: p.records, spec: 'me/app' }, { dir: p.records }]) assert.match(owes({ gh, records_dirs: dirs }, { pr: 8, ...from }) ?? 'may merge', /No job file/, JSON.stringify([dirs, from]))
    assert.equal(owes({ gh: at(`${p.origin}/pull/8`), records_dirs: dirs }, { pr: 8, dir: p.records }), null, 'one of the records\' own')
  }
  p.git('remote', 'remove', 'product')
  p.configure({ records_dirs: ['foreman', 'work-sessions'] }); readyAgain()
})
test('what it can\'t find out is a refusal, never a pass', () => {
  assert.match(owes({ gh: ['no-such-program'] }), /couldn't look up PR #5/); assert.match(owes({ gh: ['no-such-program'] }, { pr: null, head: job.head }), /couldn't look up the pull request of this commit/); readyAgain()
  assert.match(owes({}, { pr: null, head: '$H' }), /commit's own id/)
  for (const said of ['{ error: "unavailable" }', '[null]', '[]', 'null']) assert.match(owes({ gh: standIn(p.top, `gh-odd${said.length}`, `() => (${said === 'null' ? '"null"' : said})`).program }, { pr: null, head: job.head }), /couldn't look up the pull request of this commit/, said); readyAgain()
  const s = join(p.records, '.claude/skills/f-board/progress.mjs')
  renameSync(s, `${s}.off`); try { assert.match(owes(), /\/f-setup/) } finally { renameSync(`${s}.off`, s) }
  const was = readFileSync(s, 'utf8'); writeFileSync(s, 'console.error("broken"); process.exit(3)\n'); try { assert.match(owes(), /steps of J5 can't be read.*broken/) } finally { writeFileSync(s, was) }
  assert.equal(owes(), null)
})
test('the papers as the templates give them: empty they pass nothing, filled in they pass', () => {
  const was = Object.fromEntries(Object.values(job.paper).map((f) => [f, readFileSync(join(p.records, f), 'utf8')])), raw = (f) => readFileSync(join(TOPPING, f), 'utf8')
  const fill = (f, ...pairs) => pairs.reduce((t, [a, b]) => { assert.ok(t.includes(a), `${f} still has: ${a}`); return t.replaceAll(a, b) }, raw(f))
  const adjudication = (kind) => fill('templates/ADJUDICATION.md', ['# J<N>: <the lens inspection (f-inspect) | the independent inspection (xreview) | Greptile round <n> (f-greploop, on the open PR)>', `# J5: ${kind}`], ['<pass | fail>', 'pass'], ['<the full head sha once this round\'s accepted fixes are in and reviewed>', job.head])
  const header = [['J<n>', 'J5'], ['<NN>', '05'], ['**Branch:** <branch>', `**Branch:** ${job.branch}`], ['**Target repo:** <path>', `**Target repo:** ${p.records}`], ['<full sha> (`git', `${job.base} (\`git`], ['<full sha, filled at Phase 7>', job.head]]
  const filled = {
    'gate-1': fill('templates/PLAN.md', ['J<N>', 'J5'], ['<f-plancheck writes its `**gate: plancheck**, …` line here,', '**gate: plancheck**, two readers, no findings\n\n<'], ['**result:** <pass | fail>', '**result:** pass']),
    'gate-2': fill('templates/GATE2-REVIEW.md', ['J<N>', 'J5'], ['<pass | fail>', 'pass'], ['<the full head sha this review read>', job.head]),
    lens: adjudication('the lens inspection (f-inspect)'), independent: adjudication('the independent inspection (xreview)'), greptile: adjudication('Greptile round 1 (f-greploop, on the open PR)'),
    ledger: fill('templates/ACCEPTANCE-LEDGER.md', ['`<full sha>` on `<branch>`', `\`${job.head}\` on \`${job.branch}\``]).replace(/^\| R1 \|.*$/m, '| R1 | P1 | it works | PASS | executed test | t |').replace(/^\| VP1 \|.*$/m, '| VP1 | P1 | it holds | PASS | probe | p |').replace(/^\| (Speed|Security|Privacy|Cost) \|.*$/gm, '| $1 | not touched: a text | |')
  }
  const forms = { STANDARD: raw('foreman/templates/JOB-STANDARD.md'), 'MASTER BUILDER': raw('foreman/templates/JOB-MASTER-BUILDER.md') }
  // a paper is found by the job's J-number: a template that names it by the board's number sends it where nothing looks
  for (const f of ['foreman/templates/JOB-STANDARD.md', 'foreman/templates/JOB-QUICK.md', 'foreman/templates/JOB-MASTER-BUILDER.md', 'templates/WORK-ORDER-1-SETUP.txt']) assert.deepEqual(raw(f).match(/JOB-<NN>-[A-Z0-9-]+/g), null, f)
  for (const [size, form] of Object.entries(forms)) {
    for (const [a] of header) assert.ok(form.includes(a), `${size} still has: ${a}`)
    p.put(job.paper.job, header.reduce((t, [a, b]) => t.replaceAll(a, b), form).replaceAll('red-at-head-only <n> at `<sha>`', `red-at-head-only 0 at \`${job.head}\``))
    for (const [step, text] of Object.entries(filled)) p.put(job.paper[step], text)
    if (size !== 'STANDARD') job.lose('gate-2')
    assert.equal(owes(), null, size)
  }
  p.put(job.paper['gate-1'], raw('templates/PLAN.md')); for (const s of ['lens', 'independent', 'greptile']) p.put(job.paper[s], raw('templates/ADJUDICATION.md')); p.put(job.paper.ledger, raw('templates/ACCEPTANCE-LEDGER.md')); p.put(job.paper.job, header.reduce((t, [a, b]) => t.replaceAll(a, b), forms['MASTER BUILDER']))
  assert.equal(/before its merge: (.*)\. Do them now/.exec(owes())[1].split('; ').length, 6)
  for (const [f, t] of Object.entries(was)) p.put(f, t); assert.equal(owes(), null)
})
test('landing a proven commit looks its pull request up by that commit', () => {
  const gh = standIn(p.top, 'gh-list', `(a) => (a[1] === 'list' ? [{ number: 5, headRefName: ${JSON.stringify(job.branch)}, headRefOid: ${JSON.stringify(job.head)}, changedFiles: 1, files: [{ path: 'src/a.ts' }] }] : { err: 'no' })`)
  assert.equal(owes({ gh: gh.program }, { pr: null, head: job.head }), null)
  assert.match(owes({ gh: gh.program }, { pr: null, head: job.base }), /Land the very commit its pull request is at/, 'a commit of the job that isn\'t its last')
  assert.deepEqual(gh.calls().at(-1).slice(0, 6), ['pr', 'list', '--state', 'all', '--search', job.base]); readyAgain()
})
