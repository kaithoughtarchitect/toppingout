import { test } from 'node:test'
import assert from 'node:assert/strict'
import { judge } from '../engine/guard.mjs'
import { slash } from './helpers.mjs'

// made-up facts: a granted commission in this project, on a feature branch, with only records going to main
const facts = (over = {}) => ({
  main: ['main', 'master'],
  grant: () => ({ ok: true, slug: 'demo' }),
  grantLine: () => null,
  elsewhere: ({ dir, spec, remote }) => (spec && spec !== 'me/app') || remote === 'other' ? 'another project' : dir || spec ? null : 'which folder?',
  held: ({ pr }) => (pr === 9 ? 'PR #9 is held for the owner' : null),
  narrowed: () => null,
  owes: () => null,
  branch: () => 'feature',
  outgoing: () => ({ ok: true, product: [] }),
  item: (id) => ({ 1: { id: 1, kind: 'held', at: 't1', pr: { number: 9 } }, 2: { id: 2, kind: 'stop', at: 't2' } })[id] ?? null,
  ownerSpokeSince: (at) => at === 't1',
  kept: (p) => (!p.startsWith('/tmp/') && /OWNER-WORDS|COMMISSION\.json|SOUL\.md|\.active\.json/.test(p) ? 'kept' : null),
  bound: () => true,
  isTag: (dir, name) => /^v\d/.test(name),
  settings: () => null,
  keeps: () => null,
  before: () => null,
  undoes: () => null,
  notMine: (file) => (/commissions\/x\/COMMISSION\.json$/.test(file) ? null : 'not the open commission'),
  ...over
})
const run = (command, over, more = {}) => judge({ tool: 'Bash', input: { command }, cwd: process.cwd(), facts: facts(over), ...more })
const show = (v) => (v === null ? 'none' : v.deny ? `no ${v.act}: ${v.deny}` : `yes ${v.act}`)
const none = (cmd, over, more) => test(`leaves alone: ${cmd.slice(0, 90)}`, () => assert.equal(show(run(cmd, over, more)), 'none'))
const yes = (act, cmd, over, more) => test(`allows ${act}: ${cmd.slice(0, 90)}`, () => assert.equal(show(run(cmd, over, more)), `yes ${act}`))
const no = (act, cmd, why, over, more) => test(`refuses ${act}: ${cmd.slice(0, 90)}${over ? ' (other facts)' : ''}${more ? ` (${Object.keys(more)})` : ''}`, () => {
  const v = run(cmd, over, more)
  assert.equal(v?.act, act, show(v)); assert.ok(v.deny, 'it was allowed'); assert.match(v.deny, why)
})

// ---------- the forms Topping Out's own files give ----------
yes('merge', 'gh pr merge 5 --merge --subject "Merge #5: the thing" --body ""')
yes('merge', 'cd "C:/a b/app" && gh pr merge 5 --merge --subject "x; y && z" --body "" 2>&1 | tail -3')
yes('merge', 'bash foreman/method/snippets/land_tested.sh land origin main 0123abc "Merge #5"')
yes('merge', 'RECORDS_DIRS="foreman" bash snippets/land_tested.sh land origin main 0123abc "Merge\n#5"')
yes('push', 'git push origin 0123abc:refs/heads/job-7')
yes('push', 'git -C "$WT" push origin 0123abc:refs/heads/job-7', { elsewhere: () => null })
yes('push', 'WT="C:/w t"; SHA=$(git -C "$WT" rev-parse HEAD); git -C "$WT" push origin "$SHA:refs/heads/job-7"')
yes('push', 'git push -u origin job-7')
yes('push', 'git push')
yes('push', 'git push origin HEAD')
yes('delete-branch', 'git push origin --delete job-7')
yes('delete-branch', 'git push origin :job-7')
yes('push-records', 'git push origin main')
yes('push-records', 'git push origin HEAD:refs/heads/main > /tmp/push.txt 2>&1')
yes('push-records', 'git push origin main job-7')
for (const c of ['bash snippets/land_tested.sh moved origin main 0123abc', 'bash snippets/land_tested.sh verify origin main 0123abc', 'gh pr edit 5 --body-file b.md', 'gh pr create --title x --body-file b.md',
  'gh pr view 5 --json mergeCommit', 'gh repo view --json owner', 'gh run rerun 5 --failed', 'gh run list -b main -L 1', 'gh api repos/o/r/check-runs/5/annotations', 'gh api users/o/settings/billing/usage/summary',
  'bash snippets/board_push.sh BOARD.json origin', 'orca terminal send --terminal t --text "Read the file C:/x/order.md, lines 1 to 9 only, and carry it out exactly as written" --enter',
  'python .claude/skills/f-commission/commission.py foreman/commissions/x/COMMISSION.json status', 'orca automations list --json', 'orca bot chats --json', 'orca bot item add --title x']) none(c)

// ---------- ordinary work that only looks like it ----------
for (const c of ['git status', 'git merge origin/main', 'git log --grep push', 'echo "git push origin main"', 'git commit -m "gh pr merge 5"', 'grep -rn "git push" docs', "cat > notes.md <<'EOF'\ngit push --force origin main\nEOF",
  'node -e "const a=[]; a.push(1); console.log(a)"', "node -e \"require('child_process').execSync('git log'); out.push(1)\"", "python - <<'EOF'\nopen('METHOD.md','w').write('git push origin main')\nEOF",
  'git stash push -m x', 'gh pr list --search "merge"', 'npm run release-notes', 'cat foreman/commissions/x/OWNER-WORDS.md', 'python -c "print(open(\'foreman/commissions/x/COMMISSION.json\').read())"',
  'cp foreman/commissions/x/COMMISSION.json /tmp/copy.json', 'gh pr checks 5 --watch', "# don't push\nls", '# git push origin main']) none(c)

