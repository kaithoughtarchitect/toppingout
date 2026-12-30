// The project's folder may be a working copy of its own (`git worktree`), beside the main folder where other sessions
// work: the binding, the owner's words and the records stay in the copy, and reach main from its own branch.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, existsSync, mkdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { install, status } from '../setup/setup.mjs'
import { loadConfig } from '../engine/crew.mjs'
import { project, slash } from './helpers.mjs'

const p = project({ grant: false })
after(() => p.done())
process.env.CREW_ORCA = '[]'; process.env.CREW_CODEX = '[]'
p.git('config', 'user.name', 't'); p.git('config', 'user.email', 't@example.com'); p.git('config', 'commit.gpgsign', 'false')
p.git('add', 'foreman'); p.git('commit', '-qm', 'Commission record: demo'); p.git('push', '-q', 'origin', 'main')
const copy = join(p.top, 'the copy'), root = join(p.top, 'bots'), at = slash(copy)
p.git('worktree', 'add', '-q', '-b', 'superintendent', copy, 'origin/main')
rmSync(p.home, { recursive: true })
writeFileSync(join(p.bot, 'bot.json'), JSON.stringify({ id: 'b-1', name: 'Superintendent', agent: 'claude' }))
const inCopy = (f) => join(copy, 'foreman', 'commissions', ...f.split('/'))
const mainFolder = () => ({ status: p.git('status', '--porcelain', '-uall'), head: p.git('rev-parse', 'HEAD') })
const before = mainFolder()

/** One of the installed hooks, called as Claude Code calls it. */
const hook = (args, more) => {
  const r = spawnSync(process.execPath, [join(p.home, 'engine', 'hook.mjs'), ...args], { input: JSON.stringify({ session_id: 's1', cwd: p.bot, ...more }), encoding: 'utf8', timeout: 60000, env: { ...process.env, ORCA_AGENT_SESSION_ID: 'chat-1' } })
  assert.equal(r.status, 0, r.stderr); return r.stdout
}
/** What the guard says of a command: the reason it refuses it, or nothing. */
const refused = (command) => { const o = hook(['guard'], { hook_event_name: 'PreToolUse', tool_name: 'Bash', tool_input: { command } }); return o ? JSON.parse(o).hookSpecificOutput.permissionDecisionReason : null }
const run = (command) => { const r = spawnSync('bash', ['-c', command], { encoding: 'utf8' }); assert.equal(r.status, 0, `${command}: ${r.stderr}`); return r.stdout.trim() }
const commission = `python .claude/skills/f-commission/commission.py foreman/commissions/demo/COMMISSION.json`
const remoteMain = () => run(`git --git-dir="${slash(p.origin)}" rev-parse main`)

test('the crew installs for a copy of its own', async () => {
  const out = []
  await install({ records: copy, project: 'app', root, apply: true, say: (l) => out.push(l) })
  // it goes by the folder's real name, whatever links led to it (the temp folder is one on macOS)
  const name = slash(realpathSync(copy)); assert.equal(loadConfig(p.home).records, name); assert.match(out.join('\n'), /for app \(/)
  assert.ok(readFileSync(join(p.bot, 'SOUL.md'), 'utf8').includes(`Your project is \`${name}\``))
  assert.equal((await status({ root, say: () => {} })).ok, true)
})
test('drafting a charter needs no grant, and pushing does', () => {
  for (const c of [`cd "${at}" && git add foreman/commissions/demo/COMMISSION-CHARTER-demo.md && git commit -m "Commission charter: demo"`, `cd "${at}" && ${commission} status`, `cd "${at}" && git log -1 --format=%h -- ${p.charter}`]) assert.equal(refused(c), null, c)
  assert.match(refused(`cd "${at}" && git push origin HEAD:refs/heads/main`), /isn't bound to an open commission/)
})
test('the grant line binds in the copy, and only there', () => {
  hook(['prompt'], { hook_event_name: 'UserPromptSubmit', prompt: `/goal commission: ${p.charter} @ ${p.commit}, until done or stopped` })
  assert.equal(p.json(inCopy('.active.json')).session, 's1')
  assert.match(readFileSync(inCopy('demo/OWNER-WORDS.md'), 'utf8'), /\/goal commission:/)
  assert.equal(existsSync(p.active), false)
  const c = `cd "${at}" && ${commission} grant`
  assert.equal(refused(c), null); run(c.replace(/python/, p.python))
})
test('records reach main from the copy\'s own branch, before and after main has moved', () => {
  const records = (n) => { mkdirSync(join(copy, 'foreman', 'jobs'), { recursive: true }); appendFileSync(join(copy, 'foreman', 'jobs', 'JOB_1.md'), `line ${n}\n`); return `cd "${at}" && git add foreman/jobs/JOB_1.md && git commit -qm "Records: line ${n}" && git push -q origin HEAD:refs/heads/main` }
  const one = records(1)
  assert.equal(refused(one), null); run(one)
  assert.equal(remoteMain(), run(`git -C "${at}" rev-parse HEAD`))
  // another session, in the main folder, takes main in and pushes records of its own
  p.git('pull', '-q', '--ff-only', 'origin', 'main'); p.put('foreman/note.md', 'x\n'); p.git('add', 'foreman/note.md'); p.git('commit', '-qm', 'Records: a note'); p.git('push', '-q', 'origin', 'main')
  const take = `cd "${at}" && git fetch -q origin && git merge -q --no-edit origin/main`
  assert.equal(refused(take), null); run(take)
  const two = records(2)
  assert.equal(refused(two), null); run(two)
  assert.equal(remoteMain(), run(`git -C "${at}" rev-parse HEAD`))
})
test('product code goes to a branch of its own, never to main', () => {
  writeFileSync(join(copy, 'src', 'b.ts'), 'export const b = 2\n')
  const add = `cd "${at}" && git add src/b.ts && git commit -qm "J1: b"`
  assert.match(refused(`${add} && git push origin HEAD:refs/heads/main`), /product file/)
  assert.equal(refused(`${add} && git push origin HEAD:refs/heads/job-1`), null)
})
test('the main folder was never written', () => {
  p.git('reset', '-q', '--soft', before.head); p.git('reset', '-q'); rmSync(join(p.records, 'foreman', 'note.md')); rmSync(join(p.records, 'foreman', 'jobs'), { recursive: true })
  assert.deepEqual(mainFolder(), before)
})
