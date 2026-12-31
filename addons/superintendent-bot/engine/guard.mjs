// The guard's rules: may the Superintendent run this command, make this edit, or call this tool?
//
// It reads no file and calls no program itself. It asks `facts` (engine/crew.mjs, guardFacts) for what it needs, so
// every rule can be tested with made-up facts. The grant rules are Topping Out's (RULES.md, "A commission"): this file
// only stops the acts those rules never cover, and the ones they cover while a grant is missing, changed or on hold.
//
// It is a guard rail, not a sandbox. It reads the command it is given: a merge inside a script file is not seen here.
import { commands, computed, nameOf, nativePath } from './shell.mjs'

// a command with none of these words is let through before anything is read, so ordinary work costs nothing
const WATCHED = new RegExp([
  'push|send-pack|merge|land_tested|\\bapi\\b|api\\.github|\\brelease\\b|\\brepo\\b|\\bworkflow\\b|\\balias\\b|-e(c|n)\\w*\\s',
  'publish|deploy|--prod|promote|\\bupload\\b|release-it|supabase|terraform|tofu|pulumi|kubectl|helm|\\bmake\\b',
  'automations|look-around|new-chat|chats\\s+close|\\bbot\\s+set\\b|schtasks|crontab|scheduledtask',
  '\\bstash\\b|\\bcheckout\\b|\\bswitch\\b|\\brestore\\b|\\breset\\b|\\bclean\\b|\\b(rm|rmdir|ri|del|rd|mv|move)\\b|(remove|move|rename)-item',
  'commission|OWNER-WORDS|\\.active\\.json|\\.hooks|SOUL\\.md|\\.claude|settings(\\.local)?\\.json|\\bcrew\\b'].join('|'), 'i')
const EDITS = new Set(['Edit', 'Write', 'MultiEdit', 'NotebookEdit'])
const TIMERS = new Set(['CronCreate', 'ScheduleWakeup', 'RemoteTrigger'])
// connectors that merge or push by themselves, and on a code host the ones that write there without a commit of the Superintendent's
const CONNECTOR_ACT = /merge_?(pull|pr\b|pr_|branch|request)|auto_?merge|push_files|create_or_update_file/i
const HOST = /git(hub|lab|ea)|bitbucket/i, HOST_ACT = /(create|update|delete)_(file|ref|branch|commit|tree|release|repository)$/i
const CONNECTOR_TIMER = /(^|_)automations?_(create|update)$/i, CONNECTOR_SHIP = /(^|_)deploy(_|$)/i

