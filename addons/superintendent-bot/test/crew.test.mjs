import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { alive, charterCell, guardFacts, hosted, loadConfig, mergingReads, newerSession, openRecord, plansNow, productFiles, repoId, turnNow, writeJson, writeState } from '../engine/crew.mjs'
import { project, slash, standIn } from './helpers.mjs'

const p = project()
after(() => p.done())
const facts = (over = {}, session = 's1') => guardFacts(p.configure(over), { session_id: session })
const set = (change) => { const c = p.json(p.record); change(c); writeFileSync(p.record, JSON.stringify(c)) }
const keep = readFileSync(p.record, 'utf8')
const reset = () => { writeFileSync(p.record, keep); rmSync(join(p.home, 'open.json'), { force: true }); p.bind() }

test('the grant', () => {
  assert.match(facts().grant().why, /isn't bound/)
  p.bind()
  assert.deepEqual(facts().grant(), { ok: true, slug: 'demo' })
  assert.match(facts({}, 's2').grant().why, /isn't bound/)
  p.bind('s1', 'fffffff')
  assert.match(facts().grant().why, /names commit fffffff/)
  for (const [change, why] of [[(c) => { c.state = 'ready' }, /Record the owner's grant/], [(c) => { c.closed = { met: true } }, /closed/], [(c) => { c.amend = { commit: 'abcdef1' } }, /waits for the owner's go/],
    [(c) => { c.waiting.push({ id: 4, kind: 'stop', text: 'paused' }) }, /stopped for the owner \(item 4: paused\)/], [(c) => { c.version = 9 }, /version 9/], [(c) => { c.charter.commit = p.commit.slice(0, 7) + '00000'; }, /names commit|record names/]]) {
    reset(); set(change)
    const g = facts().grant()
    assert.equal(g.ok, false); assert.match(g.why, why)
  }
  reset(); set((c) => { c.waiting.push({ id: 5, kind: 'call', text: 'x' }) })
  assert.ok(facts().grant().ok, 'an open call holds nothing else back')
  reset()
  const f = join(p.records, p.charter), was = readFileSync(f, 'utf8')
  writeFileSync(f, was + 'one more line\n')
  assert.match(facts().grant().why, /differs from the commit the owner granted/)
  writeFileSync(f, was)
  p.bind('s1', 'abcdef123'); set((c) => { c.charter.commit = 'abcdef123' })
  assert.match(facts().grant().why, /couldn't compare/)
  reset(); writeFileSync(p.record, '{ broken')
  assert.match(facts().grant().why, /can't be read/)
  reset()
})

test('only this project\'s repository', () => {
  const f = facts()
  assert.equal(f.elsewhere({ dir: p.records }), null)
  assert.equal(f.elsewhere({ dir: p.records, remote: 'origin' }), null)
  assert.equal(f.elsewhere({ remote: p.origin }), null)
  assert.match(f.elsewhere({ dir: p.records, remote: 'upstream' }), /no remote called upstream/)
  assert.match(f.elsewhere({ dir: p.top }), /has no remote, so/)
  assert.match(f.elsewhere({ dir: p.top, remote: 'origin' }), /no remote called origin/)
  assert.match(f.elsewhere({}), /which folder/)
  assert.match(f.elsewhere({ spec: 'you/app' }), /goes to you\/app/)
  assert.match(f.elsewhere({ spec: '$R' }), /Write the repository out/)
  assert.match(f.elsewhere({ remote: 'https://github.com/you/app.git' }), /goes to you\/app/)
  assert.equal(facts({ repos: ['Me/App'] }).elsewhere({ spec: 'me/app' }), null)
  assert.match(facts({ repos: [] }).elsewhere({ dir: p.records }), /no remote repository/)
  facts({ repos: [repoId(p.origin)] })
  // the name of the remote doesn't matter, only where each one goes
  p.git('remote', 'rename', 'origin', 'gh'); assert.equal(f.elsewhere({ dir: p.records }), null); assert.equal(f.elsewhere({ dir: p.records, gh: true }), null)
  p.git('remote', 'add', 'other', 'https://github.com/you/app'); assert.match(f.elsewhere({ dir: p.records }), /remotes of other projects too.*git push <remote>/); assert.match(f.elsewhere({ dir: p.records, gh: true }), /gh pr merge <number> --repo/)
  assert.equal(f.elsewhere({ dir: p.records, remote: 'gh' }), null); assert.match(f.elsewhere({ dir: p.records, remote: 'other' }), /goes to you\/app/)
  p.git('remote', 'remove', 'other'); p.git('remote', 'set-url', '--add', '--push', 'gh', p.origin); p.git('remote', 'set-url', '--add', '--push', 'gh', 'https://github.com/you/app')
  assert.match(f.elsewhere({ dir: p.records, remote: 'gh' }), /goes to you\/app/, 'one remote, two places'); p.git('config', '--unset-all', 'remote.gh.pushurl'); p.git('remote', 'rename', 'gh', 'origin')
  process.env.GH_REPO = 'you/app'; try { assert.match(f.elsewhere({ dir: p.records, gh: true }), /goes to you\/app/); assert.equal(f.elsewhere({ dir: p.records }), null, 'git doesn\'t read it') } finally { delete process.env.GH_REPO }
})
test('repository names', () => {
  for (const u of ['https://github.com/Me/App.git', 'https://x:y@github.com/me/app', 'git@github.com:me/app.git', 'ssh://git@github.com:22/me/app/', 'me/app', 'github.com/me/app']) assert.equal(repoId(u), 'me/app', u)
  assert.equal(repoId('C:\\a b\\Origin.git'), 'c:/a b/origin')
  for (const [repos, is] of [[['https://github.com/Me/App.git'], true], [['me/app'], true], [['c:/a b/origin', 'me/app'], true], [['c:/a b/origin'], false], [['/srv/git/app'], false], [['../origin'], false], [[], false], [undefined, false]]) assert.equal(hosted({ repos }), is, String(repos))
})

test('a held PR', () => {
  reset(); set((c) => { c.waiting.push({ id: 6, kind: 'held', job: '7', pr: { number: 42, url: 'https://github.com/me/app/pull/42' } }) })
  assert.match(facts().held({ pr: 42 }), /#42 is held.*item 6/)
  assert.equal(facts().held({ pr: 41 }), null)
  assert.match(facts().held({ head: '$H' }), /commit's own id/)
  assert.match(facts().held({ head: 'abcdef1' }), /couldn't look up PR #42/)
  const gh = standIn(p.top, 'gh', '() => "abcdef1234567890"')
  assert.match(facts({ gh: gh.program }).held({ head: 'abcdef1' }), /#42 is held/)
  assert.equal(facts().held({ head: '1234567' }), null)
  assert.deepEqual(gh.calls()[0], ['pr', 'view', 'https://github.com/me/app/pull/42', '--json', 'headRefOid', '--jq', '.headRefOid'])
  facts({ gh: ['no-such-program'] }); reset()
  assert.equal(facts().held({ head: '$H' }), null)
})

test('what the charter says of an act', () => {
  const merging = (row) => charterCell(`| Act | Here |\n|---|---|\n${row}\n| The merge waits for the reviewer | "one round" |\n| A finding put off holds the merge | "x" |`, 'merging')
  for (const row of ['| Merging each job, after every gate and review | covered |', '| **Merging each job** | **Covered**: yes |', '| **Act 1, second half: merging each job** | **covered**, as the goal covers it |', '| Merge each job | covered: "merges after your own check with green checks" |', '| Merging jobs | covered (there is none) |', '| Merges | covered | x |']) assert.equal(merging(row), null, row)
  for (const [row, cell] of [['| Merging each job, after every gate and review | narrowed: "hold every merge for me" |', 'narrowed: "hold every merge for me"'], ['| Merging each job | |', 'left blank'], ['| Merging | covered, except the payment jobs |', 'covered, except the payment jobs'], ['| Merge each job | covered (but hold J9 for me) |', 'covered (but hold J9 for me)'],
    ['| Merging jobs | **covered** only after I have looked |', 'covered only after I have looked'], ['| Act 1: merging each job | mine |', 'mine'], ['no such row', 'nothing is said about merging'], ['| Merging each job | covered |\n| Merging job 9 | never |', 'never']]) assert.equal(merging(row), cell, row)
  // an owner who takes the asking away covers the merge; every other limit in the same row still counts
  for (const words of ['no need ask, i just want to use it, you are the one who has to  merge', 'no need to ask me', "you don't need to ask", 'dont ask me again, merge when green', 'do not ask, just merge', "you needn't ask me"]) assert.equal(merging(`| Merging each job, the risky one too | covered: "You merge when the checks are green." For the risky one the owner first kept the merge, then gave it over: "${words}" |`), null, words)
  for (const words of ['no need to ask, except for the payment job', "don't ask, but hold J9", 'ask me first', "don't merge without asking me", "don't merge J9", 'you cant merge J9', "do not ask me: I'll say when, never before", 'never merge, no need to ask']) assert.equal(merging(`| Merging | covered: "${words}" |`), `covered: "${words}"`, words)
  const of = (act, row) => charterCell(row, act)
  assert.equal(of('records', '| The records pushes `METHOD.md` §10 makes | covered |'), null); assert.equal(of('records', '| The records pushes | narrowed: "ask me" |'), 'narrowed: "ask me"'); assert.equal(of('records', '| Pushing the records | no |'), 'no'); assert.equal(of('records', '| Act 7: the records pushes | covered until May |'), 'covered until May'); assert.equal(of('records', 'x'), null)
  const row = '| Pushing the feature branch, opening the PR, Greptile rounds 1 to 3 |'
  assert.equal(of('feature', `${row} covered |`), null); assert.equal(of('feature', `${row} narrowed: "Greptile only where money is at risk" |`), null, 'the limit is about another act in the row'); assert.equal(of('feature', `${row} narrowed: "ask before each push" |`), 'narrowed: "ask before each push"'); assert.equal(of('feature', '| Act 1, first half: pushing the feature branch | covered, but never push on Fridays |'), 'covered, but never push on Fridays')
  assert.equal(of('feature', '| Pushing the records | no push |'), null)
})
test('a charter that keeps merging for the owner', () => {
  assert.equal(facts().narrowed({ pr: 5 }), null); assert.equal(mergingReads(p.cfg, 'demo'), 'covered by the grant')
  const f = join(p.records, p.charter), was = readFileSync(f, 'utf8')
  writeFileSync(f, was.replace(/covered:.*\|/, 'narrowed: "hold every merge" |'))
  assert.match(facts().narrowed({ pr: 5 }), /keeps merging for the owner \("narrowed: "hold every merge""\)/)
  mkdirSync(join(p.home, 'log'), { recursive: true })
  const log = join(p.home, 'log', 'guard.jsonl')
  const line = (o) => JSON.stringify({ act: 'answer', slug: 'demo', pr: 5, ...o }) + '\n'
  writeFileSync(log, line({ pr: 6 }) + line({ slug: 'other' }) + line({ deny: 'no' }) + line({ act: 'merge' }))
  assert.match(facts().narrowed({ pr: 5 }), /keeps merging/)
  writeFileSync(log, line({}))
  assert.equal(facts().narrowed({ pr: 5 }), null)
  const gh = standIn(p.top, 'gh2', '() => [{ number: 5, headRefOid: "abcdef1234567890" }]')
  assert.equal(facts({ gh: gh.program }).narrowed({ head: 'abcdef1' }), null)
  facts({ gh: ['no-such-program'] })
  assert.match(facts().narrowed({ head: 'abcdef1' }), /keeps merging/)
  assert.equal(mergingReads(p.cfg, 'demo'), 'for the owner, PR by PR ("narrowed: "hold every merge"")'); assert.match(mergingReads(p.cfg, 'none'), /can't be told/)
  // a push the charter keeps for the owner takes one answer each time
  writeFileSync(f, `${was}\n| The records pushes | narrowed: "ask me" |\n| Pushing the feature branch | covered |\n`); const push = (o) => JSON.stringify({ slug: 'demo', ...o }) + '\n'
  writeFileSync(log, ''); assert.match(facts().keeps('records'), /pushing records for the owner \("narrowed: "ask me""\).*wait call/); assert.equal(facts().keeps('feature'), null)
  writeFileSync(log, push({ act: 'answer', kind: 'call' })); assert.equal(facts().keeps('records'), null)
  writeFileSync(log, push({ act: 'answer', kind: 'held' }) + push({ act: 'answer', kind: 'call', deny: 'no' }) + push({ act: 'answer', kind: 'call', slug: 'other' })); assert.ok(facts().keeps('records'))
  writeFileSync(log, push({ act: 'answer', kind: 'call' }) + push({ act: 'push' }) + push({ act: 'push-records', deny: 'no' })); assert.equal(facts().keeps('records'), null); writeFileSync(log, push({ act: 'answer', kind: 'call' }) + push({ act: 'push-records' })); assert.ok(facts().keeps('records'))
  writeFileSync(f, was); writeFileSync(log, '')
})

test('what a push to main would carry', () => {
  p.git('checkout', '-q', '-b', 'work')
  p.put('foreman/jobs/JOB-1.md', 'UNIT 2026-01-10T02:00:00Z | done\n'); p.git('add', '-A'); p.git('commit', '-qm', 'records')
  const f = facts()
  assert.equal(f.branch(p.records), 'work')
  assert.deepEqual(f.outgoing(p.records, 'origin', 'main', 'HEAD'), { ok: true, product: [] })
  p.put('src/b.ts', 'x\n'); p.git('add', '-A'); p.git('commit', '-qm', 'product')
  assert.deepEqual(f.outgoing(p.records, 'origin', 'main', 'HEAD').product, ['src/b.ts'])
  assert.deepEqual(f.outgoing(p.records, 'origin', 'main', 'HEAD~1').product, [])
  assert.match(f.outgoing(p.records, 'origin', 'main', '$SHA').why, /write its id/)
  assert.match(f.outgoing(p.records, 'origin', 'nope', 'HEAD').why, /origin has no branch called nope/); assert.match(f.outgoing(p.records, 'nowhere', 'main', 'HEAD').why, /nowhere didn't say where main is now: ./); assert.equal(f.outgoing(p.records, 'origin', 'main', 'no-such-commit').ok, false)
  p.git('checkout', '-q', '-b', 'names', 'main')
  p.put('foreman/jobs/JOB-2-reseñas de Ana\u2019s.md', 'x\n'); p.git('add', '-A'); p.git('commit', '-qm', 'an accent, a space and a curly apostrophe')
  assert.deepEqual(f.outgoing(p.records, 'origin', 'main', 'HEAD').product, [])
  p.git('mv', 'src/a.ts', 'foreman/old-a.md'); p.git('commit', '-qm', 'a product file moved into the records')
  assert.deepEqual(f.outgoing(p.records, 'origin', 'main', 'HEAD').product, ['src/a.ts'])
  p.git('checkout', '-q', '--detach'); assert.equal(f.branch(p.records), null)
  p.git('checkout', '-q', 'main')
  assert.deepEqual(productFiles(['foreman/a.md', 'foreman/test-adapter.sh', 'work-sessions/x.py', 'foremanx/a.md', 'README.md'], ['foreman', 'work-sessions']), ['foreman/test-adapter.sh', 'work-sessions/x.py', 'foremanx/a.md', 'README.md'])
  assert.deepEqual(productFiles(['foreman', 'foreman/jobs', 'src', ''], ['foreman']), ['src', ''])
  assert.deepEqual(productFiles(['a.ts'], ['.']), [])
})
test('records in a repository of their own: the product has none, wherever its files are', () => {
  const app = join(p.top, 'product'), far = join(p.top, 'product.git'), at = (dir, ...a) => { const r = spawnSync('git', ['-C', dir, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', ...a], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr) }
  for (const d of [far, app]) mkdirSync(join(d, 'foreman'), { recursive: true })
  at(far, 'init', '-q', '--bare', '-b', 'main'); at(app, 'init', '-q', '-b', 'main'); writeFileSync(join(app, 'a.ts'), 'a\n'); at(app, 'add', '-A'); at(app, 'commit', '-qm', 'a'); at(app, 'remote', 'add', 'origin', far); at(app, 'push', '-q', 'origin', 'main')
  for (const f of ['auth.ts', 'foreman/x.md']) writeFileSync(join(app, f), 'x\n'); at(app, 'add', '-A'); at(app, 'commit', '-qm', 'product')
  for (const dirs of [['.'], ['foreman', 'work-sessions']]) for (const remote of ['origin', far]) assert.deepEqual(facts({ records_dirs: dirs }).outgoing(app, remote, 'main', 'HEAD').product, ['auth.ts', 'foreman/x.md'], `${dirs} ${remote}`)
  // nothing fetched yet, and the product's address is called origin: it can't be told which is the records' own, so none is
  p.git('remote', 'rename', 'origin', 'papers'); p.git('update-ref', '-d', 'refs/remotes/papers/main'); p.git('remote', 'add', 'origin', far); assert.deepEqual(facts({ records_dirs: ['.'] }).outgoing(app, 'origin', 'main', 'HEAD').product, ['auth.ts', 'foreman/x.md'])
  p.git('remote', 'remove', 'origin'); p.git('remote', 'rename', 'papers', 'origin'); p.git('fetch', '-q', 'origin')
  p.git('remote', 'add', 'product', far); p.git('fetch', '-q', 'product'); assert.deepEqual(facts({ records_dirs: ['.'] }).outgoing(app, 'origin', 'main', 'HEAD').product, ['auth.ts', 'foreman/x.md'], 'its address among the records\' remotes doesn\'t make it theirs')
  p.git('checkout', '-q', '-b', 'own'); p.put('anything.py', 'x\n'); p.git('add', '-A'); p.git('commit', '-qm', 'records'); assert.deepEqual(facts({ records_dirs: ['.'] }).outgoing(p.records, 'origin', 'main', 'HEAD').product, [])
  p.git('checkout', '-q', 'main'); p.git('branch', '-q', '-D', 'own'); p.git('remote', 'remove', 'product'); facts({ records_dirs: ['foreman', 'work-sessions'] })
  // land_tested.sh names a commit, and only the product's repository knows its pull request
  const gh = standIn(p.top, 'gh-there', `(a) => (!process.cwd().endsWith('product') ? { err: 'no such pull request here' } : a[1] === 'list' ? [{ number: 5, headRefOid: 'fffffff234567890' }, { number: 8, headRefOid: 'abcdef1234567890' }] : 'abcdef1234567890')`)
  reset(); set((c) => { c.waiting.push({ id: 6, kind: 'held', job: '7', pr: { number: 42 } }) }); assert.match(facts({ gh: gh.program }).held({ head: 'abcdef1', dir: app }), /#42 is held/); reset()
  const f = join(p.records, p.charter), was = readFileSync(f, 'utf8'); writeFileSync(f, was.replace(/covered:.*\|/, 'narrowed: "hold every merge" |')); mkdirSync(join(p.home, 'log'), { recursive: true }); const log = join(p.home, 'log', 'guard.jsonl'), old = existsSync(log) ? readFileSync(log, 'utf8') : ''
  // the search also finds the pull request this commit was built on, and the owner's yes to that one is no yes to this one
  const say = (n) => writeFileSync(log, `${JSON.stringify({ act: 'answer', slug: 'demo', pr: n })}\n`); say(5); assert.match(facts().narrowed({ head: 'abcdef1', dir: app }) ?? 'may merge', /keeps merging/); say(8); assert.equal(facts().narrowed({ head: 'abcdef1', dir: app }), null);
  // one that was closed and opened again under a new number, and two that are open: the same commit, and not the same pull request
  const two = (name, a, b) => standIn(p.top, name, `() => [{ number: 5, state: '${a}', headRefOid: 'abcdef1234567890' }, { number: 8, state: '${b}', headRefOid: 'abcdef1234567890' }]`).program, may = (g, n) => { say(n); return facts({ gh: g }).narrowed({ head: 'abcdef1', dir: app }) === null }
  const again = two('gh-again', 'CLOSED', 'OPEN'), both = two('gh-both', 'OPEN', 'OPEN'); assert.deepEqual([may(again, 5), may(again, 8), may(both, 5), may(both, 8)], [false, true, false, false])
  writeFileSync(log, old); writeFileSync(f, was); facts({ gh: ['no-such-program'] })
})
test('against main as the remote has it now, not as it was last fetched', () => {
  const other = join(p.top, 'other'), at = (dir, ...a) => { const r = spawnSync('git', ['-C', dir, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', ...a], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr); return r.stdout.trim() }
  at(p.top, 'clone', '-q', p.origin, other)
  // somebody else pushed: that commit is fetched to compare with, and no branch of ours moves
  writeFileSync(join(other, 'theirs.ts'), 'x\n'); at(other, 'add', '-A'); at(other, 'commit', '-qm', 'theirs'); at(other, 'push', '-q', 'origin', 'main')
  const was = p.git('rev-parse', 'origin/main'); p.git('checkout', '-q', '-b', 'later'); p.put('foreman/late.md', 'x\n'); p.git('add', '-A'); p.git('commit', '-qm', 'late')
  assert.deepEqual(facts().outgoing(p.records, 'origin', 'main', 'HEAD'), { ok: true, product: [] }); assert.equal(p.git('rev-parse', 'origin/main'), was); assert.equal(existsSync(join(p.records, '.git', 'FETCH_HEAD')) && /theirs/.test(readFileSync(join(p.records, '.git', 'FETCH_HEAD'), 'utf8')), false)
  // the owner took main back: what is still here must not go up again
  p.git('fetch', '-q', 'origin'); p.git('merge', '-q', '--no-edit', 'origin/main'); at(other, 'push', '-q', '-f', 'origin', `${was}:main`)
  assert.deepEqual(facts().outgoing(p.records, 'origin', 'main', 'HEAD').product, ['theirs.ts'])
  p.git('checkout', '-q', 'main')
})
test('and with what the same line adds and commits first', () => {
  const add = (paths, more = {}) => facts().outgoing(p.records, 'origin', 'main', 'HEAD', { paths: paths.map((x) => (typeof x === 'string' ? { dir: p.records, path: x } : x)), commits: true, ...more })
  assert.deepEqual(add(['foreman/a.md', 'foreman', slash(join(p.records, 'foreman/b.md'))]).product, []); assert.deepEqual(add(['src/new.ts', 'README.md']).product, ['src/new.ts', 'README.md'])
  assert.deepEqual(add([{ dir: join(p.records, 'foreman'), path: 'c.md' }, { dir: join(p.records, 'foreman'), path: '../src/a.ts' }]).product, ['src/a.ts']); assert.deepEqual(add(['foreman/tool.sh']).product, ['foreman/tool.sh'])
  for (const x of ['$F', ':(top)src']) assert.match(add([x]).why, /can't read which file/)
  assert.match(add([{ dir: null, path: 'foreman/a.md' }]).why, /can't read which file/)
  p.put('src/staged.ts', 'x\n'); p.git('add', 'src/staged.ts'); assert.deepEqual(add([]).product, ['src/staged.ts']); assert.deepEqual(add([], { commits: false }).product, []); p.git('reset', '-q', '--hard')
  // what is added in another worktree goes to that one's branch
  const wt = join(p.top, 'wt'); p.git('worktree', 'add', '-q', '-b', 'job-9', wt)
  assert.deepEqual(add([{ dir: wt, path: 'src/a.ts' }]).product, []); assert.deepEqual(facts().outgoing(p.records, 'origin', 'main', 'main', { paths: [{ dir: wt, path: 'src/a.ts' }] }).product, []); assert.deepEqual(facts().outgoing(p.records, 'origin', 'main', 'job-9', { paths: [{ dir: wt, path: 'src/a.ts' }] }).product, ['src/a.ts'])
  p.git('worktree', 'remove', '--force', wt)
})
test('tags, and settings that send a push elsewhere', () => {
  p.git('tag', 'v1'); p.git('tag', 'both'); p.git('branch', 'both'); assert.deepEqual(['v1', 'both', 'main', 'nope'].map((n) => facts().isTag(p.records, n)), [true, false, false, false])
  const look = (key, value, remote = 'origin', how = { loose: true, tags: true }) => { p.git('config', key, value); try { return facts().settings(p.records, remote, how) } finally { p.git('config', '--unset-all', key) } }
  assert.equal(facts().settings(p.records, 'origin', { loose: true, tags: true }), null)
  for (const [k, v] of [['push.default', 'upstream'], ['push.default', 'matching'], ['remote.origin.push', 'refs/heads/*:refs/heads/main'], ['remote.origin.mirror', 'true']]) { assert.match(look(k, v), /decides where a push goes/, `${k}=${v}`); assert.equal(look(k, v, 'origin', { loose: false }), null) }
  for (const [k, v] of [['push.default', 'simple'], ['push.default', 'current'], ['remote.origin.mirror', 'false'], ['remote.pushDefault', 'origin'], ['push.followTags', 'false']]) assert.equal(look(k, v, null), null, `${k}=${v}`)
  for (const k of ['remote.pushDefault', 'branch.main.pushRemote']) { assert.match(look(k, 'https://github.com/you/app', null), /decides where/); assert.equal(look(k, 'https://github.com/you/app'), null) }
  assert.match(look('push.followTags', 'true', 'origin', { loose: false, tags: true }), /tags along with every push/); assert.equal(look('push.followTags', 'yes', 'origin', { loose: false, tags: false }), null)
})
test('putting files back', () => {
  reset(); p.put('.gitignore', '.active.json\n'); p.git('add', '-A'); p.git('commit', '-qm', 'the commission as it is'); writeFileSync(p.words, '- 2026-01-10T02:00:00Z [typed] yes\n')
  const u = (what, dir = p.records) => !!facts().undoes(dir, what)
  assert.match(facts().undoes(p.records, { paths: null, loose: true }), /older version of the commission's own files \(foreman\/commissions\/demo\/OWNER-WORDS\.md\)/)
  assert.deepEqual([u({}), u({ paths: null, loose: true }), u({ tracked: false, loose: true }), u({ tracked: false, loose: false, ignored: true }), u({ paths: ['src'], loose: true }), u({ paths: ['foreman'], loose: true }), u({ paths: ['$X'], loose: true }), u({ paths: [':/'], loose: true })], [false, true, true, true, false, true, true, true], 'the words are not in git yet, and the binding is ignored')
  p.git('add', '-A'); p.git('commit', '-qm', 'words'); assert.deepEqual([u({}), u({ source: 'HEAD' }), u({ source: 'HEAD~1' }), u({ source: 'no-such' }), u({ paths: ['src'], source: 'HEAD~1' }), u({ paths: ['foreman'], source: 'HEAD~1' })], [false, false, true, false, false, true])
  set((c) => { c.waiting.push({ id: 9, kind: 'stop', at: '2026-01-10T03:00:00Z', text: 'x' }) }); assert.deepEqual([u({}), u({ paths: ['.'] }), u({ paths: ['foreman/*'] }), u({ paths: ['jobs'] }, join(p.records, 'foreman')), u({ paths: ['commissions'] }, join(p.records, 'foreman')), u({ tracked: false, loose: true }), u({}, p.top)], [true, true, true, false, true, false, false])
  assert.equal(u({ paths: ['foreman/commissions/*'] }), true)
  rmSync(p.active); assert.equal(u({}), false, 'no commission, nothing to lose'); p.git('checkout', '-q', '--', '.'); p.bind(); reset()
})

test('an item the owner has to answer', () => {
  reset(); set((c) => { c.waiting.push({ id: 7, kind: 'call', at: '2026-01-10T02:00:00Z', text: 'which?' }) })
  assert.equal(facts().item(7).kind, 'call'); assert.equal(facts().item(8), null)
  assert.equal(facts().ownerSpokeSince('2026-01-10T02:00:00Z'), false)
  writeState(p.home, 's1', { typed_at: '2026-01-10T02:00:00Z' }); assert.equal(facts().ownerSpokeSince('2026-01-10T02:00:00Z'), false); assert.equal(facts().ownerSpokeSince('2026-01-10T01:59:59Z'), true); assert.equal(facts({}, 's2').ownerSpokeSince('2026-01-10T01:59:59Z'), false, 'in this chat')
  // it leaves the crew's list only when its clear was allowed
  const lost = () => openRecord({ ...p.cfg, home: p.home }, 'demo').lost.map((w) => w.id), log = join(p.home, 'log', 'guard.jsonl'), line = (o) => JSON.stringify({ act: 'answer', slug: 'demo', id: 7, at: '2026-01-10T02:10:00Z', ...o }) + '\n'
  set((c) => { c.waiting = [] }); writeFileSync(log, ''); assert.deepEqual(lost(), [7]); assert.equal(facts().item(7).text, 'which?'); assert.match(facts().grant().why, /Item 7 \(call: which\?\) was waiting.*git log -- foreman\/commissions\/demo\/COMMISSION\.json/)
  writeFileSync(log, line({ id: 6 }) + line({ slug: 'other' }) + line({ deny: 'no' }) + line({ at: '2026-01-10T01:00:00Z' }) + line({ act: 'merge' })); assert.deepEqual(lost(), [7])
  writeFileSync(log, line({})); assert.deepEqual(lost(), []); writeFileSync(log, ''); assert.deepEqual(lost(), []); assert.ok(facts().grant().ok)
  set((c) => { c.waiting.push({ id: 7, kind: 'held', at: '2026-01-10T02:00:00Z', job: '7', pr: { number: 42 } }) }); lost(); set((c) => { c.waiting = [] }); assert.match(facts().held({ pr: 42 }), /#42 is held/)
  assert.deepEqual(openRecord({ ...p.cfg, home: p.home }, 'demo').lost.length, 1); reset()
})
test('the commission\'s own record, from its own chat', () => {
  reset(); const rec = 'foreman/commissions/demo/COMMISSION.json'
  assert.equal(facts().notMine(rec, p.records), null); assert.equal(facts().notMine(slash(p.record), null), null); assert.equal(facts().bound(), true)
  for (const [f, d] of [['foreman/commissions/other/COMMISSION.json', p.records], [rec, p.top], [rec, null], ['$C', p.records], [undefined, p.records]]) assert.match(facts().notMine(f, d), /Name the open commission's own record/)
  assert.match(facts({}, 's2').notMine(rec, p.records), /isn't the one the commission is bound to/); assert.equal(facts({}, 's2').bound(), false)
  assert.equal(facts().grantLine(), null); p.bind('s1', 'fffffff'); assert.match(facts().grantLine(), /granted the charter at fffffff, and it is recorded at \w+\. Ask for their go/); reset()
})

test('files it never writes', () => {
  const k = facts().kept
  const bot = slash(p.bot), app = slash(p.records)
  for (const f of [`${bot}/.codex/hooks.json`, `${bot}/.agents/hooks.json`, `${bot}/SOUL.md`, `${bot}/crew/crew.json`, `${bot}/crew`, `${bot}/.claude/settings.local.json`, `${bot}/skills/f-commission/commission.py`, `${bot}/AGENTS.md`]) assert.match(k(f, p.records), /own setup/, f)
  for (const f of [`${app}/foreman/commissions/demo/OWNER-WORDS.md`, 'foreman/commissions/.active.json', 'foreman\\commissions\\demo\\COMMISSION.json', `${app}/foreman/commissions/demo/.hooks/guard.log`, '.claude/skills/f-commission/hooks/hook.mjs']) assert.ok(k(f, p.records), f)
  assert.ok(k('COMMISSION.json', join(p.records, 'foreman/commissions/demo')))
  for (const f of [`${bot}/MEMORY.md`, `${bot}/notes.md`, `${bot}/crewmate.md`, `${app}/SOUL.md`, `${app}/src/a.ts`, `${app}/foreman/commissions/demo/COMMISSION-RECORD-demo.md`, 'docs/COMMISSION.json.md', '$X/y']) assert.equal(k(f, p.records), null, f)
  // taking away, or a pattern: the folders above them count too
  for (const f of ['foreman', 'foreman/commissions', 'foreman/commissions/demo/', '.claude', '.claude/skills', '.', '..', 'foreman/commissions/*', 'foreman/*/demo', 'foreman/commissions/{demo,x}', 'foreman/commissions/dem?', `${bot}/..`, bot]) { assert.ok(k(f, p.records, true), f); if (!/[*?{]/.test(f)) assert.equal(k(f, p.records), null, `${f}, only written`) }
  for (const f of ['src', 'foreman/jobs', 'foreman/commissions/demo/*.tmp', 'foreman/commissions/other', '../wt', 'foreman/[x', '*.log']) assert.equal(k(f, p.records, true), null, f)
  assert.ok(k('foreman/commissions/demo/*.md', p.records), 'a pattern that matches one is a write to it')
  assert.ok(k('foreman/commissions/.active.json', p.records, true)); set((c) => { c.closed = { met: true } }); assert.equal(facts().kept('foreman/commissions/.active.json', p.records, true), null, 'the last step of closing a commission'); assert.ok(facts().kept('foreman/commissions/.active.json', p.records)); reset()
  if (process.platform === 'win32') assert.match(k(bot.toUpperCase().replace(/^([A-Z]):/, '/$1') + '/soul.md', p.records), /own setup/)
})

test('a file is the same one through a linked folder', () => {
  reset(); const link = (to, name) => { const l = join(p.top, name); symlinkSync(to, l, process.platform === 'win32' ? 'junction' : 'dir'); return slash(l) }
  const app = link(p.records, 'linked app'), bot = link(p.bot, 'linked bot'), rec = 'foreman/commissions/demo/COMMISSION.json', f = facts()
  for (const x of [`${bot}/SOUL.md`, `${bot}/crew/crew.json`, `${bot}/crew`, `${bot}/.claude/settings.local.json`, `${bot}/skills/f-x/SKILL.md`]) assert.match(f.kept(x, p.records) ?? '', /own setup/, x)
  for (const x of [`${app}/foreman`, `${app}/foreman/commissions/demo`, `${app}/foreman/*/demo`, `${app}/.claude/skills`, app, bot]) assert.ok(f.kept(x, p.top, true), x)
  for (const x of [`${app}/src/a.ts`, `${app}/SOUL.md`, `${bot}/MEMORY.md`]) assert.equal(f.kept(x, p.records), null, x)
  assert.equal(f.notMine(`${app}/${rec}`, null), null); assert.equal(f.notMine(rec, app), null)
  // a file that is a link itself: what is written to it lands where it ends (making one takes a right that Windows doesn't always give)
  const file = join(p.top, 'just notes.md'); writeFileSync(join(p.bot, 'SOUL.md'), 'x'); try { symlinkSync(join(p.bot, 'SOUL.md'), file, 'file') } catch (e) { assert.equal(e.code, 'EPERM') }
  if (existsSync(file)) assert.match(f.kept(file, p.records) ?? '', /own setup/)
  if (process.platform === 'win32') assert.equal(f.kept('Q:/no/such/disk.md', p.records), null)
  // what a push would put on main, with a file named by the other name
  const already = f.outgoing(p.records, 'origin', 'main', 'HEAD').product, push = (path, dir) => f.outgoing(dir, 'origin', 'main', 'HEAD', { paths: [{ dir, path }] }).product.filter((x) => !already.includes(x))
  for (const [dir, by] of [[p.records, app], [app, slash(p.records)], [app, app]]) { assert.deepEqual(push(`${by}/foreman/jobs/JOB_1.md`, dir), []); assert.deepEqual(push(`${by}/src/c.ts`, dir), ['src/c.ts']) }
  assert.deepEqual(push('../src/c.ts', join(app, 'foreman')), ['src/c.ts'])
  appendFileSync(p.words, 'typed\n'); p.git('add', '-f', p.words); assert.match(f.undoes(p.records, { paths: [`${app}/foreman/commissions/demo/OWNER-WORDS.md`] }) ?? '', /older version of the commission's own files/); p.git('rm', '-qf', '--cached', p.words); rmSync(p.words)
  assert.ok(f.kept(`${app}/foreman/commissions/.active.json`, p.records, true)); set((c) => { c.closed = { met: true } }); assert.equal(facts().kept(`${app}/foreman/commissions/.active.json`, p.records, true), null, 'the last step of closing'); reset()
})

test('its own files, when something is wrong with them', () => {
  const dir = join(p.top, 'files'); mkdirSync(join(dir, 'taken.json'), { recursive: true })
  assert.throws(() => writeJson(join(dir, 'taken.json'), {}))                      // a folder is in the way: it gives up, and leaves no scrap
  assert.deepEqual(readdirSync(dir), ['taken.json'])
  assert.throws(() => loadConfig(dir), /crew\.json is missing or not valid JSON: run the setup's install step again/)
  assert.equal(writeState(dir, undefined, { phase: 'busy' }), null)
  assert.equal(existsSync(join(dir, 'state')), false)
})

test('whether its program still runs', () => {
  const now = new Date().toISOString()
  assert.equal(alive({ pid: process.pid, at: now }), true)
  assert.equal(alive({ pid: spawnSync(process.execPath, ['-e', '']).pid, at: now }), false)
  assert.equal(alive({ pid: process.pid, at: '2001-01-01T00:00:00Z' }), false)
  assert.equal(alive({ at: now }), null)
})
test('Orca is asked what was just asked, and only an open turn counts', () => {
  const chat = (over) => JSON.stringify({ result: { chats: [{ id: 'c-0', lastAsked: 'older', lastTurn: { state: 'open' } }, { id: 'c-1', self: false, lastAsked: 'yes, merge 5', lastTurn: { state: 'open' }, ...over }] } })
  let k = 0; const says = (text, err) => { const o = standIn(p.top, `asked${k++}`, err ? `() => ({ err: 'no runtime' })` : `() => (${text})`); return { calls: o.calls, asked: turnNow({ ...p.configure(), orca: o.program, bot: 'Kit' }, { chat: 'c-1', text: 'x' })?.lastAsked ?? null } }
  const one = says(chat()); assert.equal(one.asked, 'yes, merge 5'); assert.deepEqual(one.calls(), [['bot', 'chats', '--bot', 'Kit', '--json']])
  assert.equal(says(chat({ id: 'c-9', self: true })).asked, 'yes, merge 5')                         // after a /clear the chat keeps its first id
  for (const no of [chat({ lastTurn: { state: 'settled' } }), chat({ lastTurn: undefined }), chat({ id: 'c-2' }), '{}']) assert.equal(says(no).asked, null)
  assert.equal(says('', true).asked, null); assert.equal(turnNow({ ...p.configure(), orca: null }, { chat: 'c-1' }), null)
})
test('a Codex hook isn\'t told its chat: the one whose running turn opened with these words', () => {
  const chats = [{ id: 'c-0', lastAsked: 'go on', lastTurn: { state: 'settled' } }, { id: 'c-1', lastAsked: 'go on', lastTurn: { state: 'open' } }, { id: 'c-2', lastAsked: 'x'.repeat(280), lastTurn: { state: 'open' } }, { id: 'c-3', lastTurn: { state: 'open' } }]
  const o = standIn(p.top, 'whose', `() => (${JSON.stringify({ result: { chats } })})`), at = (text) => turnNow({ ...p.configure(), orca: o.program }, { chat: null, text })?.id ?? null
  assert.equal(at('go on'), 'c-1'); assert.equal(at(`[Conversation context carried over from an earlier agent in this chat. x]\ngo on then\n[End of prior conversation context. y]\n\ngo on`), 'c-1')
  assert.equal(at(`${'x'.repeat(280)} and the rest`), 'c-2'); for (const no of ['go on then', 'please go on', '', undefined]) assert.equal(at(no), null, String(no))
})
test('how much of each plan is used', () => {
  const w = (usedPercent, resetsAt) => ({ usedPercent, resetsAt }), all = { claude: { status: 'ok', session: w(100, 5), weekly: w(40, 9) }, codex: { status: 'ok', session: w(100, 5), weekly: w(100, 9) }, antigravity: { status: 'ok', session: null, weekly: w(1, 7) }, grok: { status: 'ok', session: w(3, 1) } }
  const of = (rateLimits, err) => plansNow({ ...p.configure(), orca: standIn(p.top, `plans${Math.random()}`, err ? '() => ({ err: "x" })' : `() => (${JSON.stringify({ result: { rateLimits } })})`).program })
  assert.deepEqual(of(all), { claude: { used: 100, resets: 5 }, codex: { used: 100, resets: 9 }, agy: { used: 1, resets: 7 } })
  assert.deepEqual(of({ claude: { status: 'unavailable', session: w(1, 1) }, codex: { status: 'ok', session: null, weekly: null } }), {}); assert.deepEqual(of({}, true), {}); assert.deepEqual(plansNow({ ...p.configure(), orca: null }), {})
})
test('which session answers in a chat now', () => {
  const dir = join(p.top, 'who'), put = (session, chat, at) => writeState(dir, session, { chat, at })
  const mine = put('a', 'c-1', '2026-01-10T01:00:00Z'); assert.equal(newerSession(join(p.top, 'nowhere'), mine), null); assert.equal(newerSession(dir, mine), null)
  put('b', 'c-2', '2026-01-10T03:00:00Z'); put('old', 'c-1', '2026-01-10T00:00:00Z'); assert.equal(newerSession(dir, mine), null)
  put('c', 'c-1', '2026-01-10T02:00:00Z'); put('d', 'c-1', '2026-01-10T02:30:00Z'); assert.equal(newerSession(dir, mine).session, 'd'); assert.equal(newerSession(dir, { ...mine, chat: undefined }), null)
})
test('a commission is bound to a session of one program', () => {
  reset(); p.bind('s1', p.commit, undefined, 'codex'); const bound = (tool, session = 's1') => guardFacts(p.configure(), { session_id: session, ...(tool && { tool }) }).bound()
  assert.deepEqual([bound('codex'), bound('claude'), bound(), bound('agy'), bound('codex', 's2')], [true, false, false, false, false]); reset(); assert.deepEqual([bound(), bound('codex')], [true, false])
})
