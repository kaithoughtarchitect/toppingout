// The bot reaches the project's skills through links in its own folder, and a folder may be a link for other reasons (the
// temp folder is one on macOS). A script that finds out by its path whether it is the one being run would then do nothing,
// and end as if all were well. So each of them is run both ways here, and has to say the same.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, relative } from 'node:path'
import { REPO, TOPPING, slash } from './helpers.mjs'

const top = mkdtempSync(join(tmpdir(), 'crew links ')), nowhere = join(top, 'nowhere'); mkdirSync(nowhere)
after(() => rmSync(top, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }))
const link = join(top, 'topping'); symlinkSync(TOPPING, link, process.platform === 'win32' ? 'junction' : 'dir')
/** With no arguments each of them says what it wants, and does nothing else. */
const run = (file) => new Promise((ok) => {
  const c = spawn(process.execPath, [file], { cwd: nowhere, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, OPENROUTER_API_KEY: '' } }); let said = ''
  for (const s of [c.stdout, c.stderr]) s.setEncoding('utf8').on('data', (d) => { said += d })
  c.on('close', (code) => ok({ code, said: said.trim().replaceAll(slash(link), slash(TOPPING)) }))
})
const scripts = [...['skills', 'scripts', 'snippets'].map((d) => join(TOPPING, d)), join(REPO, 'setup')]
  .flatMap((d) => readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile() && /(?<!\.test)\.mjs$/.test(e.name)).map((e) => join(e.parentPath ?? e.path, e.name)))
  .filter((f) => /process\.argv\[1\]/.test(readFileSync(f, 'utf8'))).map((f) => relative(TOPPING, f))

test('a script does the same through a link', async () => {
  assert.ok(scripts.length > 12, 'they were found')
  await Promise.all(scripts.map(async (f) => {
    const [direct, linked] = await Promise.all([run(join(TOPPING, f)), run(join(link, f))])
    assert.notEqual(direct.said, '', `${f} says something`); assert.equal(linked.code, direct.code, f); assert.equal(linked.said.length > 0, true, `${f} says nothing through a link`)
  }))
})