// a merge or a push written inside something else: a script on a pipe, a piece of code, words typed into a terminal
const NEAR = '["\'\\s,\\w\\-/\\\\:=.$\\[\\]{}@]{0,160}?["\'\\s,]'
const ACT = new RegExp(`\\bgit(\\.exe)?\\b${NEAR}push\\b|\\bgh(\\.exe)?\\b${NEAR}merge\\b|/pulls/[^/\\s]+/merge\\b|mergePullRequest|land_tested\\.sh`, 'i')
const CODE = /^(node|python[\d.]*|py|perl|ruby|deno|bun)$/
const CODE_FLAG = /^(-e|-c|-p|-pe|--eval|--print)$/
// programs that go on reading commands while they run, when nothing is given to them to start with
const PROMPTS = /^(sh|bash|zsh|dash|ksh|fish|nu|powershell|pwsh|cmd|node|python[\d.]*|py|deno|bun|irb|ruby|perl|php)$/
const INSIDE = /^(docker|podman|kubectl)$/
const LEFT_OPEN = /\b(pwsh|powershell)(\.exe)?\s[^\n;|&]*-noe\w*|\bcmd(\.exe)?\s[^\n;|&]*\/{1,2}k\b|^\s*wsl(\.exe)?(\s+(-d|--distribution|-u|--user)\s+\S+)*\s*$/im
// a call that runs a program or asks a server, with the merge or push on the same line: prose about one doesn't count
const CODE_ACT = new RegExp(`(subprocess\\.\\w+|os\\.system|popen|exec(File)?(Sync)?|spawn(Sync)?|\\bsystem|\\brun|\\bfetch|urlopen|requests\\.\\w+)\\s*\\([^\\n]{0,200}?(${ACT.source})`, 'i')
// programs whose words are text to them, never a command to run
const TAKES_TEXT = /^(git|gh|orca(-ide|-dev)?|echo|printf|cat|e?grep|fgrep|rg|ag|sed|g?awk|jq|tee|head|tail|test|\[\[?|sort|find|ls|write-\w+|select-string|sls|findstr|set-clipboard|clip|claude|codex|pi|agy)$/
const REMOVES = new Set(['rm', 'del', 'erase', 'rmdir', 'rd', 'unlink', 'mv', 'move', 'ren', 'rename', 'remove-item', 'ri', 'move-item', 'mi', 'rename-item', 'rni'])
const WRITES = new Set(['truncate', 'tee', 'touch', 'set-content', 'sc', 'add-content', 'ac', 'out-file', 'new-item', 'ni', 'clear-content', 'clc'])
const COPIES = new Set(['cp', 'copy', 'install', 'ln', 'copy-item', 'cpi', 'ci'])

const allow = (act, detail = {}) => ({ act, deny: null, ...detail })
const deny = (act, why, detail = {}) => ({ act, deny: why, ...detail })
const PLAIN = 'Run the merge or the push as a plain command of its own.'
const WORKED_OUT = /\$\(.*\)|`.*`|\$\{[^}]*\}|\$(env|script|global|local|private|using|variable):\w+/gis   // a ":" in here is no part of what a push names
const TAGS = 'Tags are the owner\'s: one can start a release.'
const TIMER = 'The Superintendent has one timer, and it is the owner\'s. To wait for something, run a background command in this chat.'

/**
 * null when the call is none of the guard's business; otherwise { act, deny }, where deny is null for an act that may
 * go ahead and the reason for one that may not. A command is refused when any part of it is.
 *
 * either: nobody said whether PowerShell or Bash runs it. An act that only the other one would see is refused, and so is
 * one the other would refuse for what it is. Not for being unreadable: PowerShell's own forms always are, read as Bash.
 */
export function judge({ either = false, ...call }) {
  const v = judged(call)
  if (!either || v?.deny) return v
  const other = judged({ ...call, typed: false, tool: call.tool === 'Bash' ? 'PowerShell' : 'Bash' })
  return other && (!v || (other.deny && other.act !== 'hidden')) ? deny('hidden', `The guard can't read this command with certainty: PowerShell and Bash would each run something else. ${PLAIN} If it only holds text about one, write that text with your file tool.`) : v
}

/** typed: words can be typed later into whatever this leaves running, and nothing checks them. */
function judged({ tool, input = {}, cwd = process.cwd(), subagent = false, typed = false, facts }) {
  if (TIMERS.has(tool)) return deny('timer', TIMER)
  if (tool === 'AskUserQuestion') return facts.bound() ? deny('question', 'Ask in the chat, as a plain message. A question box holds this chat up until somebody clicks, and only what the owner types here counts as their word.') : null
  if (tool === 'Agent' && input.isolation === 'remote') return deny('remote', 'An agent in the cloud works where no guard and no grant can be checked. Run it here, without `isolation: "remote"`.')
  if (/^mcp__/.test(tool ?? '')) {
    const name = tool.replace(/-/g, '_')
    if (CONNECTOR_ACT.test(name) || (HOST.test(name) && HOST_ACT.test(name))) return deny('connector', 'Merge and push with plain `gh` and `git` commands, so the guard can check them.')
    if (CONNECTOR_TIMER.test(name)) return deny('timer', TIMER)
    if (CONNECTOR_SHIP.test(name)) return deny('release', 'A release or a deploy is the owner\'s act: no commission covers it.')
  }
  if (EDITS.has(tool)) {
    const path = input.file_path || input.notebook_path || ''
    const why = facts.kept(path, cwd)
    return why ? deny('kept-file', why, { path }) : null
  }
  const text = String(input.command ?? '')                                                 // Bash, PowerShell, Monitor, and any other tool that takes one
  if ([input.code, input.script, input.Script].some((c) => typeof c === 'string' && ACT.test(c))) return deny('hidden', 'This runs a merge or a push from inside a piece of code. Run it as a plain command of its own.')
  if (typed && (LEFT_OPEN.test(text) || commands(text, { cwd, powershell: tool === 'PowerShell' }).some(staysOpen))) {
    return deny('open-shell', 'Don\'t leave a shell or an interpreter open: nothing checks what is typed into it later. Run each command by itself, or give the shell its script with the command.')
  }
  if (!WATCHED.test(text)) return null
  if (tool === 'PowerShell') {                                                            // [IO.File]::WriteAllText("path", ...), or with the path in a variable
    const named = new Map([...text.matchAll(/\$(\w+)\s*=\s*(["'])([^"'\n]+)\2/g)].map((m) => [m[1].toLowerCase(), m[3]]))
    for (const m of text.matchAll(/\]::(?:Write|Append|Delete|Move|Copy|Replace|Create)\w*\(((?:"[^"\n]*"|'[^'\n]*'|[^;\n"'])*)/gi)) {     // up to the end of this statement
      for (const [, path, name] of m[1].matchAll(/["']([^"'\n]+)["']|\$(\w+)/g)) { const at = path ?? named.get(name.toLowerCase()), why = at && facts.kept(at, cwd, true); if (why) return deny('kept-file', why, { path: at }) }
    }
  }
  const x = { text, subagent, facts, line: [] }                                            // line: the git commands before this one
  let last = null, pushed = false
  const merged = new Set()
  for (const c of commands(text, { cwd, powershell: tool === 'PowerShell' })) {
    const v = one(c, x) ?? stray(c, x)
    if (nameOf(c.argv[0]) === 'git') x.line.push(gitWords(c))
    if (!v) continue
    if (v.deny) return v
    if (v.act === 'merge' && pushed) return deny('merge', 'Merge in a command of its own, after the push: the guard compares the pull request with what was read, and a push in the same line can change it in between.')
    if (v.carries && merged.size) return deny('push', 'Push in a command of its own, after the merge: a merge comes with the close of its job, and only then does the next branch go on.')
    pushed ||= /^(push|push-records|delete-branch)$/.test(v.act)                            // the last two can carry another branch along
    if (v.act === 'merge' && merged.add(v.pr ?? v.head).size > 1) return deny('merge', 'One merge per command: each merge is checked on main before the next one.')
    last = v
  }
  return last
}

/** Whether a command leaves a program running that waits for the next one: a shell, an interpreter or a remote login with nothing to do. */
function staysOpen({ argv, piped, body, raw }) {
  if (piped || body !== null || /(^|[^<])<[^<(]/.test(raw)) return false
  const name = nameOf(argv[0]), args = plain(argv.slice(1)), given = args.filter((w) => !/^[-/]/.test(w))
  if (INSIDE.test(name)) return PROMPTS.test(nameOf(given.at(-1)))
  if (name === 'ssh') { const at = args.filter((w, i) => !/^-/.test(w) && !/^-[bcDEeFIiJLlmOopQRSWw]$/.test(args[i - 1] ?? '')); return at.length < 2 && !/^git@/.test(at[0] ?? '') }   // a git host gives no shell
  return PROMPTS.test(name) && (args.some((w) => /^(-i|--interactive)$/.test(w)) || (!given.length && args.every((w) => /^(-[a-z]?|-nol\w*|-nop\w*|--?login|-ex\w*)$/i.test(w) && !/^-[Vvhcemp]$/.test(w))))
}

function one(c, x) {
  let name = nameOf(c.argv[0])
  if (c.hidden === 'text') return ACT.test(c.raw) ? deny('hidden', `The guard can't read this command to its end: a quote or a heredoc in it never closes. ${PLAIN}`) : null
  if (c.hidden) {
    if (!/orca/i.test(c.argv[0] ?? '')) return ACT.test(x.text.replace(/[()]/g, '')) || /^(powershell|pwsh)$/.test(name) ? deny('hidden', `This runs something the guard can't read. ${PLAIN}`) : null
    name = 'orca'                                                                         // "$ORCA_CLI_COMMAND"
  }
  const kept = keptWrite(c, name, x.facts)
  if (kept) return kept
  if (c.argv.includes('--help')) return null
  if (CODE.test(name) && (c.body !== null || c.argv.some((w) => CODE_FLAG.test(w))) && CODE_ACT.test(c.raw)) {
    return deny('hidden', 'This runs a merge or a push from inside a piece of code. Run it as a plain command of its own.')
  }
  const land = c.argv.findIndex((w) => nameOf(w) === 'land_tested.sh')
  if (land >= 0) return c.argv[land + 1] === 'land' ? merge({ dir: c.dir, remote: c.argv[land + 2] || null, head: c.argv[land + 4] || null }, x) : null
  const record = c.argv.findIndex((w) => nameOf(w) === 'commission.py')
  if (record >= 0) return commission(c.argv.slice(record + 1), c.dir, x)
  if (name === 'git') return git(c, x)
  if (name === 'gh') return gh(c, x)
  if (name === 'orca' || /^orca(-ide|-dev)$/.test(name)) return orca(c, x)
  if (WEB.test(name)) return web(c)
  if (name === 'crontab' ? !c.argv.includes('-l') : name === 'schtasks' ? c.argv.some((w) => /^\/{1,2}(create|change|run)$/i.test(w)) : /^(register|set|start)-scheduledtask$/.test(name)) {
    return deny('timer', TIMER)
  }
  return ships(name, c.argv) ? deny('release', 'Publishing a package or an image, and deploying, are the owner\'s acts: no commission covers them.') : null
}

/** A merge or a push handed to a program this file doesn't know: as its own words (`x git push`), or as one text (`ssh host "git push"`). */
function stray(c, x) {
  const name = nameOf(c.argv[0])
  if (c.hidden || TAKES_TEXT.test(name) || CODE.test(name)) return null
  for (let k = 1; k < c.argv.length; k++) {
    const w = c.argv[k]
    if (/^(git|gh)$/.test(nameOf(w))) { const v = one({ ...c, argv: c.argv.slice(k) }, x); if (v) return v }
    if (/\s/.test(w) && ACT.test(w) && commands(w, { cwd: c.dir ?? undefined }).some((d) => one(d, x))) return deny('hidden', `This hands a merge or a push to \`${name}\`. ${PLAIN}`)
  }
  return null
}

// ---------- merges ----------

function merge({ dir = null, remote = null, spec = null, pr = null, head = null, flags = [] }, { subagent, facts }) {
  const at = { pr, head }
  if (subagent) return deny('merge', 'A helper agent never merges. Hand the result back, and the Superintendent merges.', at)
  if (flags.some((f) => /^--admin\b/.test(f))) return deny('merge', '`--admin` steps round the checks on main. Merge without it; if GitHub refuses, that is a stop for the owner.', at)
  if (flags.some((f) => /^--auto\b/.test(f))) return deny('merge', '`--auto` merges later, whatever the head is by then. Merge the proven head once its gates pass.', at)
  if (pr === null && !head) return deny('merge', 'Write the PR\'s own number: `gh pr merge <number> --merge ...`. Without it the guard can\'t tell which PR this is.', at)
  const g = facts.grant()
  if (!g.ok) return deny('merge', g.why, at)
  const why = facts.elsewhere({ dir, remote, spec, gh: !remote }) || facts.held({ pr, head, dir }) || facts.narrowed({ pr, head, dir }) || facts.owes({ pr, head, dir, spec })
  return why ? deny('merge', why, at) : allow('merge', at)
}

// ---------- git ----------

const GIT_VALUE = new Set(['-c', '--namespace', '--exec-path', '--config-env', '--super-prefix'])
const GOES = /^(push|remote|url|branch)\./i                                                // settings that say where a push goes

/** Words without the shell's redirects. */
const plain = (words) => words.filter((w, k) => !/^(\d|&)?>|^</.test(w) && !/^((\d|&)?>>?|<|<<<)$/.test(words[k - 1] ?? ''))

/** A git command's parts: the folder it works in, the settings given for it alone, its subcommand and that one's words. */
function gitWords(c) {
  let dir = c.dir, j = 1
  const set = []
  if (Object.keys(c.env).some((k) => /^GIT_(DIR|WORK_TREE|NAMESPACE|CONFIG\w*)$/.test(k))) dir = null
  while (j < c.argv.length && c.argv[j].startsWith('-')) {
    const o = c.argv[j++]
    if (o === '-C') dir = nativePath(c.argv[j++], dir)
    else if (o === '--git-dir' || o === '--work-tree') { dir = null; j++ } else if (/^--(git-dir|work-tree)=/.test(o)) dir = null
    else if (GIT_VALUE.has(o)) { if (o === '-c') set.push(c.argv[j] ?? ''); j++ }
  }
  return { dir, set, sub: c.argv[j], args: plain(c.argv.slice(j + 1)), fed: c.fed }
}

/** Options and plain words apart. `value` says which options take the next word; `after` is what stands behind a --. */
function split(args, value = /^$/) {
  const flags = [], rest = []
  for (let k = 0; k < args.length; k++) {
    if (args[k] === '--') return { flags, rest, after: args.slice(k + 1) }
    if (!args[k].startsWith('-') || args[k] === '-') rest.push(args[k])
    else { flags.push(args[k]); if (value.test(args[k])) k++ }
  }
  return { flags, rest, after: null }
}

function git(c, x) {
  const g = gitWords(c)
  if (g.set.some((s) => /^alias\./i.test(s) && /push/.test(s)) || (g.sub === 'config' && g.args.some((a) => /^alias\./i.test(a)) && /push/.test(g.args.join(' ')))) return deny('alias', 'Write the push out in full, not through a git alias.')
  if (computed(g.sub) && /\bpush\b/.test(x.text)) return deny('hidden', 'The guard can\'t read which git command this runs. Write the push out in full.')
  if (g.sub === 'push') return push(g, x)
  if ((g.sub === 'subtree' && g.args[0] === 'push') || /^(send-pack|http-push)$/.test(g.sub ?? '')) return deny('push', 'Push with a plain `git push <remote> <commit>:refs/heads/<branch>`, so the guard can check it.')
  return /^(stash|reset|checkout|switch|restore|clean)$/.test(g.sub ?? '') ? undo(g, x) : null
}

/** Putting a folder's files back to an older version must not take the owner's words, or an open item, with them. */
function undo({ dir, sub, args }, { facts }) {
  const { flags, rest, after } = split(args, /^(-b|-B|-c|-C|-m|--message|--source|-s|-e|--exclude|--orphan)$/)
  const has = (re) => flags.some((f) => re.test(f))
  const named = (list) => (list?.length ? list : null)                                    // null: every file
  const changes = () => {
    switch (sub) {
      case 'stash': return rest.length && !/^(push|save)$/.test(rest[0]) ? null : { paths: named(after ?? (rest[0] === 'push' ? rest.slice(1) : [])), loose: has(/^(-u|-a|--include-untracked|--all)$/), ignored: has(/^(-a|--all)$/) }
      case 'reset': return has(/^--hard$/) ? { source: rest[0] } : null
      case 'clean': return has(/^(-[a-zA-Z]*f|--force)/) && !has(/^(-[a-zA-Z]*n|--dry-run)/) ? { paths: named(after ?? rest), tracked: false, loose: !has(/^-[a-zA-Z]*X/), ignored: has(/^-[a-zA-Z]*x/i) } : null
      case 'restore': {
        if (has(/^(--staged|-S)$/) && !has(/^(--worktree|-W)$/)) return null
        const k = args.findIndex((x) => /^(--source|-s)$/.test(x))
        return { paths: named([...rest, ...(after ?? [])]), source: k >= 0 ? args[k + 1] : flags.find((f) => f.startsWith('--source='))?.slice(9) }
      }
      default:                                                                            // checkout, switch
        if (has(/^(-f|--force|--discard-changes)$/)) return { source: rest[0] }
        if (sub === 'switch' || has(/^(-b|-B|--orphan)$/)) return null
        return after ? { paths: after, source: rest[0] } : rest.length ? { paths: rest, source: rest[1] && rest[0] } : null
    }
  }
  const what = dir && changes()
  const why = what && facts.undoes(dir, what)
  return why ? deny('undo', why) : null
}

/**
 * What the git commands before a push, on the same line, will have changed by the time it runs: the guard looks first.
 *   switched     one of them moves this folder to another branch
 *   commits      one of them commits, so what is staged by then goes too
 *   paths        what they add or commit by name, each with its folder
 *   tags         tags they make
 *   why          the one after which nobody can say yet what main would get
 */
function before(list, dir, remote, main) {
  const at = { switched: false, commits: false, paths: [], tags: new Set(), why: null }
  const base = new Set([...main].flatMap((m) => [`${remote}/${m}`, `refs/remotes/${remote}/${m}`]))      // main as the remote has it
  const EVERYTHING = /^(\.|\.\/|\*|:\/|:\/\*)$/
  for (const g of list) {
    const { flags, rest, after } = split(g.args, g.sub === 'commit' ? /^(-[a-zA-Z]*[mFCct]|--(message|file|reuse-message|reedit-message|author|date|template|fixup|squash|cleanup|trailer))$/ : /^(-[mFsX]|--(message|file|strategy|strategy-option))$/)
    const has = (re) => flags.some((f) => re.test(f))
    const all = [...rest, ...(after ?? [])]
    const takes = (paths) => at.paths.push(...paths.map((path) => ({ dir: g.dir, path })))
    const unsure = (when = true, what = `\`git ${g.sub}\``) => { if (when) at.why ??= what }
    const unnamed = `\`git ${[g.sub, ...g.args].join(' ').slice(0, 40)}\`, which names no files,`
    switch (g.sub) {
      case 'commit': at.commits = true; unsure(has(/^(-[a-zA-Z]*a[a-zA-Z]*|--all|--pathspec-from-file.*)$/) || all.some((x) => EVERYTHING.test(x)), unnamed); takes(all); break
      case 'add': case 'stage': case 'rm': unsure(!all.length || all.some((x) => EVERYTHING.test(x)), unnamed); takes(all); break
      case 'mv': takes(all); break
      case 'checkout': case 'switch':
        if (g.args.some((x) => /^(-b|-B|-c|-C|--create|--force-create|--orphan)$/.test(x)) || !(after || rest.length > 1)) { if (!dir || !g.dir || g.dir === dir) at.switched = true } else takes(after ?? rest.slice(1))
        break
      case 'fetch': if (rest[0] === remote && rest.length === 2 && main.has(rest[1])) base.add('FETCH_HEAD'); else base.delete('FETCH_HEAD'); break
      case 'merge': unsure(!has(/^--(abort|quit)$/) && (has(/^--continue$/) || !rest.length || !rest.every((r) => base.has(r)))); break
      case 'rebase': unsure(!has(/^--(abort|quit)$/) && (has(/^--(continue|skip|onto|root)/) || !rest.every((r) => base.has(r)))); break
      case 'pull': unsure((rest.length && rest[0] !== remote) || rest.slice(1).some((r) => !main.has(r))); break
      case 'reset': unsure(rest.length && !/^(HEAD|@)$/.test(rest[0]) && !(has(/^--hard$/) && base.has(rest[0]))); break
      case 'branch': unsure(rest.some((r) => main.has(r)) && has(/^(-f|--force|-[mMcC]|--move|--copy)$/)); break
      case 'tag': if (rest.length && !has(/^(-l|--list|-d|--delete|-v|--verify)/)) at.tags.add(rest[0]); break
      case 'apply': unsure(has(/^(--index|--cached|-3|--3way)$/)); break
      case 'stash': unsure(/^(pop|apply)$/.test(rest[0] ?? '')); break
      case 'cherry-pick': case 'revert': case 'am': case 'update-ref': case 'symbolic-ref': case 'read-tree': case 'update-index': case 'filter-branch': case 'fast-import': case 'replace': case 'subtree': unsure()
    }
  }
  return at
}

const PUSH_VALUE = /^(-o|--push-option|--receive-pack|--exec|--repo)$/
const DEPLOY_BRANCH = /^(prod|production|live|release|releases|deploy|deployment|staging|gh-pages)(\/.*)?$/i
const WHOLE = 'Write it out: `git -C "<full path>" push <remote> <commit>:refs/heads/<branch>`.'

function push(g, x) {
  const { dir, args, fed } = g
  const { flags, rest, after } = split(args, PUSH_VALUE)
  const has = (re) => flags.some((f) => re.test(f))
  if (has(/^(--dry-run|-n)$/)) return null
  const [remote = null, ...refs] = [...rest, ...(after ?? [])]
  if (has(/^--force/) || has(/^-[a-zA-Z]*f[a-zA-Z]*$/) || refs.some((r) => r.startsWith('+'))) return deny('force-push', 'A force push is never covered, on any branch. Add a commit instead.')
  if (has(/^--(mirror|all|branches|prune)$/) || refs.some((r) => r === ':' || r.includes('*'))) return deny('push', 'Push one named branch at a time: this could reach main or other branches too.')
  if (has(/^--(tags|follow-tags)$/) || refs.includes('tag') || refs.some((r) => /(^|:)refs\/tags\//.test(r))) return deny('push', TAGS)
  if (x.subagent) return deny('push', 'A helper agent never pushes. Hand the result back, and the Superintendent pushes.')
  if (fed || (remote && computed(remote))) return deny('push', 'Write the remote and the branch out in the command, so the guard can read them.')
  if (g.set.some((s) => GOES.test(s)) || x.line.some((e) => (e.sub === 'remote' && /^(add|set-url|rename|remove|rm)$/.test(e.args[0] ?? '')) || (e.sub === 'config' && e.args.some((a) => GOES.test(a))))) {
    return deny('push', 'This line also changes where pushes go. Push as a command of its own after that, with the branch written out.')
  }
  const main = new Set(x.facts.main)
  const removing = has(/^(--delete|-[a-zA-Z]*d[a-zA-Z]*)$/)
  const line = before(x.line, dir, remote || 'origin', main)
  const targets = []
  for (const r of refs.length ? refs : ['HEAD']) {
    const cut = r.replace(WORKED_OUT, (w) => '$'.repeat(w.length)).lastIndexOf(':')
    const src = cut < 0 ? r : r.slice(0, cut)
    let dst = cut < 0 ? r : r.slice(cut + 1)
    if (/^(HEAD|@)$/.test(src) && line.switched) return deny('push', `This line changes branch before it pushes, so the guard can't tell which commit HEAD will be. ${WHOLE}`)
    if (cut < 0 && /^(HEAD|@)$/.test(r)) { dst = dir && x.facts.branch(dir); if (!dst) return deny('push', `The guard can't tell which branch this folder is on. ${WHOLE}`) }
    if (!dst || computed(dst)) return deny('push', `Write the branch's own name, not \`${dst}\`: the guard can't tell whether that is main.`)
    if (src && !computed(src) && (line.tags.has(src) || (dir && x.facts.isTag(dir, src)))) return deny('push', TAGS)
    targets.push({ src, dst: dst.replace(/^(refs\/)?heads\//, ''), loose: cut < 0, gone: removing || src === '' })
  }
  const live = targets.find((t) => DEPLOY_BRANCH.test(t.dst) && !main.has(t.dst))
  if (live) return deny('release', `A push to a branch called ${live.dst} can start a deploy or a release, and those are the owner's acts.`)
  const grant = x.facts.grant()
  if (!grant.ok && !(grant.closing && targets.every((t) => main.has(t.dst) && !t.gone))) return deny('push', grant.why)
  const sent = targets.filter((t) => !t.gone)
  const no = x.facts.elsewhere({ dir, remote }) || (dir && x.facts.settings(dir, remote, { loose: sent.some((t) => t.loose), tags: !has(/^--no-follow-tags$/) })) || (sent.length && x.facts.keeps(sent.some((t) => main.has(t.dst)) ? 'records' : 'feature')) || sent.filter((t) => !main.has(t.dst)).map((t) => x.facts.before(t.dst)).find(Boolean)
  if (no) return deny('push', no)
  let records = null
  for (const t of targets) {
    if (!main.has(t.dst)) continue
    if (t.gone) return deny('push', `Deleting ${t.dst} is never covered.`)
    if (!dir) return deny('push', 'Name the folder this pushes from: `git -C "<full path>" push ...`.')
    if (line.why) return deny('push', `This line runs ${line.why} before it pushes to ${t.dst}, so the guard can't tell yet what would go there. Name the files, or push to ${t.dst} as a command of its own.`)
    const out = x.facts.outgoing(dir, remote || 'origin', t.dst, t.src, { paths: line.paths, commits: line.commits })
    if (!out.ok) return deny('push', `The guard couldn't tell what this would put on ${t.dst}: ${out.why}.`)
    if (out.product.length) {
      return deny('push', `This would put ${out.product.length} product file${out.product.length === 1 ? '' : 's'} on ${t.dst} (first: ${out.product[0]}). Product changes land through their PR; only records are pushed to ${t.dst}.`)
    }
    records = t.dst
  }
  const carries = sent.some((t) => !main.has(t.dst))                                       // a branch with work, beside records or a deletion as well
  if (records) return allow('push-records', { branch: records, carries })
  return allow(targets.some((t) => t.gone) ? 'delete-branch' : 'push', { branch: targets.map((t) => t.dst).join(', '), carries })
}

// ---------- gh, and GitHub's own address ----------

const MERGE_VALUE = new Set(['-t', '--subject', '-b', '--body', '-F', '--body-file', '--match-head-commit', '-A', '--author-email'])
const MUTATIONS = /mergePullRequest|enablePullRequestAutoMerge|enqueuePullRequest|mergeBranch|updateRefs?\b|createRef|deleteRef|createCommitOnBranch|BranchProtectionRule|RepositoryRuleset|deleteRepository|updateRepository/
const DEPLOYS = /deploy|release|publish|prod|ship|\bcd\b/i

function gh(c, x) {
  const t = plain(c.argv.slice(1)), rest = []
  let spec = c.env.GH_REPO || null
  for (let k = 0; k < t.length; k++) {
    if (['-R', '--repo'].includes(t[k])) { spec = t[++k]; continue }
    if (/^--repo=/.test(t[k])) { spec = t[k].slice(7); continue }
    if (t[k] === '--hostname') { k++; continue }
    rest.push(t[k])
  }
  const words = rest.filter((w) => !w.startsWith('-'))
  const [group, sub] = words
  if ((computed(group) || (group === 'pr' && computed(sub))) && /\bmerge\b/.test(x.text)) return deny('hidden', 'The guard can\'t read which gh command this runs. Write the merge out in full.')
  const after = rest.slice(rest.indexOf(sub, rest.indexOf(group) + 1) + 1)
  if (group === 'pr' && sub === 'merge') {
    const flags = [], names = []
    for (let k = 0; k < after.length; k++) {
      if (!after[k].startsWith('-')) { names.push(after[k]); continue }
      flags.push(after[k])
      if (MERGE_VALUE.has(after[k])) k++
    }
    const url = /^https?:\/\/[^/]+\/([^/]+\/[^/]+)\/pull\/(\d+)(?:[/?#].*)?$/.exec(names[0] ?? '')
    const num = /^#?(\d+)$/.exec(names[0] ?? '')
    return merge({ dir: c.dir, spec: url ? url[1] : spec, pr: c.fed ? null : url ? Number(url[2]) : num ? Number(num[1]) : null, flags }, x)
  }
  if (group === 'api') return api(rest.slice(rest.indexOf('api') + 1), c, x)
  if (group === 'repo' && (/^(delete|archive|unarchive|edit|rename)$/.test(sub ?? '') || (sub === 'sync' && words[2]))) return deny('repo', 'Changing the repository itself is the owner\'s act.')
  if (group === 'release' && /^(create|edit|delete|upload|delete-asset)$/.test(sub ?? '')) return deny('release', 'A release is the owner\'s act: no commission covers it.')
  if (group === 'workflow' && sub === 'disable') return deny('protection', 'Turning a check off is never covered: it makes a gate easier to pass.')
  if (group === 'workflow' && sub === 'run' && after.some((w) => DEPLOYS.test(w))) return deny('release', 'Starting a deploy or a release is the owner\'s act: no commission covers it.')
  if (group === 'alias' && /merge|api/.test(after.join(' '))) return deny('alias', 'Write the merge out in full, not through a gh alias.')
  return null
}

function api(args, c, x) {
  let method = null, fields = false, path = null
  for (let k = 0; k < args.length; k++) {
    const a = args[k]
    if (a === '-X' || a === '--method') method = args[++k]
    else if (/^-X./.test(a)) method = a.slice(2)
    else if (/^--method=/.test(a)) method = a.slice(9)
    else if (/^(-f|-F|--field|--raw-field|--input)$/.test(a)) { fields = true; k++ } else if (/^(-f|-F|--field=|--raw-field=|--input=)./.test(a)) fields = true
    else if (/^(-H|--header|-q|--jq|-t|--template|--cache|-p|--preview)$/.test(a)) k++
    else if (!a.startsWith('-') && path === null) path = a
  }
  const p = String(path ?? '').replace(/^https?:\/\/[^/]+\//, '').replace(/^\/+|[?#].*$/g, '')
  if (/^graphql$/.test(p)) return MUTATIONS.test(c.raw) || (/--input|=@/.test(c.raw) && /mutation|merge/i.test(x.text)) ? deny('api', 'Merge with `gh pr merge <number>`, so the guard can check it.') : null
  if (String(method ?? (fields ? 'POST' : 'GET')).toUpperCase() === 'GET') return null
  const m = /^repos\/(.+)\/pulls\/([^/]+)\/merge$/.exec(p)
  if (computed(p.split('/')[0]) || computed(m?.[1])) return deny('hidden', 'The guard can\'t read what this changes on the code host. Write the address out in full.')
  if (m) return merge({ dir: c.dir, spec: /[{:]/.test(m[1]) ? null : m[1], pr: !c.fed && /^\d+$/.test(m[2]) ? Number(m[2]) : null }, x)
  return changes(p)
}

/** What a write to this GitHub address would do, when it is one the grant never covers. */
function changes(p) {
  if (/\/(merges|merge-upstream)$/.test(p) || /\/contents\//.test(p)) return deny('api', 'Land changes through their PR: `gh pr merge <number>`.')
  if (/\/git\/refs?(\/|$)/.test(p)) return deny('api', 'Move or delete a branch with `git push`, so the guard can check it.')
  if (/\/protection(\/|$)|\/rulesets(\/|$)|\/actions\/workflows\/[^/]+\/(disable|enable)$/.test(p)) return deny('protection', 'The rules on main are the owner\'s: changing them makes a gate easier to pass.')
  if (/\/releases(\/|$)|\/deployments(\/|$)|\/dispatches$/.test(p) && !/\/actions\/workflows\/(ci|test|check|lint|build)[^/]*\/dispatches$/i.test(p)) return deny('release', 'A release or a deploy is the owner\'s act: no commission covers it.')
  if (/^repos\/([^/]+\/)?[^/]+$/.test(p)) return deny('repo', 'Changing the repository itself is the owner\'s act.')
  return null
}

const WEB = /^(curl|wget|https?|xh|invoke-restmethod|irm|invoke-webrequest|iwr)$/
/** The same acts through curl, Invoke-RestMethod and the like. */
function web(c) {
  const p = c.argv.map((w) => /^(?:https?:\/\/)?(?:api\.github\.com|[^/\s]+\/api\/v3)\/([^?#\s]+)/i.exec(w)?.[1]).find(Boolean)
  if (!p) return null
  const k = c.argv.findIndex((w) => /^(-X|--request|--method|-method)$/i.test(w))
  const said = k >= 0 ? c.argv[k + 1] : c.argv.map((w) => /^(?:-X|--request=|--method=)?(GET|HEAD|POST|PUT|PATCH|DELETE)$/i.exec(w)?.[1]).find(Boolean)
  const method = said ?? (c.argv.some((w) => /^(-d|--data[\w-]*|--json|-F|--form[\w-]*|-T|--upload-file|--post-(data|file)|--body-(data|file)|-body|-infile)(=|$)/i.test(w)) ? 'POST' : 'GET')
  if (/^(GET|HEAD)$/i.test(method)) return null
  if (/^graphql$/.test(p)) return MUTATIONS.test(c.raw) ? deny('api', 'Merge with `gh pr merge <number>`, so the guard can check it.') : null
  return /\/pulls\/[^/]+\/merge$/.test(p) ? deny('api', 'Merge with `gh pr merge <number>`, so the guard can check it.') : changes(p)
}

// ---------- publishing and deploying ----------

const SHIPS = [
  /^(npm|pnpm|yarn|bun|deno|cargo|poetry|uv|hatch|flit|lerna|changeset|jsr|vsce|ovsx)( \S+)* publish( |$)/,
  /^(npm|pnpm|yarn|bun)( run)? (deploy|release|publish)(:\S+)?( |$)/, /^make( \S+)* (deploy|release|publish)( |$)/,
  /^(semantic-release|release-it)( |$)/, /^twine upload/, /^gem push/, /^(docker|podman)( image| manifest)? push/, /^docker( buildx)? build .*--push( |$)/,
  /^(vercel|netlify)( \S+)* --prod( |$)/, /^vercel (promote|rollback)/, /^(fly|flyctl|wrangler|firebase|serverless|sls|cdk|eb|render)( \S+)* (deploy|publish)( |$)/, /^railway( \S+)* (up|deploy)( |$)/,
  /^supabase (db push|functions deploy)/, /^(kubectl|helm|terraform|tofu|pulumi)( \S+)* (apply|install|upgrade|up|destroy|delete)( |$)/
]
/** The common commands that put something out in the world. Not a full list: what it misses is no more covered than the rest. */
function ships(name, argv) {
  let line = [name, ...argv.slice(1)].join(' ').replace(/^(npx|bunx|uvx|pnpm dlx|yarn dlx|pipx run|python[\d.]* -m)( -\S+)* /, '')
  line = line.replace(/@[\w.^~-]+(?= |$)/, '')                                             // npx vercel@latest
  return !/ --dry-run( |=|$)|^make .*-n( |$)/.test(line) && SHIPS.some((re) => re.test(line))
}

// ---------- Orca, and the commission's record ----------

function orca(c, x) {
  const args = c.argv.slice(1)
  const [group, a, b] = args.filter((w) => !w.startsWith('-'))
  if (group === 'automations' && /^(create|edit|remove|delete|run|watch-pr|cancel-run|enable|disable|pause|resume)$/.test(a ?? '')) {
    return deny('orca', 'The Superintendent\'s one timer is the owner\'s to change. To wait for CI, use a background command in this chat.')
  }
  if (group === 'bot' && (a === 'set' || a === 'new-chat' || (a === 'look-around' && b === 'set') || (a === 'chats' && b === 'close'))) {
    return deny('orca', 'This changes the Superintendent\'s own setup or leaves the chat the commission is bound to. It is the owner\'s to do.')
  }
  if (group === 'terminal') {                                                              // words typed into another terminal, or the command it starts with
    const typed = args.flatMap((w, k) => (/^--(text|command)$/.test(w) ? [args[k + 1] ?? ''] : /^--(text|command)=/.test(w) ? [w.slice(w.indexOf('=') + 1)] : []))
    const acts = typed.some((t) => commands(t).some((d) => /^(git|gh|sh|bash|powershell|pwsh)$/.test(nameOf(d.argv[0])) && ACT.test(d.raw)))
    if (acts || (args.includes('--stdin') && ACT.test(x.text))) return deny('orca', 'Never type a merge or a push into another terminal. Run it as a command of your own, so the guard can check it.')
  }
  return null
}

function commission([file, event, ...args], dir, { subagent, facts }) {
  if (event !== 'clear' && event !== 'grant') return null
  const act = event === 'clear' ? 'answer' : 'grant'
  if (subagent) return deny(act, 'A helper agent never records the owner\'s answer or grant.')
  const no = facts.notMine(file, dir)
  if (no) return deny(act, no)
  if (event === 'grant') { const why = facts.grantLine(); return why ? deny(act, why) : allow(act) }
  const k = args.findIndex((a) => /^--id(=|$)/.test(a))
  const id = k < 0 ? NaN : Number(args[k].includes('=') ? args[k].split('=')[1] : args[k + 1])
  if (!Number.isInteger(id)) return deny(act, 'Write the item\'s own number: `clear --id <n>`.')
  const item = facts.item(id)
  if (!item) return null                                                                  // the tool itself says there is no such item
  if (!facts.ownerSpokeSince(item.at)) return deny(act, `Item ${id} waits for the owner, and they have typed nothing in this chat since it was opened. Leave it open and carry on with other work.`)
  return allow(act, { id, kind: item.kind, pr: item.pr?.number ?? null })
}

// ---------- files the Superintendent reads but never writes ----------

function keptWrite(c, name, facts) {
  const written = [], gone = []
  const args = c.argv.slice(1)
  args.forEach((w, k) => {
    const m = /^(?:\d|&)?>>?\|?(.*)$/.exec(w)
    if (m) written.push(m[1] || args[k + 1])
  })
  const words = plain(args).filter((w) => !w.startsWith('-'))
  if (REMOVES.has(name)) gone.push(...words)
  if (WRITES.has(name)) written.push(...words)
  if (COPIES.has(name)) written.push(words.at(-1))
  if ((COPIES.has(name) || REMOVES.has(name)) && words.length > 1 && /^(cp|copy|mv|move|install|ln|(copy|move)-item|cpi|mi|ci)$/.test(name)) {
    const into = words.at(-1).replace(/[\\/]+$/, '')                                      // what lands in a folder keeps its own name there
    for (const w of words.slice(0, -1)) (/[\\/][.*]?$/.test(w) ? gone.push(into) : written.push(`${into}/${w.split(/[\\/]/).pop()}`))
  }
  if ((name === 'sed' || name === 'perl') && args.some((w) => /^-[a-z]*i|^--in-place/.test(w))) written.push(...words.filter((w) => !/^[sy]([^\w\s]).*\1/s.test(w)))      // not the s/old/new/ itself
  if (name === 'git') { const g = gitWords(c); if (/^(rm|mv)$/.test(g.sub ?? '')) gone.push(...g.args); else if (/^(checkout|restore)$/.test(g.sub ?? '')) written.push(...g.args) }
  if (CODE.test(name) && (c.body !== null || args.some((w) => CODE_FLAG.test(w)))) written.push(...codeWrites(c.body ?? c.argv.join(' ')))
  for (const [list, whole] of [[written, false], [gone, true]]) {
    for (const t of list) {
      const why = t && !t.startsWith('-') && facts.kept(t, c.dir, whole)
      if (why) return deny('kept-file', why, { path: t })
    }
  }
  return null
}

/** The paths a piece of Python or JavaScript writes, moves or deletes: written out in the call, or given to a variable. */
function codeWrites(code) {
  const text = '["\'`]([^"\'`\\n]+)["\'`]'
  const vars = new Map([...code.matchAll(new RegExp(`\\b(\\w+)\\s*=\\s*(?:Path\\()?[rfb]?${text}`, 'g'))].map((m) => [m[1], m[2]]))
  const out = []
  const take = (words) => { for (const m of words.matchAll(new RegExp(`${text}|\\b(\\w+)\\b`, 'g'))) out.push(m[1] ?? vars.get(m[2])) }
  const args = (s) => s.match(/(?:["'`][^"'`\n]*["'`]|[^,)"'`])+/g) ?? []
  for (const m of code.matchAll(/\bopen\(([^,()\n]*(?:\([^()\n]*\))?),\s*(?:mode\s*=\s*)?["'][wax]/g)) take(m[1])
  for (const m of code.matchAll(/(?:Path\()?[rf]?(["'`][^"'`\n]+["'`]|\b\w+)\)?\.(?:write_text|write_bytes|unlink|rename|touch)\(/g)) take(m[1])
  for (const m of code.matchAll(/\b(?:writeFile|appendFile|truncate)(?:Sync)?\(([^\n]*)/g)) take(args(m[1])[0] ?? '')
  for (const m of code.matchAll(/\b(?:(?:copyFile|cp)(?:Sync)?|shutil\.copy\w*)\(([^\n]*)/g)) take(args(m[1])[1] ?? '')       // what is copied is only read
  for (const m of code.matchAll(/\b(?:(?:rename|unlink|rm)(?:Sync)?|os\.(?:remove|unlink|rename|replace|truncate)|shutil\.(?:move|rmtree))\(([^\n]*)/g)) take(m[1])
  return out.filter(Boolean)
}
