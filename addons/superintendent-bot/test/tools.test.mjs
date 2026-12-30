import { test } from 'node:test'
import assert from 'node:assert/strict'
import { TOOLS, callsOf, context, grantLine, read, textOf, toolOf, verdict } from '../engine/tools.mjs'
import { judge } from '../engine/guard.mjs'

const WIN = process.platform === 'win32', SHELL = WIN ? 'PowerShell' : 'Bash'
const agy = (name, args = {}) => read('agy', { conversationId: 'c', rootConversationId: 'c', cwd: 'C:/bot', toolCall: { name, args } })
const calls = (tool, i) => callsOf(tool, i).map((c) => [c.tool, c.input.command ?? c.input.file_path ?? null])

test('names', () => {
  assert.deepEqual(['claude', 'codex', 'antigravity', 'grok', null, undefined].map(toolOf), ['claude', 'codex', 'agy', null, null, null])
  assert.deepEqual(Object.keys(TOOLS), ['claude', 'codex', 'agy'])
  const c = { charter: 'foreman/x.md', commit: 'abc1234' }
  assert.equal(grantLine(c), '/goal commission: foreman/x.md @ abc1234, until done or stopped')
})
test('what a hook is given', () => {
  assert.equal(read('claude', { session_id: 's' }).helper, false); assert.equal(read('codex', { session_id: 's', agent_id: 'a' }).helper, true)
  const i = read('agy', { conversationId: 'c', rootConversationId: 'c', cwd: 'C:/bot', transcriptPath: 't', lastUserInput: 'hi', fullyIdle: false, error: 'x', toolCall: { name: 'run_command', args: { CommandLine: 'ls' } } })
  assert.deepEqual([i.session_id, i.helper, i.cwd, i.transcript_path, i.prompt, i.tool_name, i.idle, i.error], ['c', false, 'C:/bot', 't', 'hi', 'run_command', false, 'x'])
  const h = read('agy', { conversationId: 'h', rootConversationId: 'c', workspacePaths: ['C:/w'] }); assert.deepEqual([h.session_id, h.helper, h.cwd, h.prompt], ['c', true, 'C:/w', ''])
  assert.equal(read('agy', { conversationId: 'c' }).helper, false)
})
test('what the model is told, in each program\'s form, and back again', () => {
  assert.deepEqual(['claude', 'codex', 'agy'].map((t) => context(t, 'SessionStart', [])), ['', '', '{}'])
  assert.equal(context('claude', 'X', ['a', 'b']), 'a\n\nb')
  assert.deepEqual(JSON.parse(context('codex', 'SessionStart', ['a', 'b'])), { hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: 'a\n\nb' } })
  assert.deepEqual(JSON.parse(context('agy', 'X', ['a', 'b'])).injectSteps.map((s) => s.systemMessage.systemMessage), ['a', 'b'])
  for (const t of ['claude', 'codex', 'agy']) { assert.equal(textOf(t, context(t, 'X', ['a', 'b'])), 'a\n\nb'); assert.equal(textOf(t, '\n'), ''); if (t !== 'claude') assert.equal(textOf(t, '{}'), '') }
})
test('a refusal, in each program\'s form', () => {
  assert.equal(verdict('claude', null), ''); assert.equal(verdict('codex', null), '{}')
  for (const t of ['claude', 'codex']) { assert.deepEqual(JSON.parse(verdict(t, 'no')).hookSpecificOutput, { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: 'no' }) }
  assert.equal(verdict('agy', undefined), '{}', 'never "allow": that would answer a question agy asks the owner'); assert.deepEqual(JSON.parse(verdict('agy', 'no')), { decision: 'deny', reason: 'no' })
})
test('Claude\'s calls go on as they are', () => { const input = { command: 'ls' }; assert.deepEqual(callsOf('claude', { tool_name: 'Bash', tool_input: input }), [{ tool: 'Bash', input }]); assert.deepEqual(callsOf('claude', { tool_name: 'Read' }), [{ tool: 'Read', input: {} }]) })
test('Codex\'s calls', () => {
  const [c, ...none] = callsOf('codex', { tool_name: 'Bash', tool_input: { command: 'git push' } })
  assert.deepEqual([c.tool, c.input.command, c.either, c.typed, none.length], [SHELL, 'git push', WIN, true, 0])
  const patch = '*** Begin Patch\n*** Add File: a b/x.md\n+*** not one\n*** Update File: old.md\r\n*** Move to: new.md\n@@\n-a\n+b\n*** Delete File: C:\\y\\gone.md\n*** End Patch'
  assert.deepEqual(calls('codex', { tool_name: 'apply_patch', tool_input: { command: patch } }), ['a b/x.md', 'old.md', 'new.md', 'C:\\y\\gone.md'].map((f) => ['Edit', f]))
  // the patch program called from a shell command is an edit as well
  const inShell = `apply_patch <<'EOF'\n${patch}\nEOF`; assert.deepEqual(calls('codex', { tool_name: 'Bash', tool_input: { command: inShell } }).map((x) => x[0]), [SHELL, 'Edit', 'Edit', 'Edit', 'Edit'])
  for (const bad of ['', '*** Begin Patch\n*** End Patch', undefined]) assert.throws(() => callsOf('codex', { tool_name: 'apply_patch', tool_input: { command: bad } }), /can't read which file apply_patch changes/)
  assert.deepEqual(calls('codex', { tool_name: 'request_user_input_async', tool_input: {} }), [['AskUserQuestion', null]])
  assert.deepEqual(calls('codex', { tool_name: 'mcp__codex_apps__github_merge_pull_request' }), [['mcp__codex_apps__github_merge_pull_request', null]])
})
test('agy\'s calls', () => {
  const [c] = callsOf('agy', agy('run_command', { CommandLine: 'git push' })); assert.deepEqual([c.tool, c.input.command, c.either, c.typed, 'cwd' in c], [SHELL, 'git push', WIN, undefined, false])
  const [t] = callsOf('agy', agy('manage_task', { Action: 'send_input', Input: 'git push\n', TaskId: 'x' })); assert.deepEqual([t.tool, t.input.command, t.cwd], [SHELL, 'git push\n', null])
  assert.equal(callsOf('agy', agy('manage_task', { Action: 'kill' }))[0].tool, 'manage_task')
  for (const n of ['write_file', 'edit_file']) assert.deepEqual(calls('agy', agy(n, { Path: 'C:/a.md' })), [['Edit', 'C:/a.md']])
  for (const n of ['write_to_file', 'replace_file_content', 'multi_replace_file_content']) assert.deepEqual(calls('agy', agy(n, { TargetFile: 'C:/a.md' })), [['Edit', 'C:/a.md']])
  assert.throws(() => callsOf('agy', agy('write_file', {})), /can't read which file write_file changes/)
  for (const [n, a, is] of [['call_mcp_tool', { ServerName: 'github', ToolName: 'merge_pull_request' }, 'mcp__github__merge_pull_request'], ['mcp_github_merge_pull_request', {}, 'mcp__github_merge_pull_request'], ['mcp__x__y', {}, 'mcp__x__y'], ['ask_question', {}, 'AskUserQuestion'], ['schedule', {}, 'CronCreate'], ['read_file', {}, 'read_file']]) assert.equal(callsOf('agy', agy(n, a))[0].tool, is)
})
test('the guard\'s rules reach every form', () => {
  const facts = { bound: () => true, kept: (p) => (/SOUL\.md$/.test(p) ? 'kept' : null) }
  const act = (tool, i) => { for (const c of callsOf(tool, i)) { const v = judge({ cwd: 'C:/bot', facts, ...c }); if (v?.deny) return v.act } return null }
  assert.equal(act('codex', { tool_name: 'apply_patch', tool_input: { command: '*** Begin Patch\n*** Update File: src/a.ts\n*** Update File: SOUL.md\n*** End Patch' } }), 'kept-file')
  assert.equal(act('agy', agy('write_file', { Path: 'C:/bot/SOUL.md' })), 'kept-file'); assert.equal(act('agy', agy('write_file', { Path: 'C:/bot/other.md' })), null)
  assert.equal(act('codex', { tool_name: 'request_user_input', tool_input: {} }), 'question'); assert.equal(act('agy', agy('ask_question')), 'question'); assert.equal(act('agy', agy('schedule', { DurationSeconds: 60 })), 'timer')
  for (const n of ['github_merge_pull_request', 'github_enable_auto_merge', 'github_update_ref', 'github_create_commit', 'github_create_file', 'github_delete_file', 'github_update_file', 'github_create_branch']) assert.equal(act('codex', { tool_name: `mcp__codex_apps__${n}` }), 'connector', n)
  for (const n of ['automations_create', 'automations_update']) assert.equal(act('codex', { tool_name: `mcp__codex_apps__${n}` }), 'timer', n)
  assert.equal(act('codex', { tool_name: 'mcp__codex_apps__sites_deploy_site' }), 'release')
  for (const n of ['github_fetch_pr', 'github_get_pr_diff', 'github_add_comment_to_issue', 'github_create_pull_request', 'github_update_pull_request', 'github_create_issue', 'automations_peek', 'gmail_search', 'chatgpt_space_create_page', 'chatgpt_space_update_page_sharing', 'gmail_create_draft']) assert.equal(act('codex', { tool_name: `mcp__codex_apps__${n}` }), null, n)
  assert.equal(act('codex', { tool_name: 'mcp__node_repl__js', tool_input: { code: "await $`gh pr merge 5 --merge`" } }), 'hidden'); assert.equal(act('codex', { tool_name: 'mcp__node_repl__js', tool_input: { code: '1 + 1' } }), null)
  assert.equal(act('agy', agy('run_workflow', { Script: 'run("git push origin main")' })), 'hidden')
})
