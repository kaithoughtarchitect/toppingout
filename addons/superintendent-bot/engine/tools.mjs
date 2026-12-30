// The three programs the Superintendent can run on: Claude Code, Codex and agy (Antigravity's). The rest of the crew
// speaks Claude Code's words. This file turns what the other two give their hooks into those, and the crew's answers
// into what each one reads.
//
// Every shape here was seen in live runs of Codex 0.180.0 and agy 1.6.4, started the way Orca starts them.

const WIN = process.platform === 'win32'

/** By Topping Out's name for each: Orca's own name for it, and the one the owner knows. */
export const TOOLS = {
  claude: { agent: 'claude', name: 'Claude' },
  codex: { agent: 'codex', name: 'Codex (GPT)' },
  agy: { agent: 'antigravity', name: 'Antigravity (agy)' }
}
/** Topping Out's name for the agent Orca runs a bot on; null for one the crew has no guard for. */
export const toolOf = (agent) => Object.keys(TOOLS).find((t) => TOOLS[t].agent === agent) ?? null
/** The line Topping Out's hook binds a session on. The owner may paste one, and never has to: engine/hook.mjs writes it out. */
export const grantLine = ({ charter, commit }) => `/goal commission: ${charter} @ ${commit}, until done or stopped`

/** What a hook was given, under Claude Code's names. A helper of agy's has a conversation of its own under the chat's. */
export function read(tool, i) {
  if (tool !== 'agy') return { ...i, helper: !!i.agent_id }
  const session = i.rootConversationId || i.conversationId
  return {
    session_id: session, helper: i.conversationId !== session, cwd: i.cwd || i.workspacePaths?.[0], transcript_path: i.transcriptPath,
    prompt: i.lastUserInput ?? '', tool_name: i.toolCall?.name, tool_input: i.toolCall?.args, idle: i.fullyIdle, error: i.error, ended: i.terminationReason
  }
}

/** Texts for the model, beside a message or at the start of a session. */
export function context(tool, event, texts) {
  if (!texts.length) return tool === 'agy' ? '{}' : ''
  if (tool === 'agy') return JSON.stringify({ injectSteps: texts.map((t) => ({ systemMessage: { systemMessage: t } })) })
  const all = texts.join('\n\n')
  return tool === 'codex' ? JSON.stringify({ hookSpecificOutput: { hookEventName: event, additionalContext: all } }) : all
}
/** The text in Topping Out's answer, whichever program it was made for. */
export function textOf(tool, answer) {
  if (!answer.trim()) return ''
  if (tool === 'claude') return answer.trim()
  const a = JSON.parse(answer)
  return tool === 'codex' ? a.hookSpecificOutput?.additionalContext ?? '' : (a.injectSteps ?? []).map((s) => s.systemMessage?.systemMessage ?? '').join('\n\n')
}

/** Sends a turn that is about to end on, with this as the reason. One answer does for all three. */
export const onwardAnswer = (reason) => JSON.stringify({ decision: 'block', reason })

/** The guard's answer to a call: a reason refuses it. With nothing against it "{}" outside Claude, so that no answer at all
 *  is a fault there (engine/gate.mjs). Never "allow": that would also answer agy's own question to the owner. */
export function verdict(tool, reason) {
  if (!reason) return tool === 'claude' ? '' : '{}'
  return JSON.stringify(tool === 'agy' ? { decision: 'deny', reason } : { hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: reason } })
}

const PATCHED = /^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)[ \t\r]*$/gm
/**
 * The calls one tool call stands for, under Claude Code's names, for the guard to judge each: { tool, input }, and
 *   either  on Windows both programs run PowerShell unless told otherwise, and don't say: read it as Bash too
 *   typed   what it leaves running can be typed into later, and no hook sees that
 *   cwd     null when nobody can say where it runs
 */
export function callsOf(tool, { tool_name: name, tool_input }) {
  const input = tool_input ?? {}
  if (tool === 'claude') return [{ tool: name, input }]
  const shell = (command, more) => ({ tool: WIN ? 'PowerShell' : 'Bash', input: { command: String(command ?? '') }, either: WIN, ...more })
  const edits = (files) => { if (!files.length || files.some((f) => !f)) throw new Error(`the guard can't read which file ${name} changes`); return files.map((file_path) => ({ tool: 'Edit', input: { file_path } })) }
  if (tool === 'codex') {
    const files = [...String(input.command ?? '').matchAll(PATCHED)].map((m) => m[1])
    if (name === 'apply_patch') return edits(files)
    if (name === 'Bash') return [shell(input.command, { typed: true }), ...(files.length ? edits(files) : [])]
    return [{ tool: /request_user_input/.test(name) ? 'AskUserQuestion' : name, input }]
  }
  if (name === 'run_command') return [shell(input.CommandLine)]
  if (name === 'manage_task' && /^send_input$/i.test(input.Action)) return [shell(input.Input, { cwd: null })]
  if (/^(write_file|edit_file|write_to_file|(multi_)?replace_file_content)$/.test(name)) return edits([input.Path ?? input.TargetFile])
  if (name === 'call_mcp_tool') return [{ tool: `mcp__${input.ServerName}__${input.ToolName}`, input: input.Arguments ?? {} }]
  return [{ tool: { ask_question: 'AskUserQuestion', schedule: 'CronCreate' }[name] ?? name?.replace(/^mcp_(?!_)/, 'mcp__'), input }]
}
