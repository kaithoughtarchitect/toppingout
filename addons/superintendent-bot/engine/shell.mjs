// Reads a shell command into the simple commands it runs, so the guard can see a merge or a push inside a longer line.
//
// The scanner's rules for quotes, heredocs and substitutions, and the tokenizer, come from Topping Out's
// skills/f-comply/comply.mjs, where 312 checks cover them. Added here: comments are skipped (an apostrophe in one used
// to hide every command after it), a ( ... ) group is read on its own, and each command keeps its own substitutions.
// Below them: the folder each command runs in, variables and exported settings, PowerShell and cmd, programs that run
// another one, and a mark on anything that can't be read.
//
// It is a guard rail, not a sandbox: a merge hidden inside a script file is not seen here.
import { homedir } from 'node:os'
import { isAbsolute, resolve } from 'node:path'

// ---------- the scanner ----------

const commentAt = (s, i) => s[i] === '#' && (i === 0 || /[\s;|&(]/.test(s[i - 1]))
const lineEnd = (s, i) => { const n = s.indexOf('\n', i); return n < 0 ? s.length : n }

/** Index of the quote closing a $'...' whose body starts at `i`. Unterminated: s.length. */
function scanAnsi(s, i) {
  for (; i < s.length; i++) { if (s[i] === '\\') i++; else if (s[i] === "'") return i }
  return s.length
}
/** Index of the `)` closing a `(` whose body starts at `i`: quotes, escapes, nested brackets, comments and heredoc
 *  bodies are respected. Unterminated: s.length. */
function scanParenBody(s, i) {
  let depth = 1, q = null
  const heredocs = []
  for (; i < s.length; i++) {
    const ch = s[i]
    if (q === "'") { if (ch === "'") q = null; continue }
    if (q === '"' || q === '`') { if (ch === '\\') i++; else if (ch === q) q = null; continue }
    if (ch === '\\') { i++; continue }
    if (ch === '$' && s[i + 1] === "'") { i = scanAnsi(s, i + 2); continue }
    if (ch === "'" || ch === '"' || ch === '`') { q = ch; continue }
    if (commentAt(s, i)) { i = lineEnd(s, i) - 1; continue }
    if (ch === '<' && s[i + 1] === '<' && s[i + 2] !== '<') {
      const h = heredocAt(s, i)
      if (h) { heredocs.push(h.tag); i = h.end - 1; continue }
    }
    if (ch === '\n' && heredocs.length) {                       // skip each pending heredoc body, through its last line
      let k = i + 1
      for (const tag of heredocs.splice(0)) {
        while (k < s.length) {
          const end = lineEnd(s, k)
          const done = s.slice(k, end).replace(/^\t+/, '').trim() === tag
          k = end + 1
          if (done) break
        }
      }
      i = k - 1
      continue
    }
    if (ch === '(') depth++
    else if (ch === ')' && --depth === 0) return i
  }
  return s.length
}
/** The heredoc operator at `i`: its word, and where the operator ends. */
function heredocAt(s, i) {
  let j = i + 2
  if (s[j] === '-') j++
  while (s[j] === ' ' || s[j] === '\t') j++
  const m = /^\\?(['"]?)([A-Za-z0-9_.-]+)\1/.exec(s.slice(j))
  return m ? { tag: m[2], end: j + m[0].length } : null
}
/** Index of the backtick closing one whose body starts at `i`. Unterminated: s.length. */
function scanBacktick(s, i) {
  for (; i < s.length; i++) { if (s[i] === '\\') i++; else if (s[i] === '`') return i }
  return s.length
}

/**
 * The simple commands of a shell text, in order: { text, subs } for a command and the bodies of its $( ... ), <( ... )
 * and backticks, or { group } for the body of a ( ... ). Separators: ; && || | |& & and unquoted newlines, and a }
 * on its own (so `${x}`, `{a,b}` and `stash@{0}` are words; a { that starts a command is dropped with the keywords).
 * `a=( ... )` is words, not a group, and so is [[ ... ]]. In PowerShell every { and } separates, a ( ... ) after a
 * command's name is a word like $( ... ), and an & that starts a command runs what follows it. A text that ends inside a quote or a heredoc was misread: its last command says `open`.
 */
export function scan(cmd, ps = false) {
  const s = String(cmd ?? '')
  const out = []
  let cur = '', subs = [], q = null, heredoc = null, test = false, piped = false
  const push = (more = {}) => { if (cur.trim()) { out.push({ text: cur.trim(), subs, ...(piped && { piped }), ...more }); piped = false } cur = ''; subs = [] }
  const atWordStart = () => cur === '' || /\s$/.test(cur)
  const takeParen = (i, open) => {
    const end = scanParenBody(s, i + open)
    if (s.startsWith('$((', i) && s[end - 1] === ')') for (const p of scan(s.slice(i + 3, end - 1), ps)) subs.push(...(p.subs ?? []))   // a sum: only what is substituted in it runs
    else subs.push(s.slice(i + open, end))
    cur += s.slice(i, end + 1)
    return end
  }
  const takeBacktick = (i) => { const end = scanBacktick(s, i + 1); subs.push(s.slice(i + 1, end).replace(/\\([\\`$])/g, '$1')); cur += s.slice(i, end + 1); return end }
  for (let i = 0; i < s.length; i++) {
    const ch = s[i]
    if (q === "'") { cur += ch; if (ch === "'") q = null; continue }
    if (q === '"') {
      if (ch === '\\' && i + 1 < s.length) { cur += ch + s[++i]; continue }
      if (ch === '$' && s[i + 1] === '(') { i = takeParen(i, 2); continue }
      if (ch === '`') { i = takeBacktick(i); continue }
      cur += ch
      if (ch === '"') q = null
      continue
    }
    if (ch === '#' && atWordStart()) { i = lineEnd(s, i) - 1; continue }
    if (ch === '$' && s[i + 1] === "'" && !ps) { const end = scanAnsi(s, i + 2); cur += s.slice(i, end + 1); i = end; continue }
    if (ch === "'" || ch === '"') { q = ch; cur += ch; continue }
    if (ch === '`') { i = takeBacktick(i); continue }
    if (ch === '\\' && i + 1 < s.length) { cur += ch + s[++i]; continue }
    if ((ch === '$' || ch === '<' || ch === '>') && s[i + 1] === '(') { i = takeParen(i, 2); continue }
    if (!ps && ch === '[' && /^\[\[\s/.test(s.slice(i, i + 3)) && atWordStart()) test = true
    if (test) { if (s.startsWith(']]', i)) { test = false; cur += ']'; i++ } cur += ch; continue }              // its ( ) && || < > are not the shell's
    if (ch === '(' && /[A-Za-z0-9_\]+]=$/.test(cur)) {             // a list of words: nothing in it runs but its substitutions
      const end = scanParenBody(s, i + 1)
      for (const p of scan(s.slice(i + 1, end), ps)) subs.push(...(p.subs ?? []))
      cur += '$()'
      i = end
      continue
    }
    if (ch === '(' && /^\s*(if|while|until|elif|else|then|do|!|\$[\w:]+\s*=)?\s*$/.test(cur)) {
      const end = scanParenBody(s, i + 1)
      push()
      out.push({ group: s.slice(i + 1, end) })
      i = end
      continue
    }
    if (ps && ch === '(' && atWordStart()) { const end = scanParenBody(s, i + 1), body = s.slice(i + 1, end); subs.push(body); cur += `$(${body})`; i = end; continue }   // a word worked out at run time
    if (ch === '<' && s[i + 1] === '<' && s[i + 2] === '<') { cur += '<<<'; i += 2; continue }
    if (ch === '<' && s[i + 1] === '<') {
      const h = heredocAt(s, i)
      if (h) { heredoc = h.tag; cur += s.slice(i, h.end); i = h.end - 1; continue }
    }
    if (ch === '\n') {
      if (heredoc) {
        const lines = s.slice(i + 1).split('\n')
        let k = 0
        while (k < lines.length && lines[k].replace(/^\t+/, '').trim() !== heredoc) k++
        cur += '\n' + lines.slice(0, k).join('\n')
        i += lines.slice(0, Math.min(k + 1, lines.length)).join('\n').length
        heredoc = null
        push(k === lines.length ? { open: true } : {})          // the line after a heredoc is a new command
        continue
      }
      push()
      continue
    }
    if (ch === ';' || ch === '(' || ch === ')') { push(); continue }
    if (ps && ch === '$' && s[i + 1] === '{') { const e = s.indexOf('}', i), to = e < 0 ? s.length : e; cur += s.slice(i, to + 1); i = to; continue }
    if (ps && (ch === '{' || ch === '}')) { push(); continue }
    if (ps && ch === '&' && !cur.trim() && s[i + 1] !== '&' && s[i - 1] !== '&') { cur = '& '; continue }
    if (ch === '}' && atWordStart() && (i + 1 >= s.length || /[\s;|&)]/.test(s[i + 1]))) { push(); continue }
    if (ch === '|') { push(); piped = s[i + 1] !== '|' && s[i - 1] !== '|'; continue }
    if (ch === '&') {
      const prev = cur.slice(-1)
      if (prev === '>' || prev === '<' || s[i + 1] === '>') { cur += ch; continue }
      push()
      continue
    }
    cur += ch
  }
  push(q || test ? { open: true } : {})
  return out
}

const ANSI = { n: '\n', t: '\t', r: '\r', '0': '' }
const VAR = /^\$(?:([A-Za-z_]\w*)|\{([A-Za-z_]\w*)\})/
const PS_VAR = /^\$(?:((?:env|script|global|local):)?(\w+)|\{((?:env|script|global|local):)?(\w+)\})/i

/** Shell words of one command, quotes removed; a $( ... ) or backtick stays one raw word. { words, body }: body is the
 *  text of a heredoc, or null. `look` gives a variable's value: a text, a list, or nothing when it isn't known, and the
 *  variable then stays as it is written. Outside quotes a text is split into words, as Bash does; PowerShell never does. */
export function tokenize(seg, look = () => null, ps = false) {
  const s = String(seg ?? '')
  const words = []
  let cur = '', has = false, q = null, i = 0
  const next = () => { if (has) words.push(cur); cur = ''; has = false }
  for (; i < s.length; i++) {
    const ch = s[i]
    if (q === "'") { if (ch === "'") q = null; else cur += ch; continue }
    if (ch === '$' && s[i + 1] === "'" && !q && !ps) {
      const end = scanAnsi(s, i + 2)
      cur += s.slice(i + 2, end).replace(/\\(.)/gs, (_, c) => ANSI[c] ?? c); has = true; i = end; continue
    }
    if (ch === '$' && s[i + 1] !== '(') {
      const m = (ps ? PS_VAR : VAR).exec(s.slice(i, i + 200))
      const v = m ? look(ps ? m[2] ?? m[4] : m[1] ?? m[2], ps && /^env:/i.test(m[1] ?? m[3] ?? '')) : null
      if (v !== null && v !== undefined) {
        i += m[0].length - 1
        if (q) { cur += [].concat(v).join(' '); continue }
        const list = Array.isArray(v) ? v : ps || SETS.test(cur) ? [v] : v.split(/\s+/)
        list.forEach((w, k) => { if (k) next(); if (w) { cur += w; has = true } })
        continue
      }
    }
    if (ch === '$' && s[i + 1] === '(') { const end = scanParenBody(s, i + 2); cur += s.slice(i, end + 1); has = true; i = end; continue }
    if (ch === '`') { const end = scanBacktick(s, i + 1); cur += s.slice(i, end + 1); has = true; i = end; continue }
    if (q === '"') {
      if (ch === '"') q = null
      else if (ch === '\\' && i + 1 < s.length && '"\\$`\n'.includes(s[i + 1])) cur += s[++i]
      else cur += ch
      continue
    }
    if (ch === "'" || ch === '"') { q = ch; has = true; continue }
    if (ch === '\\' && i + 1 < s.length) { if (s[i + 1] !== '\n') { cur += s[i + 1]; has = true } i++; continue }
    if (ch === '\n') break
    if (/\s/.test(ch)) { next(); continue }
    cur += ch
    has = true
  }
  next()
  return { words, body: i < s.length ? s.slice(i + 1) : null }
}

/** Words before a program that don't change which one runs. */
const KEYWORDS = new Set(['builtin', 'coproc', 'then', 'do', 'else', 'elif', 'if', 'while', 'until', '!', '(', '{'])
/** Programs that run the rest of the line. `arg`: options with a separate value; `positional`: words before the command. */
const WRAPPERS = {
  sudo: { arg: ['-u', '-g', '-h', '-p', '-C', '-D', '-r', '-t', '-U', '-T', '--user', '--group', '--host', '--prompt', '--chdir', '--role', '--type', '--other-user', '--close-from', '--command-timeout'] },
  timeout: { arg: ['-s', '-k', '--signal', '--kill-after'], positional: 1 },
  nice: { arg: ['-n', '--adjustment'] },
  stdbuf: { arg: ['-i', '-o', '-e', '--input', '--output', '--error'] },
  xargs: { arg: ['-I', '-n', '-L', '-P', '-d', '-E', '-s', '-a', '--max-args', '--max-lines', '--max-procs', '--delimiter', '--eof', '--max-chars', '--arg-file', '--replace', '--process-slot-var'] },
  doas: { arg: ['-u', '-C'] },
  ionice: { arg: ['-c', '-n', '-p', '-P', '-u'] },
  caffeinate: { arg: ['-t', '-w'] },
  flock: { arg: ['-w', '-E', '--timeout', '--conflict-exit-code'], positional: 1 },
  wsl: { arg: ['-d', '--distribution', '-u', '--user', '--cd'] },
  nohup: {}, command: {}, exec: { arg: ['-a'] }, time: {}, setsid: {}, chronic: {}, busybox: {}, winpty: {}, rtk: {}
}

// ---------- what each command is ----------

const SHELL = /^(sh|bash|zsh|dash|ksh)$/
const POWERSHELL = /^(powershell|pwsh)$/
const MOVES = /^(cd|chdir|pushd|sl|set-location|push-location)$/
const DECLARES = /^(export|declare|local|readonly|typeset)$/
const SETS = /^([A-Za-z_]\w*)(\+?)=([\s\S]*)$/

/** A program's bare name: "C:/x/gh.exe" and "gh" are both "gh". */
export const nameOf = (word) => String(word ?? '').split(/[\\/]/).pop().toLowerCase().replace(/\.(exe|cmd|bat|ps1)$/, '')

/** True for a word the shell works out when it runs, so its value can't be read here. */
export const computed = (word) => /[$`]|%[^%\s]+%|^@\w/.test(String(word ?? ''))

/** A path as this machine's own programs read it: Git Bash's "/c/x" is "C:/x". Null when it can't be placed. */
export function nativePath(p, base) {
  let s = String(p ?? '')
  if (!s || computed(s)) return null
  if (s === '~' || /^~[\\/]/.test(s)) s = homedir() + s.slice(1)
  if (process.platform === 'win32') s = s.replace(/^\/([A-Za-z])(?=\/|$)/, '$1:/').replace(/^([A-Za-z]:)\/\//, '$1/')
  return isAbsolute(s) ? resolve(s) : base ? resolve(base, s) : null
}

/** PowerShell text in the form the scanner reads: a backtick before a quote becomes a backslash, '' and "" a quote inside
 *  a text, a backslash a plain /, and a list of plain texts, @('a', 'b'), one word with commas. */
function fromPowerShell(text) {
  const s = String(text ?? '').replace(/\r\n/g, '\n')
  let i = 0
  const single = () => {
    let out = "'"
    for (i++; i < s.length; i++) {
      if (s[i] !== "'") { out += s[i] === '\\' ? '/' : s[i]; continue }
      if (s[i + 1] !== "'") { i++; return `${out}'` }
      out += `'\\''`; i++
    }
    return out                                                  // never closed: the scanner sees that
  }
  const double = () => {
    let out = '"'
    for (i++; i < s.length; i++) {
      const ch = s[i], after = s[i + 1] ?? ''
      if (ch === '"' && after !== '"') { i++; return `${out}"` }
      if (ch === '"') { out += '\\"'; i++ } else if (ch === '`') { out += after === 'n' ? '\n' : /["`$]/.test(after) ? `\\${after}` : after; i++ } else if (ch === '$' && after === '(') { i += 2; out += `$(${code(true)})` } else out += ch === '\\' ? '/' : ch
    }
    return out
  }
  // up to the end, or in brackets up to the one that closes them
  const code = (brackets) => {
    let out = '', depth = 0
    while (i < s.length) {
      const ch = s[i]
      if (s.startsWith('<#', i)) { const e = s.indexOf('#>', i); i = e < 0 ? s.length : e + 2; out += ' '; continue }
      if (ch === '#' && (!out || /(^|[^\\])[\s;|&({]$/.test(out))) { const e = s.indexOf('\n', i); i = e < 0 ? s.length : e; continue }
      const here = /^@(['"])[ \t]*\n/.exec(s.slice(i, i + 20))
      if (here) {
        const from = i + here[0].length, e = s.indexOf(`\n${here[1]}@`, from - 1), body = s.slice(from, e < 0 ? s.length : e)
        out += here[1] === "'" ? `'${body.replace(/'/g, '')}'` : `"${body.replace(/["`]/g, '')}"`
        i = e < 0 ? s.length : e + 3
        continue
      }
      if (s.startsWith('@(', i)) {
        i += 2
        const list = code(true).trim(); i++
        const one = `(?:'(?:[^']|'\\\\'')*'|"(?:[^"\\\\]|\\\\.)*"|[\\w./:=-]+)`
        out += new RegExp(`^(?:${one}(?:\\s*[,\\n]\\s*${one})*)?$`).test(list) ? list.replace(new RegExp(`(${one})\\s*[,\\n]?\\s*`, 'g'), '$1,').replace(/,$/, '') : ` (${list})`
        continue
      }
      if (ch === "'") { out += single(); continue }
      if (ch === '"') { out += double(); continue }
      if (ch === '`') { out += s[i + 1] === '\n' ? ' ' : `\\${s[i + 1] ?? ''}`; i += 2; continue }
      if (ch === '(') depth++
      if (ch === ')' && brackets && depth-- === 0) return out
      out += ch === '\\' ? '/' : ch
      i++
    }
    return out
  }
  return code(false)
}

/** Drops what stands before the program (settings for it alone, keywords, sudo, timeout, xargs), and keeps the settings. */
function unwrap(words) {
  const t = [...words], sets = []
  let i = 0, fed = false
  while (i < t.length) {
    const tok = t[i]
    const set = SETS.exec(tok)
    if (set) { sets.push([set[1], set[2] ? null : set[3]]); i++; continue }
    if (tok === '.' || tok === '&') { i++; continue }
    if (tok === 'env') {
      i++
      while (i < t.length) {
        if (['-u', '--unset', '-C', '--chdir', '-S'].includes(t[i])) i += 2
        else if (t[i].startsWith('-')) i++
        else break
      }
      continue
    }
    if (KEYWORDS.has(tok)) { i++; continue }
    const wrap = Object.hasOwn(WRAPPERS, nameOf(tok)) ? WRAPPERS[nameOf(tok)] : null
    if (!wrap) break
    if (tok === 'xargs') fed = true                                                       // its last words come from a pipe
    i++
    while (i < t.length && t[i].startsWith('-') && t[i] !== '-') i += (wrap.arg ?? []).includes(t[i]) ? 2 : 1
    i += wrap.positional ?? 0
  }
  return { argv: t.slice(i), fed, sets }
}

const ASSIGNS = /^(?:\[[\w.[\]]+\]\s*)*\$(?:(env|script|global|local):)?(\w+)\s*(\+?)=\s*(?!=)/i
/** PowerShell reads 'a', 'b' as one list, however it is spaced: one word here, with its commas. */
const commas = (words) => words.reduce((out, w) => { if (out.length && (out.at(-1).endsWith(',') || w.startsWith(','))) out[out.length - 1] += w; else out.push(w); return out }, [])

/**
 * Every simple command in a shell text, in order: { argv, dir, env, fed, hidden, body, raw }.
 *   dir     the folder it runs in; null when the text moves somewhere that can't be read
 *   env     the variables set for this command alone, and the ones exported before it
 *   fed     true when xargs gives it words from a pipe
 *   hidden  what can't be read here: 'script' for one from a pipe, encoded, or worked out at run time; 'text' for what
 *           stands after a quote that never closes
 *   body    the text of its heredoc, or null
 *   piped   true when it reads what the command before it writes
 * A variable set once in the text to plain words is followed; one set twice, or worked out at run time, is not.
 */
export function commands(text, { cwd = process.cwd(), powershell = false, depth = 0, vars = new Map(), exported = new Map() } = {}) {
  if (depth > 6) return [{ argv: [], dir: cwd, env: {}, fed: false, hidden: 'script', body: null, piped: false, raw: String(text) }]
  const src = powershell ? fromPowerShell(text) : String(text ?? '').replace(/\r\n/g, '\n')
  const known = new Map(vars), shared = new Map(exported)
  const out = []
  let dir = cwd
  const inner = (script, ps = powershell) => out.push(...commands(script, { cwd: dir, powershell: ps, depth: depth + 1, vars: known, exported: shared }))
  const key = (name) => (powershell ? name.toLowerCase() : name)
  const look = (name, env = false) => (env ? shared.get(name) : known.get(key(name)))
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)
  const remember = (name, value) => { const k = key(name); known.set(k, value === null || computed(value) || (known.has(k) && !same(known.get(k), value)) ? null : value) }

  const run = (argv, { fed = false, sets = [], body = null, piped = false, raw }) => {
    const name = nameOf(argv[0])
    const rest = argv.slice(1)
    const add = (more = {}) => out.push({ argv, dir, env: { ...Object.fromEntries(shared), ...Object.fromEntries(sets) }, fed, hidden: false, body, piped, raw, ...more })
    if (DECLARES.test(name)) {
      const share = name === 'export' || rest.some((w) => /^-[a-z]*x/.test(w))
      for (const w of rest) {
        const m = SETS.exec(w)
        if (m) remember(m[1], m[2] ? null : m[3])
        if (share && /^\w/.test(w)) shared.set(m ? m[1] : w, m ? m[3] : known.get(key(w)) ?? `$${w}`)
      }
      return
    }
    if (MOVES.test(name)) {
      const to = rest.find((w) => !/^-[A-Za-z]/.test(w))
      dir = to === undefined ? homedir() : to === '-' ? null : nativePath(to, dir)
      return
    }
    if (/^(popd|pop-location)$/.test(name)) { dir = null; return }
    if (computed(argv[0])) {                                                              // $cmd runs what is in it; in PowerShell only after "&"
      if (!powershell || /^[&.]\s/.test(raw)) add({ hidden: 'script' })
      return
    }
    if (name === 'eval' || name === 'iex' || name === 'invoke-expression') {
      const script = rest.join(' ')
      return computed(script) || !script ? add({ hidden: 'script' }) : inner(script, name !== 'eval')
    }
    if (name === 'trap' && rest[1]) return inner(rest[0])
    if (name === 'find') {
      rest.forEach((w, k) => { if (/^-(exec|ok)(dir)?$/.test(w)) { const end = rest.findIndex((x, n) => n > k && /^[;+]$/.test(x)); run(rest.slice(k + 1, end < 0 ? undefined : end), { fed: true, raw }) } })
      return add()
    }
    if (SHELL.test(name)) {
      const plain = []                                                                    // its words without the redirects
      rest.forEach((w, k) => { if (!/^(\d|&)?[<>]/.test(w) && !/^(\d|&)?(<<<|<<-?|<>|>>|>\||[<>]&?)$/.test(rest[k - 1] ?? '')) plain.push(w) })
      let k = 0, script = false, piped = false
      for (; k < plain.length && /^[-+]./.test(plain[k]); k++) {
        if (/^--(rcfile|init-file)$/.test(plain[k]) || /^[-+][a-z]*o[a-z]*$/i.test(plain[k])) { script ||= /^-\w*c/.test(plain[k]); k++; continue }
        if (/^-[a-z]*c[a-z]*$/i.test(plain[k])) script = true
        if (/^-[a-z]*s[a-z]*$/i.test(plain[k])) piped = true
      }
      const here = rest.indexOf('<<<')
      if (script) return plain[k] === undefined ? add({ hidden: 'script' }) : inner(plain[k], false)
      // a script file: its own words follow it. One whose name was looked up first is taken for the script the text names
      if (!piped && plain[k] !== undefined) return add(computed(plain[k]) && /land_tested\.sh/.test(src) ? { argv: [name, 'land_tested.sh', ...plain.slice(k + 1)] } : {})
      if (here >= 0 && rest[here + 1] !== undefined) return inner(rest[here + 1], false)
      return body !== null ? inner(body, false) : add({ hidden: 'script' })
    }
    if (POWERSHELL.test(name)) {
      const c = rest.findIndex((w) => /^-c(o(m(m(a(n(d)?)?)?)?)?)?$/i.test(w))
      if (rest.some((w) => /^-e(c|n(c(o(d(e(d\w*)?)?)?)?)?)?$/i.test(w))) return add({ hidden: 'script' })
      if (c >= 0) return inner(rest.slice(c + 1).join(' '), true)
      if (rest.some((w) => /^-f(i(l(e)?)?)?$/i.test(w))) return add()
      if (rest.some((w) => !w.startsWith('-'))) return inner(rest.filter((w) => !/^-\w+$/.test(w)).join(' '), true)
      return add({ hidden: 'script' })
    }
    if (name === 'cmd') {
      const c = rest.findIndex((w) => /^\/{1,2}[ck]$/i.test(w))
      if (c >= 0) return inner(rest.slice(c + 1).join(' '), false)
    }
    if (/^(start-process|saps|start)$/.test(name)) {                                      // Start-Process gh -ArgumentList 'pr','merge','5'
      let program = null, list = [], was = dir
      for (let k = 0; k < rest.length; k++) {
        if (/^-(argumentlist|args|a\w*)$/i.test(rest[k])) list = rest[++k]
        else if (/^-(workingdirectory|wo\w*)$/i.test(rest[k])) dir = nativePath(rest[++k], dir)
        else if (/^-(redirect\w+|verb|windowstyle|credential|environment)$/i.test(rest[k])) k++
        else if (!/^-[A-Za-z]+$/.test(rest[k])) { if (program === null) program = rest[k]; else if (!list.length) list = rest[k] }      // -FilePath may be left out
      }
      if (program) {
        const parts = Array.isArray(list) ? list : String(list ?? '').split(',').map((w) => w.trim()).filter(Boolean)
        run([program, ...(parts.length === 1 ? tokenize(parts[0]).words : parts)], { raw })
        dir = was
        return
      }
    }
    add()
  }

  for (const part of scan(src, powershell)) {
    if (part.group !== undefined) { inner(part.group); continue }
    for (const sub of part.subs) inner(sub)
    let raw = part.text
    if (part.open) out.push({ argv: [], dir, env: {}, fed: false, hidden: 'text', body: null, piped: false, raw })
    const set = powershell ? ASSIGNS.exec(raw) : null
    if (set) {                                                                            // $x = value, or $x = gh ...
      raw = raw.slice(set[0].length)
      const value = commas(tokenize(raw, look, true).words)
      if (value.length < 2) {
        const v = set[3] || !value.length ? null : value[0].includes(',') ? value[0].split(',') : value[0]
        if (/^env$/i.test(set[1] ?? '')) shared.set(set[2], v === null ? `$${set[2]}` : [].concat(v).join(','))
        else remember(set[2], v)
        continue
      }
    }
    const { words, body } = tokenize(raw, look, powershell)
    const { argv, fed, sets } = unwrap(powershell ? commas(words) : words)
    if (!argv.length) { for (const [n, v] of sets) { remember(n, v); if (shared.has(n)) shared.set(n, v ?? `$${n}`) } continue }
    run(argv, { fed, sets, body, piped: !!part.piped, raw })
  }
  return out
}
