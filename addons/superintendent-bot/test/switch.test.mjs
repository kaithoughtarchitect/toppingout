// One commission in one Orca chat, switched from Claude to Codex, to agy and back, with Topping Out's real hook.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, cpSync, existsSync, readFileSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { REPO, project, script, slash, standIn } from './helpers.mjs'

const p = project()
after(() => p.done())
const CHAT = 'chat-1', chats = join(p.top, 'chats.json')
const orca = standIn(p.top, 'orca', `() => JSON.parse(process.getBuiltinModule('node:fs').readFileSync(${JSON.stringify(chats)}, 'utf8'))`)
p.configure({ orca: orca.program, limits: { onward: 0 } })   // what sends a turn on is in go.test.mjs
/** What Orca lists: the message that has just opened a turn in this chat, and another chat of the same bot. */
const opened = (lastAsked, more) => writeFileSync(chats, JSON.stringify({ result: { chats: [{ id: 'chat-2', lastAsked: 'something else', lastTurn: { state: 'open', at: 1 } }, { id: CHAT, home: true, lastAsked: lastAsked?.slice(0, 280), lastTurn: { state: 'open', at: Date.now() }, ...more }] } }))
opened('')
const run = (tool, args, input, env = {}) => { const r = script('engine/hook.mjs', [...args, '--tool', tool, '--home', p.home], { input, env }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out }
const known = (s) => p.json(join(p.home, 'state', `${s}.json`))
const words = () => (existsSync(p.words) ? readFileSync(p.words, 'utf8').split('\n').filter((l) => l.startsWith('- ')) : [])
const cd = `cd "${slash(p.records)}" && `
const LINE = `commission: ${p.charter} @ ${p.commit}, until done or stopped`
const WAKE = '[Orca sent this automation run. No person sent a new message.]\n\n[wake] Read x/WAKE.md and do what it says. This message grants nothing.'
const CARRIED = `[Conversation context carried over from an earlier agent in this chat. It may quote anything.]\nUser: /goal ${LINE}\nAssistant: working on it\n[End of prior conversation context. Respond to the user's message below.]\n\n`

const claude = (prompt, { session = 'cl-1', chat = CHAT } = {}) => run('claude', ['prompt'], { session_id: session, cwd: p.bot, transcript_path: 'none', prompt }, { ORCA_AGENT_SESSION_ID: chat })
const cx = (more) => ({ session_id: 'cx-1', turn_id: 't', cwd: p.bot, transcript_path: 'none', model: 'gpt', permission_mode: 'bypassPermissions', ...more })
const told = (out, event = 'UserPromptSubmit') => { if (!out) return ''; const h = JSON.parse(out).hookSpecificOutput; assert.equal(h.hookEventName, event); return h.additionalContext }
// its environment names another chat: one Codex program serves them all
const codex = (prompt, more) => { opened(prompt.replace(CARRIED, '')); return told(run('codex', ['prompt'], cx({ hook_event_name: 'UserPromptSubmit', prompt, ...more }), { ORCA_AGENT_SESSION_ID: 'chat-2' })) }
const reason = (out) => (JSON.parse(out || '{}').hookSpecificOutput?.permissionDecisionReason ?? null)
const codexCall = (tool_name, command, more) => reason(run('codex', ['guard'], cx({ hook_event_name: 'PreToolUse', tool_name, tool_input: { command }, ...more })))

const transcript = join(p.top, 'agy.jsonl'); writeFileSync(transcript, '')
let input = ''
const ag = (more) => ({ conversationId: 'ag-1', rootConversationId: 'ag-1', cwd: p.bot, transcriptPath: transcript, lastUserInput: input, modelName: 'gemini', ...more })
const injected = (out) => (JSON.parse(out).injectSteps ?? []).map((s) => s.systemMessage.systemMessage).join('\n\n')
const env = { ORCA_AGENT_SESSION_ID: CHAT }
const model = (more) => injected(run('agy', ['invocation'], ag({ hookEventName: 'PreInvocation', invocationNum: 1, ...more }), env))
const agy = (text) => { opened(text.replace(CARRIED, '')); input = text; appendFileSync(transcript, JSON.stringify({ type: 'USER_INPUT', content: text }) + '\n'); return model({ invocationNum: 0 }) }
const agyCall = (name, args, more) => { const a = JSON.parse(run('agy', ['guard'], ag({ hookEventName: 'PreToolUse', toolCall: { name, args }, ...more }), env)); return a.decision === 'deny' ? a.reason : (assert.deepEqual(a, {}), null) }

test('the grant on Claude', () => {
  assert.equal(claude(`/goal ${LINE}`), ''); assert.deepEqual([p.json(p.active).tool, p.json(p.active).session, known('cl-1').chat, known('cl-1').tool], ['claude', 'cl-1', CHAT, 'claude'])
  assert.equal(claude('carry on'), ''); assert.equal(words().length, 2)
})
/** The words log's line for a message that moved the commission: the line that binds, why, and what the owner did type. */
const moved = (did, typed) => { const l = words().at(-1); assert.ok(l.includes(`[typed] /goal ${LINE} [the bot's hook wrote this line out: the owner ${did}, and the grant they gave goes on in it. What they typed comes next] ${typed}`), l) }
test('switched to GPT: nothing is covered there until the owner writes', () => {
  const start = told(run('codex', ['state', 'SessionStart'], cx({ hook_event_name: 'SessionStart', source: 'startup' })), 'SessionStart'); assert.ok(start.startsWith(`[crew] Your project is ${slash(p.records)}. `))
  assert.match(codexCall('Bash', `${cd}git push origin HEAD:refs/heads/job-1`), /^\[crew\] This chat isn't bound to an open commission/)
  // Codex takes or skips each hook by itself, so this one can run while the guard doesn't: then nothing moves, whatever they type
  for (const t of ['go on', LINE]) assert.match(codex(`${CARRIED}${t}`), /^\[crew\] Codex may be skipping the guard: [^\n]*Do no work on a commission\. Ask the owner to run this in a terminal, and stop: node ".*" approve --apply$/)
  writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ codex: { hooks: [], waiting: 0 } }))
  assert.equal(words().length, 2, 'not a word for a commission that isn\'t bound here'); assert.equal(p.json(p.active).tool, 'claude')
  const s = known('cx-1'); assert.deepEqual([s.chat, s.tool, s.phase, 'pid' in s], [CHAT, 'codex', 'busy', false], 'its chat is the one Orca says was just asked this')
})
test('a wake moves nothing, and neither does a voice message: both say what does', () => {
  assert.match(codex(WAKE), /^\[crew\] The timer wrote this, not the owner\. This session is not the one the open commission is bound to, .*it goes on here as soon as they type any message in this chat, and stop\.$/)
  const kept = readFileSync(p.record, 'utf8'); writeFileSync(p.record, JSON.stringify({ ...JSON.parse(kept), amend: { commit: 'abcdef1' } })); assert.match(codex(WAKE), /Tell the owner in one line that it needs their go to go on here, and that they can ask you for that, and stop\.$/, 'a changed charter'); writeFileSync(p.record, kept)
  assert.match(codex('[voice] go on'), /^\[crew\] The guard is on\.\n\n\[crew\] The commission demo is still bound to the session that answered in this chat before you, on Claude, so no grant covers anything here yet\. Do no work on it.*Ask the owner to type any message here: with that it goes on in this chat\.$/s)
  assert.equal(p.json(p.active).tool, 'claude'); assert.equal(words().length, 2)
})
test('any message they type moves it, and it starts from the records, as after a compaction', () => {
  const said = codex(`${CARRIED}carry on with job 2`); assert.match(said, /^\[crew\] The guard is on\.\n\n\[crew\] The commission demo goes on here with this message: the owner switched this chat to Codex \(GPT\), and the grant stays as it was\. .*Your first reply is the recovery report\.\n\n\[Topping Out · commission demo · recovery after a new session\]/s); assert.match(said, /Charter: .*: unchanged/)
  const a = p.json(p.active); assert.deepEqual([a.tool, a.session, a.commit, a.previous], ['codex', 'cx-1', p.commit, 'claude session cl-1']); moved('switched this chat to Codex (GPT)', 'carry on with job 2')
  assert.equal(codex('and then the next one'), '[crew] The guard is on.'); assert.ok(words().at(-1).endsWith('[typed] and then the next one'))
  assert.equal(codex(LINE), '[crew] The guard is on.', 'a grant line of their own, for the grant it has, moves nothing'); assert.ok(words().at(-1).endsWith(`[typed] /goal ${LINE}`))
})
test('GPT\'s work under the grant', () => {
  assert.equal(codexCall('Bash', `${cd}git push origin HEAD:refs/heads/job-1`), null); assert.equal(p.lines('guard.jsonl').at(-1).act, 'push')
  assert.equal(codexCall('Bash', `git -C "${slash(p.records)}" status`), null)
  assert.match(codexCall('Bash', `${cd}git push --force origin HEAD:refs/heads/job-1`), /^\[crew\] /); assert.match(codexCall('Bash', `${cd}git push origin HEAD:refs/heads/job-1`, { agent_id: 'h' }), /helper agent/)
  assert.match(codexCall('apply_patch', `*** Begin Patch\n*** Update File: SOUL.md\n@@\n-a\n+b\n*** End Patch`), /own setup/); assert.equal(codexCall('apply_patch', `*** Begin Patch\n*** Add File: ${slash(p.records)}/notes.md\n+x\n*** End Patch`), null)
  // every file of a patch counts, wherever it stands, and what the log says is why it was refused
  for (const order of [['notes.md', 'SOUL.md', 'more.md'], ['SOUL.md', 'notes.md']]) { assert.match(codexCall('apply_patch', `*** Begin Patch\n${order.map((f) => `*** Update File: ${f}\n@@\n-a\n+b\n`).join('')}*** End Patch`), /own setup/, String(order)); assert.match(p.lines('guard.jsonl').at(-1).path, /SOUL\.md$/) }
  const both = `${cd}git push origin HEAD:refs/heads/job-1 && apply_patch <<'E'\n*** Begin Patch\n*** Add File: notes.md\n+x\n*** End Patch\nE`; assert.equal(codexCall('Bash', both), null); assert.equal(p.lines('guard.jsonl').at(-1).act, 'push', 'an allowed push is logged, whatever stands beside it')
  for (const open of ['pwsh -NoLogo', 'bash', 'python -i']) assert.match(codexCall('Bash', open), /Don't leave a shell or an interpreter open/, open)
  assert.match(codexCall('mcp__codex_apps__github_merge_pull_request', undefined), /plain `gh` and `git` commands/)
  assert.deepEqual([p.lines('guard.jsonl').at(-1).slug, p.lines('guard.jsonl').at(-1).tool], ['demo', 'mcp__codex_apps__github_merge_pull_request'])
})
test('a wake on GPT, and what isn\'t anybody\'s message', () => {
  const n = words().length; assert.match(codex(WAKE), /^\[crew\] The timer wrote this, not the owner\..*Why you were woken/s); assert.equal(p.lines('wakes.jsonl').at(-1).bound, true)
  assert.equal(codex('merge it', { agent_id: 'h' }), '', 'a helper\'s order'); assert.match(codex('Continue where you left off.'), /usage limit has reset/); assert.equal(words().length, n)
})
test('how a turn on GPT ended', () => {
  run('codex', ['state', 'Stop'], cx({ hook_event_name: 'Stop', agent_id: 'h' })); assert.equal(known('cx-1').phase, 'busy', 'a helper that is done ends nothing')
  run('codex', ['state', 'Stop'], cx({ hook_event_name: 'Stop' })); assert.deepEqual([known('cx-1').phase, known('cx-1').background, known('cx-1').chat], ['idle', 0, CHAT])
  codex('go on'); run('codex', ['state', 'SessionStart'], cx({ source: 'resume' })); assert.equal(known('cx-1').phase, 'busy', 'only Orca can say whether that turn was cut off')
})
test('switched to Gemini: the same, once for each message and not for each model call', () => {
  const said = agy(`${CARRIED}go on`); assert.match(said, /^\[crew\] Your project is .*\n\n\[crew\] The guard is on\.\n\n\[crew\] The commission demo goes on here with this message: the owner switched this chat to Antigravity \(agy\).*\n\n\[Topping Out · commission demo · recovery after a new session\]/s)
  assert.deepEqual([p.json(p.active).tool, p.json(p.active).session, p.json(p.active).previous], ['agy', 'ag-1', 'codex session cx-1']); moved('switched this chat to Antigravity (agy)', 'go on')
  const n = words().length; assert.equal(model(), ''); assert.equal(words().length, n); assert.ok(existsSync(join(p.records, 'foreman/commissions/demo/.hooks/heartbeat')))
  for (let k = 1; k < 3; k++) { assert.equal(agy('yes'), '[crew] The guard is on.'); model(); assert.equal(words().length, n + k, 'the same word twice is two messages') }
})
test('Gemini\'s work under the grant', () => {
  assert.equal(agyCall('run_command', { CommandLine: `${cd}git push origin HEAD:refs/heads/job-2` }), null); assert.match(agyCall('run_command', { CommandLine: `${cd}git push -f origin HEAD:refs/heads/job-2` }), /^\[crew\] /)
  assert.match(agyCall('run_command', { CommandLine: `${cd}git push origin HEAD:refs/heads/job-2` }, { conversationId: 'helper' }), /helper agent/); assert.match(agyCall('write_file', { Path: join(p.bot, 'SOUL.md'), Content: 'x' }), /own setup/)
  assert.match(agyCall('manage_task', { Action: 'send_input', Input: 'git push origin HEAD:refs/heads/job-2\n', TaskId: 'x' }), /can't tell which folder/); assert.equal(agyCall('read_file', { Path: 'x' }), null)
})
test('Gemini goes on by itself, and its helpers are not the chat', () => {
  const stop = (more) => run('agy', ['state', 'Stop'], ag({ hookEventName: 'Stop', fullyIdle: true, error: '', ...more }), env), s = () => known('ag-1')
  assert.equal(stop({ conversationId: 'helper' }), '{}\n'); assert.equal(s().phase, 'busy'); assert.equal(stop({ error: 'quota' }), '{}\n'); assert.equal(s().phase, 'busy', 'a turn that failed: Orca says how')
  stop({ fullyIdle: false }); assert.deepEqual([s().phase, s().background], ['idle', 1])
  const n = words().length; assert.equal(model({ conversationId: 'helper', lastUserInput: 'push it' }), ''); assert.equal(s().phase, 'idle')
  assert.equal(model({ invocationNum: 0 }), '', 'its background work ended: the message it is given is the old one'); assert.deepEqual([s().phase, s().background, words().length], ['busy', 0, n]); stop(); assert.equal(s().phase, 'idle')
  assert.match(agy(WAKE), /The timer wrote this/); model(); assert.equal(words().length, n)
})
test('a compaction on Gemini brings the recovery and the project back', () => {
  appendFileSync(transcript, JSON.stringify({ type: 'CHECKPOINT', step_index: 40, content: 'what it kept' }) + '\n')
  assert.match(model(), /^\[crew\] Your project is .*\n\n\[Topping Out · commission demo · recovery after a compaction\]/s); assert.equal(model(), '')
})
test('and back to Claude, and in a chat that was cleared', () => {
  const said = claude(`${CARRIED}go on`, { session: 'cl-2' }); assert.match(said, /^\[crew\] The commission demo goes on here with this message: the owner switched this chat to Claude.*\n\n\[Topping Out · commission demo · recovery after a new session\]/s); assert.deepEqual([p.json(p.active).tool, p.json(p.active).session], ['claude', 'cl-2'])
  assert.match(claude('hello', { session: 'cl-3' }), /the owner cleared this chat, and the grant stays as it was/); assert.equal(p.json(p.active).session, 'cl-3'); moved('cleared this chat', 'hello')
  assert.match(claude(LINE, { session: 'cl-4' }), /^\[Topping Out · commission demo · recovery after a new session\]/, 'a line of their own still works, with or without /goal'); assert.equal(p.json(p.active).session, 'cl-4')
})
test('another chat of the same bot is left in peace, and one that only may be the same takes a go', () => {
  opened('hello'); assert.equal(claude('hello', { session: 'cl-9', chat: 'chat-2' }), '')
  const later = { session: 'cl-8', chat: 'a later id of a cleared chat' }; assert.match(claude('hello', later), /still bound to the session that answered in this chat before you, so no grant.*Run `node ".*\/engine\/ready\.mjs" demo` and ask for the owner's go/s); assert.equal(p.json(p.active).session, 'cl-4')
  opened('hello', { self: true }); assert.match(claude('hello', later), /goes on here with this message/, 'Orca says it is this one'); assert.equal(p.json(p.active).session, 'cl-8')
})
test('a changed charter takes a new go here too, and a finished commission none', () => {
  const was = readFileSync(p.record, 'utf8'), set = (more) => writeFileSync(p.record, JSON.stringify({ ...JSON.parse(was), ...more })), c = JSON.parse(was), late = { session: 'cl-10', chat: 'a later id of a cleared chat' }
  set({ amend: { commit: 'fedcba987', at: '2026-01-10T01:00:00Z' }, charter: { ...c.charter, commit: 'fedcba987' } }); assert.match(claude('go on', late), /still bound.*charter was changed since the owner's last grant, so say what changed\. Run `node ".*ready\.mjs" demo` and ask/s); assert.equal(p.json(p.active).session, 'cl-8')
  set({ closed: { met: true } }); assert.equal(claude('hello', late), ''); assert.equal(p.json(p.active).session, 'cl-8'); writeFileSync(p.record, was)
})

// ---------- the gate: Codex and agy let a call through when their hook breaks ----------
const gate = (tool, input, { home = p.home, engine = join(REPO, 'engine'), env: e = {} } = {}) => spawnSync(process.execPath, [join(engine, 'gate.mjs'), tool, '--home', home], { input: typeof input === 'string' ? input : JSON.stringify(input), encoding: 'utf8', env: { ...process.env, ...e } })
const push = `${cd}git push --force origin HEAD:refs/heads/x`
test('the gate passes the guard\'s answers on', () => {
  const c = (command) => gate('codex', cx({ tool_name: 'Bash', tool_input: { command } })), a = (CommandLine) => gate('agy', ag({ toolCall: { name: 'run_command', args: { CommandLine } } }))
  assert.equal(c('ls').stdout, ''); assert.match(reason(c(push).stdout), /^\[crew\] /); assert.equal(a('ls').stdout, '{}\n'); assert.equal(JSON.parse(a(push).stdout).decision, 'deny')
})
test('and refuses when the guard gives none', () => {
  // one that ends well without a word is broken too, and what is said of a broken one is the error itself
  const quiet = join(p.top, 'quiet'); cpSync(join(REPO, 'engine'), join(quiet, 'engine'), { recursive: true })
  for (const [text, why] of [['', /it gave no answer/], ["throw new Error('the disk is full')", /so this was refused: Error: the disk is full\. Tell the owner/]]) {
    writeFileSync(join(quiet, 'engine', 'hook.mjs'), text)
    for (const t of ['codex', 'agy']) { const out = JSON.parse(gate(t, {}, { home: quiet, engine: join(quiet, 'engine') }).stdout); assert.match(t === 'agy' ? out.reason : out.hookSpecificOutput.permissionDecisionReason, why, t) }
  }
  const home = join(p.top, 'broken'), engine = join(home, 'engine'); cpSync(join(REPO, 'engine'), engine, { recursive: true }); writeFileSync(join(engine, 'guard.mjs'), 'broken(')
  for (const [name, input, more, why] of [['a broken file', {}, { engine, home }, /SyntaxError|broken/], ['no time', {}, { env: { CREW_GATE_MS: '1' } }, /took too long/], ['input nobody can read', 'not json', {}, /no readable input/], ['no tool named', {}, {}, /no tool to check/], ['a patch with no file in it', cx({ tool_name: 'apply_patch', tool_input: {} }), {}, /can't read which file/]]) {
    const c = gate('codex', input, more), h = JSON.parse(c.stdout).hookSpecificOutput; assert.equal(c.status, 0, name); assert.equal(h.permissionDecision, 'deny', name); assert.match(h.permissionDecisionReason, /^\[crew\] the guard failed, so this was refused: /, name); assert.match(h.permissionDecisionReason, why, name)
    const a = JSON.parse(gate('agy', name === 'a patch with no file in it' ? ag({ toolCall: { name: 'write_file', args: {} } }) : input, more).stdout); assert.equal(a.decision, 'deny', name); assert.match(a.reason, why, name)
  }
})