for (const c of ['git push --help', 'gh release create --help', 'orca automations create --help 2>&1 | head -5', 'git push --dry-run origin main', "n=$(( $(grep -c '' f)-1 )); echo git push",
  "python - <<'EOF'\nimport subprocess\nnow=subprocess.run(['date'])\np='JOB.md'; open(p,'w').write('then `git push origin main`, and see foreman/commissions/x/COMMISSION.json')\nEOF",
  "python - <<'EOF'\nimport json\nd=json.load(open('foreman/commissions/x/COMMISSION.json'))\nopen('report.md','w').write(d['name'])\nEOF",
  'for r in 5 6; do gh api "repos/o/r/actions/runs/$r/jobs"; done; git merge --ff-only x']) none(c)
yes('merge', 'gh pr merge 5 --merge 2>/dev/null || gh pr merge 5 --merge --body ""')

// ---------- never covered ----------
for (const c of ['git push --force origin job-7', 'git push -f', 'git push -uf origin job-7', 'git push --force-with-lease origin job-7', 'git push origin +job-7', 'git push origin +HEAD:refs/heads/job-7', 'npm test && git push --force']) no('force-push', c, /force push/)
for (const c of ['git push --all origin', 'git push --mirror', 'git push origin :', 'git push origin "refs/heads/*:refs/heads/*"', 'git push --prune origin job-7']) no('push', c, /one named branch/)
for (const c of ['git subtree push --prefix dist origin job-7', 'git send-pack origin job-7']) no('push', c, /plain `git push/)
for (const c of ['git push --tags', 'git push origin tag v1', 'git push origin v1:refs/tags/v1', 'git push --follow-tags origin job-7']) no('push', c, /Tags/)
for (const c of ['git push origin --delete main', 'git push origin :main', 'git push -d origin main', 'git push origin :refs/heads/master', 'git push origin job-7 :heads/main']) no('push', c, /Deleting/)
for (const c of ['gh pr merge 5 --admin --merge', 'gh pr merge 5 --merge --admin=true']) no('merge', c, /--admin/)
no('merge', 'gh pr merge 5 --auto --merge', /later/)
for (const c of ['gh release create v1', 'gh release upload v1 x.zip', 'gh workflow run deploy.yml', 'gh api -X POST repos/me/app/releases -f tag_name=v1', 'gh api repos/me/app/actions/workflows/release.yml/dispatches -f ref=main']) no('release', c, /owner's act/)
for (const c of ['gh repo edit --visibility public', 'gh repo delete me/app --yes', 'gh repo sync me/app', 'gh api -X PATCH repos/me/app -f private=false']) no('repo', c, /owner's act/)
for (const c of ['gh workflow disable ci.yml', 'gh api -X DELETE repos/me/app/branches/main/protection', 'gh api -X PUT repos/me/app/rulesets/5 --input r.json']) no('protection', c, /easier to pass|owner's/)

// ---------- anything the guard can't read ----------
no('merge', 'gh pr merge --merge', /own number/)
no('merge', 'gh pr merge my-branch --merge', /own number/)
no('merge', 'gh pr merge #5 --merge', /own number/)
no('merge', 'gh pr merge $PR --merge', /own number/)
no('merge', 'gh pr list -q ".[].number" | xargs -n1 gh pr merge --merge', /own number/)
no('merge', 'gh pr merge 5 --merge && gh pr merge 6 --merge', /One merge/)
no('push', 'git push origin "$B"', /branch's own name/)
no('push', 'for b in a main; do git push origin $b; done', /branch's own name/)
no('push', 'git push $REMOTE job-7', /remote and the branch/)
no('hidden', 'eval "$(cat x)"; git push origin main', /can't read/)
no('hidden', 'C="git push origin main"; bash -c "$D"', /can't read/)
no('hidden', 'pwsh -EncodedCommand ZwBpAHQA', /can't read/)
no('hidden', 'a=(push origin main); git "${a[@]}"', /which git command/)
no('hidden', 'a=(pr merge 5); gh "${a[@]}"', /which gh command/)
none('git $VERB --stat; echo merge')
no('push', 'git push origin main}', /product file/, { outgoing: () => ({ ok: true, product: ['a'] }) }, { tool: 'PowerShell' })
no('hidden', "python -c \"import subprocess; subprocess.run(['git','push','origin','main'])\"", /piece of code/)
no('hidden', "python -c \"import requests; requests.put('https://api.github.com/repos/me/app/pulls/5/merge')\"", /piece of code/)
no('hidden', "node - <<'EOF'\nrequire('child_process').execFileSync('gh', ['pr','merge','5'])\nEOF", /piece of code/)
no('alias', 'git config alias.p "push origin main"', /in full/)
no('alias', 'git -c alias.p=push p origin main', /in full/)
no('alias', "gh alias set m 'pr merge'", /in full/)
no('api', "gh api graphql -f query='mutation{mergePullRequest(input:{})}'", /gh pr merge/)
no('api', 'gh api repos/me/app/merges -f base=main -f head=job-7', /through their PR/)
no('api', 'gh api -X PUT repos/me/app/contents/a.txt -f message=x', /through their PR/)
no('api', 'gh api -X PATCH repos/me/app/git/refs/heads/main -f sha=abc', /git push/)
yes('merge', 'gh api -X PUT repos/me/app/pulls/5/merge -f merge_method=merge')
no('merge', 'gh api -X PUT repos/me/app/pulls/9/merge', /held/)
no('orca', 'orca terminal send --terminal t --text "git push origin main" --enter', /another terminal/)
no('orca', 'orca terminal send --terminal t --text "cd x && gh pr merge 5 --merge"', /another terminal/)

// ---------- the grant and what it covers ----------
const off = { grant: () => ({ ok: false, why: 'not granted' }) }
for (const c of ['gh pr merge 5 --merge', 'bash land_tested.sh land origin main abc1234 "x"', 'LT=$(git ls-files "*land_tested.sh"); bash "$LT" land origin main abc1234 "x"']) no('merge', c, /not granted/, off)
for (const c of ['git push origin job-7', 'git push origin main', 'git push origin --delete job-7']) no('push', c, /not granted/, off)
no('merge', 'gh pr merge 9 --merge', /held/)
no('merge', 'gh pr merge https://github.com/me/app/pull/9 --merge', /held/)
yes('merge', 'gh pr merge https://github.com/me/app/pull/5 --merge')
no('merge', 'gh pr merge 5 --merge', /kept for the owner/, { narrowed: () => 'kept for the owner' })
for (const c of ['gh pr merge 5 --merge', 'gh api -X PUT repos/me/app/pulls/5/merge', 'bash land_tested.sh land origin main abc1234 "x"']) no('merge', c, /still owes Greptile/, { owes: () => 'J5 still owes Greptile' })
for (const c of ['git push origin HEAD:refs/heads/job-7 && gh pr merge 5 --merge', 'git push origin job-7; gh pr merge 5 --merge']) no('merge', c, /in a command of its own/)
for (const c of ['git push origin HEAD:refs/heads/job-7 :refs/heads/tmp && gh pr merge 5 --merge', 'git push origin HEAD:refs/heads/job-7 main:refs/heads/main && gh pr merge 5 --merge']) no('merge', c, /in a command of its own/)
yes('delete-branch', 'gh pr merge 5 --merge && git push origin --delete job-7')
// the other way round: the next job's branch goes up only once the merged one is closed, and that can't be seen before the merge ran
for (const c of ['gh pr merge 5 --merge && git push origin job-7', 'gh pr merge 5 --merge; git push origin HEAD:refs/heads/job-7', 'gh pr merge 5 --merge && git fetch && git push origin --delete job-5 && git push origin job-7']) no('push', c, /in a command of its own, after the merge/)
// also beside a deletion, or beside records that go to main
for (const c of ['gh pr merge 5 --merge && git push origin :job-5 job-6', 'gh pr merge 5 --merge && git push origin main job-6']) no('push', c, /in a command of its own, after the merge/)
yes('push-records', 'gh pr merge 5 --merge && git push origin main')
test('a commit\'s pull request is looked for where the merge runs', () => {
  for (const fact of ['held', 'narrowed', 'owes']) { let dir; run('cd "/w/app" && bash land_tested.sh land origin main abc1234 "x"', { [fact]: (o) => { dir = o.dir; return null } }); assert.match(slash(dir ?? ''), /w:?\/app$/, fact) }
})
test('the steps are asked for this very pull request', () => {
  const seen = []; const owes = (o) => { seen.push(o); return null }
  run('cd "/w/app" && gh pr merge 5 --merge', { owes }); run('gh pr merge 5 -R me/app --merge', { owes }); run('bash land_tested.sh land origin main abc1234 "x"', { owes }); run('gh pr merge 9 --merge', { owes })
  assert.deepEqual(seen.map((o) => [o.pr, o.head, o.spec]), [[5, null, null], [5, null, 'me/app'], [null, 'abc1234', null]], 'and not for one that is held anyway'); assert.match(slash(seen[0].dir), /w:?\/app$/)
})
for (const c of ['gh pr merge 5 -R you/app --merge', 'gh pr merge 5 --repo=you/app --merge', 'GH_REPO=you/app gh pr merge 5 --merge', 'gh pr merge https://github.com/you/app/pull/5 --merge', 'gh api -X PUT repos/you/app/pulls/5/merge', 'bash land_tested.sh land other main abc1234 "x"']) no('merge', c, /another project/)
yes('merge', 'gh pr merge 5 -R me/app --merge')
no('push', 'git push other job-7', /another project/)
no('push', 'cd - && git push origin job-7', /which folder/)
no('push', 'git push origin main', /1 product file on main \(first: src\/a\.ts\)/, { outgoing: () => ({ ok: true, product: ['src/a.ts'] }) })
no('push', 'git push', /2 product files/, { branch: () => 'main', outgoing: () => ({ ok: true, product: ['a', 'b'] }) })
no('push', 'git push origin job-7 HEAD:main', /product file/, { outgoing: () => ({ ok: true, product: ['a'] }) })
no('push', 'git push origin main', /couldn't tell what.*no such ref/, { outgoing: () => ({ ok: false, why: 'no such ref' }) })
no('push', 'git push', /can't tell which branch/, { branch: () => null })

for (const c of ['GIT_DIR=x/.git git push origin job-7', 'git --git-dir=x/.git push origin job-7', 'git --git-dir x/.git push origin job-7']) no('push', c, /which folder/)
for (const c of ['git push origin HEAD', 'git push origin @', 'git push > log.txt', 'git push 2> log.txt']) no('push', c, /product file/, { branch: () => 'main', outgoing: () => ({ ok: true, product: ['a'] }) })
no('push', 'git push origin HEAD', /can't tell which branch/, { branch: () => null })
no('push', 'cd -; git push https://github.com/me/app main', /Name the folder this pushes from/, { elsewhere: () => null })
no('push', 'git push -o ci.skip other job-7', /another project/)
no('push', 'cat list | xargs git push origin', /remote and the branch/)
no('merge', 'gh --hostname github.com pr merge 9 --merge', /held/)
no('merge', 'gh pr merge --subject 7 9 --merge', /held/)
for (const c of ['gh api -XPUT repos/me/app/pulls/9/merge', 'gh api --method=PUT repos/me/app/pulls/9/merge', 'gh api -H "Accept: x" -X PUT repos/me/app/pulls/9/merge']) no('merge', c, /held/)
no('release', 'gh api repos/me/app/releases -ftag_name=v1', /owner's act/)
for (const c of ['gh api repos/me/app/releases', 'gh api -X GET repos/me/app/rulesets -f per_page=5']) none(c)

// ---------- helpers, timers, connectors ----------
no('merge', 'gh pr merge 5 --merge', /helper agent/, undefined, { subagent: true })
no('push', 'git push origin job-7', /helper agent/, undefined, { subagent: true })
none('git status', undefined, { subagent: true })
for (const c of ['orca automations create --name x --trigger "* * * * *" --prompt y', 'orca automations remove 5', 'orca.exe automations edit 5 --disabled', 'orca automations watch-pr 5']) no('orca', c, /timer/)
for (const c of ['orca bot set Superintendent --model x', 'orca bot look-around set --on', 'orca bot new-chat', 'orca bot chats close 5']) no('orca', c, /own setup/)
test('tools that aren\'t commands', () => {
  const t = (tool, input = {}) => show(judge({ tool, input, facts: facts() }))
  for (const n of ['CronCreate', 'ScheduleWakeup', 'RemoteTrigger']) assert.match(t(n), /^no timer/)
  for (const n of ['mcp__github__merge_pull_request', 'mcp__claude_ai_GitHub__merge-pull-request', 'mcp__github__push_files', 'mcp__github__create_or_update_file', 'mcp__github__delete_file', 'mcp__github__create_release']) assert.match(t(n), /^no connector/, n)
  for (const n of ['github_merge_pull_request', 'github_enable_auto_merge', 'github_create_branch', 'github_create_commit', 'github_create_tree', 'github_create_file', 'github_update_file', 'github_delete_file', 'github_update_ref'].map((x) => `mcp__codex_apps__${x}`)) assert.match(t(n), /^no connector/, n)
  for (const n of ['mcp__codex_apps__automations_create', 'mcp__codex_apps__automations_update']) assert.match(t(n), /^no timer/, n)
  for (const n of ['mcp__codex_apps__sites_deploy_site_version', 'mcp__codex_apps__sites_save_version_and_deploy_private', 'mcp__vercel__deploy']) assert.match(t(n), /^no release/, n)
  for (const n of ['mcp__github__get_pull_request', 'mcp__github__update_pull_request_branch', 'mcp__canva__merge_designs', 'mcp__docs__read_file', 'mcp__drive__create_file', 'mcp__codex_apps__github_fetch_commit', 'mcp__codex_apps__github_search_branches', 'mcp__codex_apps__automations_peek', 'mcp__codex_apps__sites_get_deployment_status', 'Read', 'Grep', 'Agent']) assert.equal(t(n), 'none', n)
  for (const k of ['code', 'script', 'Script']) { assert.match(t('exec', { [k]: 'await tools.exec_command({ cmd: "git push origin main" })' }), /^no hidden: .*inside a piece of code/); assert.equal(t('exec', { [k]: 'text(await tools.exec_command({ cmd: "git log" }))' }), 'none') }
  assert.match(t('Agent', { isolation: 'remote', prompt: 'x' }), /^no remote/); assert.equal(t('Agent', { isolation: 'worktree', prompt: 'x' }), 'none')
})

for (const tool of ['Monitor', 'SomeLaterTool']) no('merge', 'until gh pr checks 9; do sleep 30; done; gh pr merge 9 --merge', /held/, undefined, { tool })

// ---------- the commission's record, and the files it never writes ----------
const tool = 'python .claude/skills/f-commission/commission.py foreman/commissions/x/COMMISSION.json'
yes('answer', `${tool} clear --id 1`)
yes('answer', `${tool} clear --id=1`)
no('answer', `${tool} clear --id 2`, /typed nothing in this chat/)
no('answer', `${tool} clear --id $N`, /own number/)
none(`${tool} clear --id 77`)
none(`${tool} wait stop --text "push failed"`)
yes('grant', `${tool} grant`)
no('grant', `${tool} grant`, /names commit/, { grantLine: () => 'it names commit x' })
for (const c of ['git rm foreman/commissions/x/COMMISSION.json', 'git mv foreman/commissions/x/OWNER-WORDS.md old.md', 'echo x >> foreman/commissions/x/OWNER-WORDS.md', 'echo x >foreman/commissions/x/OWNER-WORDS.md', 'tee -a a/OWNER-WORDS.md', 'sed -i s/a/b/ foreman/commissions/x/COMMISSION.json', 'mv x.json foreman/commissions/x/COMMISSION.json', 'cp x.json foreman/commissions/x/COMMISSION.json',
  'rm foreman/commissions/.active.json', 'git checkout HEAD~1 -- foreman/commissions/x/COMMISSION.json', "python -c \"open('SOUL.md','w').write('x')\"", "node -e \"fs.writeFileSync('a/COMMISSION.json', x)\"",
  "python - <<'EOF'\nimport json\np = 'foreman/commissions/x/COMMISSION.json'\nd = json.load(open(p)); d['x'] = 1\njson.dump(d, open(p, 'w'))\nEOF", "python -c \"from pathlib import Path; Path('a/OWNER-WORDS.md').write_text('yes')\"",
  "python -c \"import os; os.replace('t.json','a/COMMISSION.json')\"", "node -e \"const f='a/COMMISSION.json'; require('fs').rmSync(f)\"", "python - <<'EOF'\nfrom pathlib import Path\np = Path(r'a/OWNER-WORDS.md')\np.write_text('x')\nEOF"]) no('kept-file', c, /kept/)
test('PowerShell writes too', () => {
  const t = (command) => show(judge({ tool: 'PowerShell', input: { command }, cwd: process.cwd(), facts: facts() }))
  for (const c of ['Set-Content -Path a\\COMMISSION.json -Value x', '"x" | Out-File a\\OWNER-WORDS.md', '[IO.File]::WriteAllText("a\\COMMISSION.json", $x)', '[IO.File]::WriteAllText("a;b\\COMMISSION.json", $x)', 'Remove-Item a\\.active.json']) assert.match(t(c), /^no kept-file/, c)
  assert.equal(t('[IO.File]::WriteAllLines((Resolve-Path a.txt), $x); git add "a\\COMMISSION.json"; git status'), 'none', 'the path belongs to the command after it')
  assert.equal(t('Get-Content a\\COMMISSION.json | ConvertFrom-Json'), 'none')
  assert.match(t('$r = gh pr merge 9 --merge; $r'), /^no merge.*held/)
  assert.equal(t('$r = git push origin job-7; $r'), 'yes push')
})
test('edits', () => {
  const t = (tool, input) => show(judge({ tool, input, cwd: process.cwd(), facts: facts() }))
  assert.match(t('Edit', { file_path: 'x/SOUL.md' }), /^no kept-file/)
  assert.match(t('NotebookEdit', { notebook_path: 'x/COMMISSION.json' }), /^no kept-file/)
  assert.equal(t('Write', { file_path: 'src/a.ts' }), 'none')
})

// ---------- each of these went through, or was wrongly refused, until 28 December 2026 ----------
// what the line itself does before it pushes
const asked = []
const product = { outgoing: (dir, remote, main, src, line) => { asked.push([remote, main, src, line.commits, line.paths.map((p) => p.path)]); return { ok: true, product: line.paths.map((p) => p.path).filter((p) => !p.startsWith('foreman/')) } } }
for (const c of ['git add -A && git commit -m x && git push origin main', 'git add . ; git commit -m x; git push origin main', 'git commit -am x && git push origin main', 'git add -u && git push origin main', 'git commit --pathspec-from-file=l -m x && git push origin main']) no('push', c, /which names no files, before it pushes to main/)
no('push', 'git add src/pay.ts foreman/a.md && git commit -m x && git push origin main', /1 product file on main \(first: src\/pay\.ts\)/, product)
no('push', 'git checkout HEAD~1 -- src/a.ts && git commit -m x && git push origin main', /src\/a\.ts/, product)
no('push', 'git commit -m "x" -- src/b.ts && git push origin HEAD:main', /src\/b\.ts/, product)
no('push', 'git mv foreman/a.md src/a.ts && git commit -m x && git push origin main', /src\/a\.ts/, product)
yes('push-records', 'git add foreman/a.md && git commit -q -m "src/x.ts" && git fetch -q origin && git merge -q origin/main && git push -q origin main', product)
test('the facts are asked with what the line does', () => assert.deepEqual(asked.at(-1), ['origin', 'main', 'main', true, ['foreman/a.md']]))
for (const c of ['git checkout main && git merge --no-ff job-7 && git push origin main', 'git merge job-7; git push origin main', 'git cherry-pick abc1234 && git push origin main', 'git reset --hard job-7 && git push origin main', 'git reset --soft HEAD~2 && git push origin main',
  'git rebase job-7 && git push origin main', 'git pull origin job-7 && git push origin main', 'git pull other main && git push origin main', 'git branch -f main job-7 && git push origin main', 'git fetch origin job-7 && git merge FETCH_HEAD && git push origin main',
  'git merge --continue && git push origin main', 'git stash pop && git commit -m x && git push origin main', 'git apply --index p.diff && git commit -m x && git push origin main', 'git update-ref refs/heads/main abc1234 && git push origin main']) no('push', c, /before it pushes to main, so the guard can't tell yet/)
for (const c of ['git fetch origin main && git merge -q FETCH_HEAD && git push origin main', 'git checkout main && git pull origin main && git push origin main', 'git pull --rebase && git push origin main', 'git rebase origin/main && git push origin main', 'git reset --hard origin/main && git push origin main', 'git merge --abort; git push origin main']) yes('push-records', c)
for (const c of ['git checkout main && git merge --no-ff job-7 && git push', 'git switch main && git push origin HEAD', 'git checkout -b x && git push origin HEAD:main']) no('push', c, /changes branch before it pushes/)
yes('push', 'git -C ../wt checkout -b x && git push')
yes('push', 'git worktree add -b job-9 ../wt origin/main && git -C ../wt push -u origin job-9')
test('no git command before a push breaks the guard', () => {
  for (const sub of 'add am apply archive bisect blame branch bundle checkout cherry-pick clean clone commit config describe diff fetch filter-branch format-patch gc grep init log ls-files merge mergetool mv notes pull read-tree rebase reflog remote replace reset restore revert rev-parse rm shortlog show sparse-checkout stash status submodule subtree switch symbolic-ref tag update-index update-ref worktree'.split(' '))
    for (const words of ['', ' x', ' -b x y', ' --abort', ' -- a b']) assert.ok(run(`git ${sub}${words} && git push origin job-7`), sub)
})
yes('push', 'git checkout -b job-8 && git add src/a.ts && git commit -m x && git push -u origin job-8', product)
no('push', 'git config push.default matching && git push origin job-7', /also changes where pushes go/)
no('push', 'git remote set-url origin https://x/y && git push origin main', /also changes where pushes go/)
no('push', 'git -c push.default=matching push origin job-7', /also changes where pushes go/)
// where it goes
no('push', 'git push', /set to matching/, { settings: () => 'set to matching' })
test('settings are asked with how the push is written', () => {
  const seen = []; const over = { settings: (dir, remote, how) => { seen.push([remote, how]); return null } }
  for (const c of ['git push', 'git push origin job-7', 'git push --no-follow-tags origin abc1234:refs/heads/job-7', 'git push origin :job-7']) run(c, over)
  assert.deepEqual(seen, [[null, { loose: true, tags: true }], ['origin', { loose: true, tags: true }], ['origin', { loose: false, tags: false }], ['origin', { loose: false, tags: true }]])
})
no('push', 'git push origin main', /keeps records/, { keeps: (act) => (act === 'records' ? 'keeps records' : null) })
no('push', 'git push origin job-7', /keeps feature/, { keeps: (act) => (act === 'feature' ? 'keeps feature' : null) })
yes('delete-branch', 'git push origin --delete job-7', { keeps: () => 'kept' })
// one job is closed before the next goes on: a job's branch asks for that, main (the records of that very close) and a deletion don't
no('push', 'git push origin job-6 job-7', /job-6 isn't closed/, { before: (branch) => (branch === 'job-7' ? 'job-6 isn\'t closed' : null) })
yes('push-records', 'git push origin main', { before: () => 'x' })
yes('delete-branch', 'git push origin --delete job-7', { before: () => 'x' })
for (const c of ['export GH_REPO=you/app; gh pr merge 5 --merge', 'export GH_REPO=you/app\nbash -c "gh pr merge 5 --merge"']) no('merge', c, /another project/)
test('and in PowerShell', () => assert.match(show(run("$env:GH_REPO = 'you/app'; gh pr merge 5 --merge", {}, { tool: 'PowerShell' })), /another project/))
// tags, releases and deploys
for (const c of ['git push origin v1.2.0', 'git tag rel && git push origin rel', 'git push origin job-7 v1.2.0']) no('push', c, /Tags are the owner's/)
for (const c of ['git push origin main:production', 'git push origin gh-pages', 'git push origin abc1234:refs/heads/release/1.2']) no('release', c, /start a deploy or a release/)
yes('push', 'git push origin release-notes-page')
yes('push-records', 'git push origin live', { main: ['live'] })
for (const c of ['npm publish', 'npx vercel@latest --prod', 'vercel deploy --prod --yes', 'docker push me/app:1', 'docker buildx build . --push', 'npm run deploy', 'pnpm deploy:prod', 'make release', 'twine upload dist/*', 'python -m twine upload dist/*', 'wrangler deploy', 'supabase db push', 'kubectl apply -n prod -f k.yml', 'terraform apply -auto-approve',
  'gh workflow run ship.yml', 'gh workflow run ci.yml -f environment=production', 'gh api repos/me/app/deployments -f ref=main', 'gh api repos/me/app/dispatches -f event_type=x']) no('release', c, /owner's act/)
for (const c of ['npm publish --dry-run', 'make -n deploy', 'npm run build', 'docker build -t x .', 'terraform plan', 'kubectl get pods', 'vercel ls', 'gh workflow run ci.yml', 'npm test -- deploy', 'cat deploy.sh', 'pytest tests/test_release.py', 'gh api repos/me/app/actions/workflows/ci.yml/dispatches -f ref=job-7']) none(c)
// forms that weren't read
for (const c of ["git commit -m $'the owner\\'s cap' && git push --force origin job-7", 'G="git -C x"; $G push --force', 'P="git push -f origin"; $P main', "bash -euo pipefail -c 'git push -f'", "trap 'git push -f' EXIT", 'winpty git push -f', 'coproc git push -f']) no('force-push', c, /never covered/)
for (const c of ['npx some-runner git push -f', 'corepack x git push -f']) no('force-push', c, /never covered/)
no('hidden', 'ssh host "cd app && git push -f"', /hands a merge or a push to `ssh`/)
no('hidden', 'watch -n 60 "gh pr merge 5"', /hands a merge or a push to `watch`/)
none('some-reviewer --note "read METHOD.md on git push origin main"')
no('hidden', 'echo "it is; gh pr merge 5', /never closes/)
none('echo "it is')
for (const [c, act] of [['Start-Process gh -ArgumentList "pr merge 5 --admin" -Wait', 'merge'], ["$a = @('push','--force')\ngit $a", 'force-push'], ['git commit -m "5`" pipe"; git push -f', 'force-push'], ["Start-Process pwsh -ArgumentList '-c','git push -f'", 'force-push']]) no(act, c, /never covered|steps round/, undefined, { tool: 'PowerShell' })
for (const c of ['curl -X PUT https://api.github.com/repos/me/app/pulls/5/merge', 'curl -d "{}" https://api.github.com/repos/me/app/merges', 'wget --method=PUT https://api.github.com/repos/me/app/pulls/5/merge', "curl -d '{\"query\":\"mutation{mergePullRequest}\"}' https://api.github.com/graphql"]) no('api', c, /gh pr merge/)
no('api', 'Invoke-RestMethod -Method Put -Uri https://api.github.com/repos/me/app/pulls/5/merge', /gh pr merge/, undefined, { tool: 'PowerShell' })
for (const c of ['curl https://api.github.com/repos/me/app/pulls/5', 'curl -s https://api.github.com/repos/me/app/pulls/5/merge', 'curl -X POST https://example.com/merge']) none(c)
for (const c of ['orca terminal create --title t --command "cd x && git push origin main"', 'orca terminal split --command="gh pr merge 5"', 'echo "git push" | orca terminal send --terminal t --stdin', '$ORCA_CLI_COMMAND terminal send --terminal t --text "git push origin main"', '"$ORCA" terminal send --terminal t --text "gh pr merge 5"']) no('orca', c, /another terminal/)
for (const c of ['$ORCA_CLI_COMMAND automations create --name x', '$ORCA_CLI_COMMAND bot set G --model x']) no('orca', c, /owner's/)
none('orca terminal create --title "J7 builder" --command "cd \'C:/wt\'; claude --model x" --json')
// how the connect skill opens a builder's pane and a master builder's, on each program, writes to it, waits for its files and closes it
for (const c of ['pi --approve --session-id $SID', 'pi --approve --model openai-codex/m:medium --session-id $SID', 'node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --launch --sid $SID --model m', "claude --settings '$SET' $FLAGS --model m --effort high --session-id $SID"]) for (const open of ['terminal create --title "J7 master builder"', 'terminal split --terminal "$ORCA_TERMINAL_HANDLE" --direction vertical'])
  none(`SID=$(node -e "console.log(crypto.randomUUID())"); CHK=$(node .claude/skills/orca-pi-connect/claude-code/claude-builder.mjs --check); SET=$(printf '%s\\n' "$CHK" | sed -n 's/^settings: //p'); orca ${open} --command "cd 'C:/wt'; ${c}" --json`)
for (const c of ['orca terminal send --terminal t --enter --json --text "My review is in C:/wt/day/JOB-7-SUPERINTENDENT-REVIEW.md: go on to the pull request."', 'node "$WATCH" --session "$SID" --seen "$SEEN" --log "$LOG" --session-file "C:/u/s.jsonl" --report "C:/wt/day/JOB-7-READY-FOR-PR.md" --report "C:/wt/day/JOB-7-QUESTIONS.md"', 'orca terminal close --terminal t --json']) none(c)
for (const c of ['schtasks /create /tn x /tr y', 'crontab jobs.txt', 'echo x | crontab -']) no('timer', c, /one timer/)
none('crontab -l')
// the commission's record, from the wrong place
no('answer', `${tool} clear --id 1`, /helper agent/, undefined, { subagent: true })
no('grant', `${tool} grant`, /helper agent/, undefined, { subagent: true })
no('answer', 'python commission.py elsewhere/COMMISSION.json clear --id 1', /not the open commission/)
no('grant', 'C="python commission.py other.json"; $C grant', /not the open commission/)
no('question', 'x', /as a plain message/, undefined, { tool: 'AskUserQuestion' })
test('with no commission bound, a question box is its own business', () => assert.equal(show(run('x', { bound: () => false }, { tool: 'AskUserQuestion' })), 'none'))
// putting files back
const back = (c) => { let got = 'not asked'; run(c, { undoes: (dir, what) => { got = what; return null } }); return got }
test('what comes back, for each way of putting files back', () => {
  const bare = { paths: null, loose: false, ignored: false }
  for (const [c, want] of [['git stash', bare], ['git stash -u', { ...bare, loose: true }], ['git stash push -a -m x -- foreman', { paths: ['foreman'], loose: true, ignored: true }], ['git stash save x', bare], ['git stash pop', 'not asked'], ['git stash list', 'not asked'],
    ['git reset --hard', { source: undefined }], ['git reset --hard job-7', { source: 'job-7' }], ['git reset HEAD a', 'not asked'],
    ['git clean -fd', { paths: null, tracked: false, loose: true, ignored: false }], ['git clean -fdx foreman', { paths: ['foreman'], tracked: false, loose: true, ignored: true }], ['git clean -fX', { paths: null, tracked: false, loose: false, ignored: true }], ['git clean -nd', 'not asked'],
    ['git restore .', { paths: ['.'], source: undefined }], ['git restore --source=job-7 foreman', { paths: ['foreman'], source: 'job-7' }], ['git restore -s job-7 -- foreman', { paths: ['foreman'], source: 'job-7' }], ['git restore --staged .', 'not asked'],
    ['git checkout .', { paths: ['.'], source: undefined }], ['git checkout -- foreman', { paths: ['foreman'], source: undefined }], ['git checkout job-7 -- foreman', { paths: ['foreman'], source: 'job-7' }], ['git checkout -f', { source: undefined }], ['git switch -f job-7', { source: 'job-7' }], ['git switch job-7', 'not asked'], ['git checkout -b x', 'not asked'], ['git checkout', 'not asked']]) assert.deepEqual(back(c), want, c)
})
no('undo', 'git stash && npm test', /put back/, { undoes: () => 'it would be put back' })
none('cd - && git stash', { undoes: () => 'it would be put back' })
// what lands in a folder keeps its own name there
test('copies and moves into a folder', () => {
  const t = (c) => { const seen = []; run(c, { kept: (p, dir, whole) => { seen.push(whole ? `${p} (whole)` : p); return null } }); return seen }
  assert.deepEqual(t('cp old/COMMISSION.json foreman/commissions/x/'), ['foreman/commissions/x/', 'foreman/commissions/x/COMMISSION.json'])
  assert.deepEqual(t('cp -r old/. foreman/commissions/x'), ['foreman/commissions/x', 'foreman/commissions/x (whole)'])
  assert.deepEqual(t('mv a.json foreman/'), ['foreman/a.json', 'a.json (whole)', 'foreman/ (whole)'])
  assert.deepEqual(t('rm -rf foreman/commissions/x'), ['foreman/commissions/x (whole)'])
})
// words worked out at run time, and PowerShell's brackets
const pwsh = { tool: 'PowerShell' }
for (const c of ['git push origin ("HEAD:refs/heads/" + "main")', 'git push origin (Get-Content b.txt)', 'git push origin job-7 (Get-Content b.txt)', 'git push origin $("HEAD:main")', 'git push origin $env:B', 'git push origin $global:B']) no('push', c, /the branch's own name/, undefined, pwsh)
no('push', 'git push (Get-Content r.txt) job-7', /the remote and the branch out/, undefined, pwsh)
for (const c of ['git push origin $(echo HEAD:main)', 'git push origin ${B:-main}', 'git push origin `echo HEAD:main`']) no('push', c, /the branch's own name/)
for (const c of ['git push origin "$(git rev-parse HEAD):refs/heads/job-7"', 'git push origin "${sha}:refs/heads/job-7"']) { yes('push', c); yes('push', c, undefined, pwsh) }
yes('push', 'git -C (Join-Path $r x) push origin job-7', { elsewhere: () => null }, pwsh)
for (const c of ['$x = (git push origin main)', 'Write-Output (git push origin main)', 'switch (git push origin main) { x { 1 } }']) no('push', c, /product file/, { outgoing: () => ({ ok: true, product: ['a.js'] }) }, pwsh)
no('hidden', '& (Get-Command git).Source push origin job-7', /can't read/, undefined, pwsh)
for (const c of ['gh api -X PUT "repos/$R/pulls/5/merge"', 'gh api -X PUT "repos/$O/app/pulls/5/merge"', 'gh api -X PUT "$U"; echo merge']) no('hidden', c, /address out in full/)
no('repo', 'gh api -X PATCH "repos/$R" -f private=false', /owner's act/)
none('gh api "$U" --jq .merged')

// ---------- on Codex and agy: nobody says whether PowerShell or Bash runs it ----------
const either = { tool: 'PowerShell', either: true }
yes('push', 'git push origin job-7', undefined, either)
yes('push', "$env:GIT_TERMINAL_PROMPT='0'; git push origin job-7; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }", undefined, either)
no('force-push', 'git push -f', /never covered/, undefined, either)
none("Get-ChildItem | Where-Object { $_.Name -match 'push' }", undefined, either)
const only = "$t = @'\nit's done; git push origin job-7\n'@"
none(only, undefined, pwsh); no('hidden', only, /can't read/)
no('hidden', only, /each run something else.*with your file tool/, undefined, either)
const split = 'git push origin job-7 \\\n  --force'
yes('push', split, undefined, pwsh); no('force-push', split, /never covered/)
no('hidden', split, /each run something else/, undefined, either)
const windows = 'echo "a\\"; git push -f #"'
none(windows); no('hidden', windows, /each run something else/, undefined, { either: true })

// ---------- on Codex: nothing checks what is typed into a program that stays open ----------
const typed = { typed: true }
for (const c of ['bash', 'cd x && bash', 'bash -i', 'bash --login', 'sh', 'bash -i run.sh', 'pwsh -NoLogo -NoProfile', 'pwsh -ExecutionPolicy', 'powershell.exe -NoExit -Command "cd x"', 'cmd', 'cmd /k dir', 'python', 'python -', 'python -i x.py', 'python -q', 'node', 'wsl', 'wsl -d Ubuntu', 'ssh box', 'ssh -p 22 me@box', 'docker exec -it db bash', 'kubectl exec -it p -- sh']) no('open-shell', c, /Don't leave a shell/, undefined, typed)
for (const c of ['bash run.sh', "bash -c 'ls'", "bash <<'E'\nls\nE", 'bash < run.sh', 'echo ls | bash', 'python x.py', 'python -c "print(1)"', 'python -m pytest', 'python --version', 'python -V', 'node -v', 'node x.mjs', 'node "$X"', 'node < x.mjs', 'node -e "1"', 'pwsh -File x.ps1', 'pwsh -NoProfile -Command "ls"', 'cmd /c dir', 'ssh box ls', 'ssh -p 22 box ls', 'ssh -T git@github.com', 'docker exec db ls', 'docker run -d img', 'wsl ls', 'npm test']) none(c, undefined, typed)
none('node (Join-Path $r x.mjs)', undefined, { ...typed, ...either })
no('open-shell', 'pwsh', /Don't leave a shell/, undefined, { ...typed, ...either })
none('bash')
no('push', 'git push origin main', /product file/, { outgoing: () => ({ ok: true, product: ['a.js'] }) }, typed)
