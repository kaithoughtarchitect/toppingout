// A throwaway project with Topping Out's real commission hook and tool, a real git remote, and a bot folder.
// The Topping Out used is the checkout these files are in.
import { cpSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { repoId } from '../engine/crew.mjs'

export const REPO = resolve(fileURLToPath(import.meta.url), '..', '..')
export const TOPPING = resolve(REPO, '..', '..')
export const PY = process.env.FOREMAN_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
export const slash = (p) => p.replace(/\\/g, '/')
const must = (r, what) => { if (r.status !== 0) throw new Error(`${what}: ${r.stderr || r.stdout || r.error}`); return r.stdout.trim() }

export function project({ grant = true, merging = 'covered: "merges after your own check"' } = {}) {
  const top = mkdtempSync(join(tmpdir(), 'crew test '))                       // a space in the path, as in "C:/Users/First Last"
  const done = () => rmSync(top, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
  process.on('exit', done)                                                    // a test that fails leaves nothing behind either
  const records = join(top, 'app'), origin = join(top, 'origin.git'), bot = join(top, 'bots', 'superintendent'), home = join(bot, 'crew')
  const git = (...a) => must(spawnSync('git', ['-C', records, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', '-c', 'core.autocrlf=false', ...a], { encoding: 'utf8' }), `git ${a[0]}`)
  const put = (f, text) => { const p = join(records, f); mkdirSync(join(p, '..'), { recursive: true }); writeFileSync(p, text) }
  mkdirSync(records, { recursive: true }); mkdirSync(home, { recursive: true })
  cpSync(join(TOPPING, 'skills', 'f-commission'), join(records, '.claude', 'skills', 'f-commission'), { recursive: true })
  cpSync(join(TOPPING, 'skills', 'f-board', 'progress.mjs'), join(records, '.claude', 'skills', 'f-board', 'progress.mjs'))
  cpSync(join(TOPPING, 'agents', 'lens-code.md'), join(records, '.claude', 'agents', 'lens-code.md'))
  for (const f of ['Superintendent-Playbook.md', 'RULES.md', 'templates/RECOVERY-PROMPT.txt']) cpSync(join(TOPPING, f), join(records, 'foreman', 'method', f))
  put('src/a.ts', 'export const a = 1\n')
  const charter = 'foreman/commissions/demo/COMMISSION-CHARTER-demo.md'
  put(charter, `# Charter\n\n| Act | Under this commission |\n|---|---|\n| Merging each job, after every gate and review | ${merging} |\n`)
  must(spawnSync('git', ['init', '-q', '--bare', '-b', 'main', origin], { encoding: 'utf8' }), 'git init')
  git('init', '-q', '-b', 'main'); git('add', '-A'); git('commit', '-qm', 'start'); git('remote', 'add', 'origin', origin); git('push', '-q', 'origin', 'main'); git('fetch', '-q', 'origin')
  const commit = git('rev-parse', '--short=9', 'HEAD')
  const record = join(records, 'foreman', 'commissions', 'demo', 'COMMISSION.json')
  // several events of the real tool in one go
  const commission = (...events) => must(spawnSync(PY, ['-c', 'import json,sys; sys.path.insert(0, sys.argv[1]); import commission as c\nfor a in json.loads(sys.argv[3]):\n    if c.main([sys.argv[2], *a]): sys.exit(f"failed: {a}")',
    join(TOPPING, 'skills', 'f-commission'), record, JSON.stringify(events)], { encoding: 'utf8' }), 'commission.py')
  commission(['init', '--slug', 'demo', '--name', 'Demo', '--charter', charter, '--commit', commit, '--approved', '2026-01-10', '--outcome', 'it works'],
    ['goal', '--id', '1', '--name', 'g', '--how', 'h', '--unit', 'u', '--better', 'higher', '--start', '0', '--target', '3'], ['budget', 'extras', '--limit', '5'], ['budget', 'testing', '--limit', '5'], ...(grant ? [['grant']] : []))
  const active = join(records, 'foreman', 'commissions', '.active.json')
  const cfg = { version: 1, bot: 'Superintendent', project: 'app', records: slash(records), repos: [repoId(origin)], main: ['main', 'master'], records_dirs: ['foreman', 'work-sessions'], python: PY, limits: {}, orca: null, gh: ['no-such-program'] }
  const configure = (over = {}) => { Object.assign(cfg, over); writeFileSync(join(home, 'crew.json'), JSON.stringify(cfg)); return { ...cfg, home } }
  configure()
  return {
    python: PY, top, records, origin, bot, home, charter, commit, record, active, git, put, commission, configure, cfg,
    words: join(records, 'foreman', 'commissions', 'demo', 'OWNER-WORDS.md'),
    bind: (session = 's1', at = commit, bound = '2026-01-10T01:00:00Z', tool = 'claude') => writeFileSync(active, JSON.stringify({ slug: 'demo', tool, session, charter, commit: at, bound })),
    json: (p) => JSON.parse(readFileSync(p, 'utf8')),
    lines: (f) => { try { return readFileSync(join(home, 'log', f), 'utf8').trim().split('\n').map((l) => JSON.parse(l)) } catch { return [] } },
    done
  }
}

/** A job of the method that is ready to merge: its branch with one commit, its job file, and the paper each check before the
 *  merge leaves, as skills/f-board/progress.mjs reads them. `paper` names them by step, and gh knows its pull request. */
export function readyJob(p, { n = 5, board = '05', size = 'STANDARD', lens = 'run', pr = {} } = {}) {
  const branch = `job-${n}-thing`, base = p.git('rev-parse', 'main'), at = `work-sessions/2026-01-10/JOB-${n}-`
  p.git('switch', '-q', '-c', branch); p.put(`src/thing-${n}.ts`, 'export const b = 2\n'); p.git('add', `src/thing-${n}.ts`); p.git('commit', '-qm', 'the thing'); const head = p.git('rev-parse', 'HEAD'); p.git('switch', '-q', 'main')
  const paper = { job: `foreman/jobs/JOB_2026-01-10_thing-${n}.md`, 'gate-1': `${at}PLAN.md`, 'gate-2': `${at}GATE2-REVIEW.md`, lens: `${at}LENS-ADJUDICATION.md`, independent: `${at}XREVIEW-ADJUDICATION.md`, ledger: `${at}ACCEPTANCE-LEDGER.md`, greptile: `${at}GREPTILE-1-ADJUDICATION.md` }
  const pass = (sha = head) => `**result:** pass · **head:** \`${sha}\`\n`
  const text = {
    job: `# J${n} (board ${board}): the thing\n\n**J-number:** J${n} · **Board:** ${board} · **Kind:** build\n**Size:** ${size}\n**Inspections:** lens inspection: ${lens} · independent inspection: run\n**Target repo:** ${slash(p.records)} · **Worktree:** ${slash(p.records)} · **Branch:** \`${branch}\`\n**Base:** ${base} · **Final head:** ${head}\n`,
    'gate-1': '# Plan\n\n## Plan check findings\n\n**gate: plancheck**, two readers, no findings\n\n**result:** pass\n',
    'gate-2': pass(), lens: pass(), independent: pass(), greptile: pass(),
    ledger: `Final reviewed head: \`${head}\`\n\n| ID | What | Result |\n|---|---|---|\n| R1 | it works | PASS |\n`
  }
  const write = (...steps) => { for (const s of steps.length ? steps : Object.keys(paper)) p.put(paper[s], text[s]) }
  write()
  const gh = standIn(p.top, `gh-${n}`, `() => (${JSON.stringify({ number: n, headRefName: branch, headRefOid: head, changedFiles: 1, files: [{ path: `src/thing-${n}.ts` }], ...pr })})`)
  p.configure({ gh: gh.program })
  return { branch, base, head, paper, pass, write, calls: gh.calls, lose: (...steps) => { for (const s of steps) rmSync(join(p.records, paper[s]), { force: true }) } }
}

/** Runs one of the crew's scripts as its own program. */
export function script(file, args, { input, env = {} } = {}) {
  const r = spawnSync(process.execPath, [join(REPO, file), ...args], { input: input === undefined ? '' : typeof input === 'string' ? input : JSON.stringify(input), encoding: 'utf8', timeout: 60000, env: { ...process.env, ORCA_AGENT_SESSION_ID: '', ...env } })
  return { code: r.status, out: r.stdout, err: r.stderr }
}

/** A stand-in for the orca or gh program: it writes each call to a file and gives the answers it is told to. An error of
 *  Orca's comes as the real one gives it with --json: inside an answer on stdout. gh writes its own to stderr. */
export function standIn(top, name, answers = '() => ({})') {
  const f = join(top, `${name}.mjs`), calls = join(top, `${name}-calls.jsonl`)
  writeFileSync(f, `import { appendFileSync } from 'node:fs'\nconst a = process.argv.slice(2)\nappendFileSync(${JSON.stringify(calls)}, JSON.stringify(a) + '\\n')\nconst r = (${answers})(a)\nif (r.err) { ${/^gh/.test(name) ? 'console.error(r.err)' : "console.log(JSON.stringify({ id: 'x', ok: false, error: { code: 'runtime_error', message: r.err }, _meta: { runtimeId: null } }, null, 2))"}; process.exitCode = 1 } else console.log(typeof r === 'string' ? r : JSON.stringify(r, null, 2))\n`)
  return { program: [process.execPath, f], calls: () => { try { return readFileSync(calls, 'utf8').trim().split('\n').map((l) => JSON.parse(l)) } catch { return [] } } }
}

/** What Orca answers about the bot: it makes a timer, keeps the check it was given, and says so; and the bot has two chats. */
const TIMER = (top) => `(a) => { const fs = process.getBuiltinModule('node:fs'); const f = ${JSON.stringify(join(top, 'made.json'))}
  if (a[1] === 'create') { fs.writeFileSync(f, JSON.stringify(a[a.indexOf('--precheck') + 1])); return { ok: true, result: { automation: { id: 'auto-1' } } } }
  if (a[1] === 'chats') return { ok: true, result: { chats: [{ id: 'chat-1' }, { id: 'chat-2' }] } }
  return a[1] === 'show' ? { ok: true, result: { automation: { id: 'auto-1', enabled: true, precheck: { command: JSON.parse(fs.readFileSync(f)) } } } } : { ok: true } }`

/** Topping Out as an owner has it: `up`, where new versions appear, their checkout of it, and a project with its bot, both
 *  set up from that checkout by the real installer and the real setup. copy: the bot has a working copy of its own. */
export function shipped({ copy = false } = {}) {
  const top = mkdtempSync(join(tmpdir(), 'crew ships '))
  const done = () => rmSync(top, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
  process.on('exit', done)
  const up = join(top, 'upstream'), pkg = join(top, 'package'), app = join(top, 'app'), origin = join(top, 'app.git'), root = join(top, 'bots'), bot = join(root, 'superintendent'), home = join(bot, 'crew')
  const git = (dir, ...a) => must(spawnSync('git', ['-C', dir, ...a], { encoding: 'utf8' }), `git ${a[0]}`)
  const ours = (dir) => { for (const [k, v] of [['user.name', 't'], ['user.email', 't@example.com'], ['commit.gpgsign', 'false'], ['core.autocrlf', 'false']]) git(dir, 'config', k, v) }
  const commit = (dir, message) => { git(dir, 'add', '-A'); git(dir, 'commit', '-qm', message); return git(dir, 'rev-parse', 'HEAD') }
  const put = (dir, f, text) => { const p = join(dir, f), was = typeof text === 'function' && readFileSync(p, 'utf8'); mkdirSync(join(p, '..'), { recursive: true }); writeFileSync(p, was === false ? text : text(was)) }
  for (const f of ['.gitattributes', 'METHOD.md', 'RULES.md', 'REHEARSAL.md', 'Superintendent-Playbook.md', 'templates/RECOVERY-PROMPT.txt', 'agents/lens-code.md', 'skills/f-setup', 'skills/f-commission', 'skills/f-board/progress.mjs', 'addons/superintendent-bot']) cpSync(join(TOPPING, f), join(up, f), { recursive: true, filter: (x) => !/__pycache__/.test(x) })
  put(up, 'CHANGELOG.md', '# Changelog\n\n## 2026-01-01\n\n- the first\n')
  must(spawnSync('git', ['init', '-q', '-b', 'main', up], { encoding: 'utf8' }), 'git init'); ours(up); commit(up, 'v1')
  must(spawnSync('git', ['clone', '-q', '-c', 'core.autocrlf=false', up, pkg], { encoding: 'utf8' }), 'git clone')
  const orca = standIn(top, 'orca', TIMER(top)), env = { CREW_BOTS_ROOT: root, CREW_ORCA: JSON.stringify(orca.program), CREW_CODEX: '[]', ORCA_AGENT_SESSION_ID: '' }
  const node = (file, args, more = {}) => { const r = spawnSync(process.execPath, [join(pkg, file), ...args], { encoding: 'utf8', timeout: 60000, env: { ...process.env, ...env, ...more } }); return { code: r.status, out: `${r.stdout}${r.stderr}` } }
  const installer = (...a) => node('skills/f-setup/install.mjs', ['--repo', app, '--pkg', pkg, ...a]), setup = (args, more) => node('addons/superintendent-bot/setup/setup.mjs', args, more)
  put(app, 'src/a.ts', 'export const a = 1\n'); for (const a of [['init', '-q', '--bare', '-b', 'main', origin], ['init', '-q', '-b', 'main', app]]) must(spawnSync('git', a, { encoding: 'utf8' }), 'git init')
  ours(app); git(app, 'remote', 'add', 'origin', origin)
  const ok = (r) => { if (r.code !== 0) throw new Error(r.out); return r }
  ok(installer()); commit(app, 'Topping Out'); git(app, 'push', '-q', '-u', 'origin', 'main')
  const records = copy ? join(top, 'the copy') : app
  if (copy) git(app, 'worktree', 'add', '-q', '-b', 'superintendent', records, 'origin/main')
  mkdirSync(bot, { recursive: true }); writeFileSync(join(bot, 'bot.json'), JSON.stringify({ id: 'b-1', name: 'Superintendent', agent: 'claude' }))
  ok(setup(['install', '--records', records, '--project', 'app', '--apply']))
  // the bot has worked in its chat since, and rests now: nothing here opens a new one any more
  const session = (over = {}) => { mkdirSync(join(home, 'state'), { recursive: true }); writeFileSync(join(home, 'state', 's1.json'), JSON.stringify({ session: 's1', chat: 'chat-1', phase: 'idle', at: new Date().toISOString(), background: 0, ...over })) }
  session()
  return {
    top, up, pkg, app, origin, records, root, bot, home, orca, env, session, put, git, commit, setup, done,
    check: () => installer('--check'), upgrade: (...a) => installer('--upgrade', ...a), update: (args = [], more) => setup(['update', '--repo', app, ...args], more),
    /** A new version: each file with its new text, or with what makes it from the old one. */
    release: (files, line) => { for (const [f, text] of Object.entries({ ...files, 'CHANGELOG.md': (t) => t.replace('\n- ', `\n- ${line}\n- `) })) put(up, f, text); return commit(up, line) },
    /** What /f-setup does to the project's own files, up to the push. */
    land: () => { ok(installer('--upgrade', '--pull')); const r = ok(installer('--upgrade', '--apply')); commit(app, 'Topping Out update'); git(app, 'push', '-q', 'origin', 'HEAD:main'); return r },
    shot: (d) => readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile() && !/[\\/]\.git([\\/]|$)/.test(e.parentPath)).map((e) => { const s = lstatSync(join(e.parentPath, e.name)); return `${join(e.parentPath, e.name)} ${s.size} ${s.mtimeMs}` }).sort()
  }
}

/** A stand-in for `codex app-server`, with the parts of it that setup/codex.mjs uses: a folder's hooks are listed only once
 *  the folder is trusted, each with a hash of what it is, and the settings are a JSON file here. */
export function codexStandIn(top) {
  const f = join(top, 'codex.mjs'), settings = join(top, 'codex-settings.json')
  writeFileSync(settings, JSON.stringify({ projects: {}, state: {} }))
  writeFileSync(f, `import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { createInterface } from 'node:readline'
const file = ${JSON.stringify(settings)}, read = () => JSON.parse(readFileSync(file, 'utf8')), fail = ${JSON.stringify(join(top, 'codex-fails'))}
const list = (cwd) => { const s = read(), at = cwd + '/.codex/hooks.json', out = [{ source: 'user', key: 'theirs', command: 'node crew/engine/hook.mjs', trustStatus: 'trusted', enabled: true }]
  if (s.projects[cwd] && existsSync(at)) for (const [ev, groups] of Object.entries(JSON.parse(readFileSync(at, 'utf8')).hooks)) groups.forEach((g, n) => g.hooks.forEach((h, k) => { const key = [at, ev, n, k].join(':'), currentHash = createHash('sha256').update(JSON.stringify(h)).digest('hex'); out.push({ source: 'project', key, command: h.command, currentHash, enabled: s.state[key]?.enabled !== false, trustStatus: s.state[key]?.trusted_hash === currentHash ? 'trusted' : s.state[key] ? 'modified' : 'untrusted' }) }))
  return out }
const doing = { initialize: () => ({}), 'hooks/list': (p) => ({ data: p.cwds.map((cwd) => ({ cwd, hooks: list(cwd) })) }),
  'config/batchWrite': (p) => { if (existsSync(fail)) throw new Error('read-only'); const s = read(); for (const e of p.edits) { const one = /^(projects|hooks\\.state)\\."(.*)"$/.exec(e.keyPath); if (one) delete s[one[1] === 'projects' ? 'projects' : 'state'][JSON.parse('"' + one[2] + '"')]; else for (const [k, v] of Object.entries(e.value)) { const t = s[e.keyPath === 'projects' ? 'projects' : 'state']; t[k] = { ...t[k], ...v } } } writeFileSync(file, JSON.stringify(s)); return { status: 'ok' } } }
for await (const line of createInterface({ input: process.stdin })) { const m = JSON.parse(line); if (m.id === undefined) continue; let r; try { r = { result: doing[m.method](m.params) } } catch (e) { r = { error: { message: e.message } } } console.log(JSON.stringify({ method: 'a/note' })); console.log(JSON.stringify({ id: m.id, ...r })) }
`)
  return { program: [process.execPath, f], settings: () => JSON.parse(readFileSync(settings, 'utf8')), put: (v) => writeFileSync(settings, JSON.stringify(v)), fails: join(top, 'codex-fails') }
}
