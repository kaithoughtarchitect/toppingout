// Codex skips a folder's hooks, without a word, until its owner has approved the folder and each hook in their own Codex
// settings (config.toml in their Codex folder). Both are read and written here through Codex's own settings server,
// `codex app-server`, so that file is never edited by hand. Codex respells the names of the
// sections it touches ("C:\\x" becomes 'C:\x') and may add an empty [projects] or [hooks.state] heading; every value stays.
import { spawn } from 'node:child_process'

const WIN = process.platform === 'win32'

/** Runs `work` with a function that asks Codex's settings server: call(method, params). Null when Codex isn't on this computer. */
async function withCodex(work, limit = 45000) {
  const given = process.env.CREW_CODEX ? JSON.parse(process.env.CREW_CODEX) : null          // the tests' stand-in
  if (given && !given.length) return null
  const [program, ...first] = given ?? ['codex']
  const c = spawn(program, [...first, 'app-server'], { shell: WIN && !given, windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'] })   // on Windows "codex" is a .cmd, which only a shell runs
  const waiting = new Map(); let id = 0, buffer = '', err = '', over = null
  const end = (why) => { over ??= why; for (const w of waiting.values()) w.no(new Error(why)); waiting.clear() }
  c.stderr.on('data', (d) => { err += d }); c.stdin.on('error', () => {})
  c.on('error', () => end('no codex program')); c.on('close', (code) => end(code === 127 || /not recognized|not found/i.test(err) ? 'no codex program' : `Codex ended: ${err.trim().split('\n').at(-1)?.slice(0, 200) || code}`))
  c.stdout.setEncoding('utf8')
  c.stdout.on('data', (d) => {
    buffer += d
    for (let n; (n = buffer.indexOf('\n')) >= 0;) {
      let m; try { m = JSON.parse(buffer.slice(0, n)) } catch { m = {} }
      buffer = buffer.slice(n + 1)
      const w = waiting.get(m.id); if (!w || m.method) continue
      waiting.delete(m.id); if (m.error) w.no(new Error(`Codex said: ${m.error.message ?? JSON.stringify(m.error)}`)); else w.ok(m.result)
    }
  })
  const send = (o) => c.stdin.write(`${JSON.stringify(o)}\n`)
  const call = (method, params) => new Promise((ok, no) => { if (over) return no(new Error(over)); waiting.set(++id, { ok, no }); send({ id, method, params }) })
  const timer = setTimeout(() => { end('Codex gave no answer'); c.kill() }, limit)
  try {
    await call('initialize', { clientInfo: { name: 'topping-out-superintendent-bot', title: 'Topping Out Superintendent bot', version: '1' }, capabilities: { experimentalApi: true } })
    send({ method: 'initialized' })
    return await work(call)
  } catch (e) { if (e.message === 'no codex program') return null; throw e } finally { clearTimeout(timer); c.stdin.end() }
}

/** The hooks Codex finds in this folder that `ours` picks: none while the folder itself isn't trusted. */
const found = async (call, folder, ours) => ((await call('hooks/list', { cwds: [folder] })).data?.[0]?.hooks ?? []).filter((h) => h.source === 'project' && ours(h.command))
const write = (call, edits) => call('config/batchWrite', { edits, reloadUserConfig: true })
const upsert = (keyPath, value) => ({ keyPath, value, mergeStrategy: 'upsert' })
const drop = (table, key) => ({ keyPath: `${table}."${key.replace(/[\\"]/g, '\\$&')}"`, value: null, mergeStrategy: 'replace' })

/** Whether Codex would run these hooks: { ok, waiting }, or null without Codex. waiting: how many aren't approved. */
export const approved = (folder, ours, total) => withCodex(async (call) => { const n = (await found(call, folder, ours)).filter((h) => h.trustStatus === 'trusted' && h.enabled).length; return { ok: n === total, waiting: total - n } })

/** Approves the folder, when it isn't yet, and these hooks in it. Returns what was added, for `takeBack`, and how many still don't run. */
export const approve = (folder, ours, total) => withCodex(async (call) => {
  const added = { folder: null, hooks: [] }
  let hooks = await found(call, folder, ours)
  if (!hooks.length) { await write(call, [upsert('projects', { [folder]: { trust_level: 'trusted' } })]); added.folder = folder; hooks = await found(call, folder, ours) }
  const waiting = hooks.filter((h) => h.trustStatus !== 'trusted')
  if (waiting.length) await write(call, [upsert('hooks.state', Object.fromEntries(waiting.map((h) => [h.key, { trusted_hash: h.currentHash }])))])
  added.hooks = hooks.map((h) => h.key)
  const now = (await found(call, folder, ours)).filter((h) => h.trustStatus === 'trusted' && h.enabled).length
  return { ...added, waiting: total - now }
})

/** Takes an approval back: the hooks, and the folder when it was approved here. */
export const takeBack = (added) => withCodex((call) => write(call, [...added.hooks.map((k) => drop('hooks.state', k)), ...(added.folder ? [drop('projects', added.folder)] : [])]).then(() => true))
