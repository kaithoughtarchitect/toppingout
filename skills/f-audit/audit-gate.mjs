#!/usr/bin/env node
/**
 * audit-gate.mjs: the script that checks an audit's findings before any model judges them
 * (/f-audit phases 4 and 5). Stdlib only. It never edits the repo it reads.
 *
 *   node audit-gate.mjs check --inputs <inputs.json> --repo <target repo> --pin <sha> --out <gate.json>
 *                             [--rulings <tracked rulings file>] [--roots <roots.json>] [--repair-round]
 *        Reads every seat's output and checks each finding:
 *        fields      a finding missing a field, or with a bad id or path, goes to `repair` (one round); with
 *                    --repair-round it goes to `not_checked`. A repaired copy carries the same id, or, when the id
 *                    was the defect, a line `repairs: <the ref the repair entry gave>`
 *        existence   the file at the pin, the line in range, the quoted code near the line. Quote found elsewhere
 *                    in the file: `relocated` (the line is fixed). Not found, or the path is a folder: `invented`
 *                    (dropped, counted). Quote found but the symbol not: kept, with a "symbol not found" note
 *        redaction   anything that looks like a key, a token or a password is masked before it is written anywhere,
 *                    and the whole quote of a `secret-in-code` finding; AUDIT_GATE_SECRET_LIKE names each one
 *        duplicates  the same id in the same file, or the same path, symbol and check key; the same id in two
 *                    files is kept as two findings and flagged; at most 3 findings per root cause
 *        rulings     a finding the owner's rulings file covers is dropped and counted as `suppressed by ruling R<n>`.
 *                    The file must be tracked and must not be inside --repo
 *        inputs.json is [{"file": "<seat output>", "family": "<label>", "component": "<id>"}]: audit-dispatch.mjs
 *        writes it for its seats, and the foreman adds a row for each host subagent's saved output.
 *        roots.json is {"<finding id>": "<root cause>"}: the foreman's merge of near-duplicates under one cause.
 *        One finding git can't look up is set aside by name (AUDIT_GATE_CHECK_ERROR) and the rest are checked.
 *
 *   node audit-gate.mjs settle --gate <gate.json> --repo <repo> --pin <sha> --out <settled.json> [--tools <file>]
 *        Runs each finding's `verify:` command when it is on the allowlist and the finding says what to `expect:`
 *        (match | no-match), and records `present by command` (expected a match, got one), `absent by command`
 *        (expected none, got none) or `refuted by command` (said to be missing, and the command found it). A
 *        command that expected a match and found none settles nothing: the gate already found the quoted code.
 *        Anything else is left for the foreman to read; nothing outside the allowlist ever runs.
 *
 *   node audit-gate.mjs recheck --items <items.json> --repo <repo> --pin <sha> [--tools <file>]
 *        Open jobs from earlier audit boards, [{"job", "verify", "expect"}]: each ticket's own check under the
 *        same allowlist. `resolved` only on that evidence, never because no finder mentioned it.
 *
 *   node audit-gate.mjs sample --gate <gate.json> --seed <n> --families <A,B> --out <challenge.json>
 *                              [--provisional <json: {"<id>": "CRITICAL|HIGH|MEDIUM|LOW"}>] [--contradictions <id,id>]
 *        Who goes to the skeptic: every provisional HIGH or CRITICAL, every low-confidence finding, every
 *        contradiction, and a random sample of the rest (20%, at least 5, all when fewer than 10; the seed is
 *        recorded). Each gets a skeptic family that did not raise it; with none, `single family`.
 *
 *   node audit-gate.mjs verdicts --gate <gate.json> --challenge <challenge.json> --inputs <verdict inputs.json>
 *                                --repo <repo> --pin <sha> --out <status.json> [--settled <settled.json>]
 *                                [--provisional <json>] [--not-reproduced <id,id>]
 *        Reads the skeptics' verdicts. A skeptic of a finder's own family is refused. REFUTED without a cited
 *        defence (file:line, real at the pin) becomes UNVERIFIABLE; so does CONFIRMED without four cited yes answers.
 *        Two verdicts for one finding are flagged; when they disagree the finding is UNVERIFIABLE.
 *        Status per finding: confirmed, refuted, unverifiable, disputed, unchallenged, or what its command showed
 *        (present, absent or refuted by command). On a provisional HIGH or CRITICAL a command's result never
 *        stands in for a skeptic's verdict that did not come back: that finding is unverifiable.
 *
 *   node audit-gate.mjs allow "<command>" --pin <sha> [--tools <file>]     would this command run? (exit 0 yes, 1 no)
 *   node audit-gate.mjs --self-test
 *
 * The command allowlist: `git grep`, `git ls-files`, `git show <pin>:<path>`, `git log`, and the repo profile's
 * "Audit tools" commands word for word (--tools: one command per line). Git runs without a shell, as
 * `git --no-pager` with GIT_PAGER=cat, the subcommand fixed, bound to the pin, only the flags -n -i -F -w -l -e accepted and `--`
 * before paths; any other argument starting with `-` is refused, so `-O<cmd>` and `--output=<file>` can't run or write.
 * A path that starts with `:` (git's pathspec magic) or leaves the repo is refused.
 *
 * Exit codes: 0 ok · 1 refused (allow: not on the list) · 2 bad usage · 3 error (git or file failure).
 * An error is never read as "nothing found".
 */
import { execFileSync, spawnSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, isAbsolute, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

class Usage extends Error {}

// ---------------------------------------------------------------- the contract

/** Category id -> its code in a finding id. Architecture and dead-code findings carry a label, never a severity. */
export const CATEGORIES = Object.freeze({
  correctness: "COR", security: "SEC", data: "DATA", reliability: "REL", tests: "TEST",
  dependencies: "DEP", "build-ci": "CI", instructions: "INS", architecture: "ARCH", "dead-code": "DEAD",
});
export const LABEL_CATEGORIES = Object.freeze(["architecture", "dead-code"]);
export const LABELS = Object.freeze(["strong", "worth exploring", "speculative"]);
export const CONFIDENCES = Object.freeze(["high", "medium", "low"]);

/** The closed list of check keys, per category. `other` is the one escape, valid in every category. */
export const CHECK_KEYS = Object.freeze({
  correctness: ["wrong-result", "unhandled-case", "swallowed-error", "success-shaped-fallback", "broad-catch", "race", "resource-leak", "fitted-to-tests", "stale-contract"],
  security: ["authn-missing", "authz-missing", "injection", "path-traversal", "unsafe-deserialise", "secret-in-code", "weak-crypto", "data-exposure", "ssrf", "unsafe-default", "repo-instruction"],
  data: ["schema-drift", "migration-unsafe", "non-atomic-write", "tenant-leak", "missing-constraint", "data-loss"],
  reliability: ["no-timeout", "no-retry-bound", "unobservable-failure", "no-error-tracking", "no-health-check", "no-rollback", "unbounded-growth"],
  tests: ["critical-path-untested", "test-cannot-fail", "over-mocked", "time-bomb", "no-tests", "tests-not-run"],
  dependencies: ["known-vulnerable", "unpinned", "abandoned", "unused-dependency", "licence"],
  "build-ci": ["ci-missing", "ci-skips-tests", "ci-secret-exposure", "build-not-reproducible", "gate-not-enforced", "no-tools"],
  instructions: ["contradiction", "stale-instruction", "unenforced-rule", "prompt-unsafe-input"],
  architecture: ["duplicated-logic", "layer-breach", "needless-abstraction", "parallel-system"],
  "dead-code": ["unused-code", "unreachable-code", "dead-flag"],
});

export const REQUIRED_FIELDS = Object.freeze(["id", "category", "check", "path", "symbol", "line", "claim", "quote", "impact", "confidence", "verify"]);
const FIELD_KEYS = [...REQUIRED_FIELDS, "absence", "expect", "root", "repairs"];
const SEVERITY_WORD = /\b(CRITICAL|HIGH|MEDIUM|LOW)\b/;
export const SEVERITIES = Object.freeze(["CRITICAL", "HIGH", "MEDIUM", "LOW"]);
export const MAX_PER_ROOT_CAUSE = 3;
const NEAR_LINES = 5;
const MIN_QUOTE_CHARS = 8;

// ---------------------------------------------------------------- redaction

// The plan check's detector list (skills/f-plancheck/plancheck-dispatch.mjs) and more shapes; a copy, so this
// script runs on its own. Each is [pattern, what replaces it]: `$1` keeps the words in front of the value.
export const MASK = "[REDACTED]";
const SECRET_SHAPES = Object.freeze([
  // a private key: the whole block through its END line (to the end of the text when the END line is cut off)
  [/-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|$)/g, MASK],
  [/\bsk-or-v1-[A-Za-z0-9_-]{20,}/g, MASK],
  [/\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}/g, MASK],
  [/\bsk-ant-[A-Za-z0-9_-]{20,}/g, MASK],
  [/\bgh[pousr]_[A-Za-z0-9]{20,}/g, MASK],
  [/\bgithub_pat_[A-Za-z0-9_]{20,}/g, MASK],
  [/\bglpat-[A-Za-z0-9_-]{16,}/g, MASK],
  [/\b[sr]k_(?:live|test)_[A-Za-z0-9]{10,}/g, MASK],
  [/\bAKIA[0-9A-Z]{16}\b/g, MASK],
  [/\bxox[baprs]-[A-Za-z0-9-]{20,}/g, MASK],
  [/\bAIza[0-9A-Za-z_-]{35}/g, MASK],
  [/\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g, MASK],
  // scheme://user:password@host: the password
  [/\b([a-z][a-z0-9+.-]*:\/\/[^\s:/@"'`]*:)[^\s@/"'`]+@/gi, `$1${MASK}@`],
  // an Authorization header, and a bearer token on its own
  [/\b(Authorization["']?\s*[:=]\s*["']?\s*(?:Basic|Bearer|Token)\s+)[^\s"'`,;]{8,}/gi, `$1${MASK}`],
  [/\b(Bearer\s+)(?:[A-Za-z0-9._~+/=-]{32,}|(?=[A-Za-z0-9._~+/=-]*\d)[A-Za-z0-9._~+/=-]{20,})/gi, `$1${MASK}`],
]);
// A name that says "secret" anywhere in it (DB_PASSWORD, apiKey, GITHUB_TOKEN), then = or : (a type between them
// allowed: `apiKey: string = "..."`), then a value. The name stays, the value is masked. A value counts only when
// it is a quoted literal, or a long unquoted run with a digit in it that is not a call or a property path: so
// `tokenizer: createTokenizerInstance` and `password = request.form.get("pw")` are left alone.
const SECRET_WORD = "(?:api[_-]?key|secret|token|passwd|password|pwd|private[_-]?key|access[_-]?key|credential)";
const SECRET_SEP = "[\"'`]?(?:\\s*:\\s*[A-Za-z_][\\w.<>\\[\\]| ?]{0,40}?\\s*=(?![=~])>?|\\s*=(?![=~])>?|\\s*:(?!:))\\s*";
const OPAQUE = "[A-Za-z0-9_\\-/+=]";
const SECRET_ASSIGN = new RegExp(`(${SECRET_WORD}[A-Za-z0-9_-]*${SECRET_SEP})(?:(["'\`])(?:\\\\.|(?!\\2)[^\\\\\\r\\n])+\\2|(?=${OPAQUE}*\\d)(?=${OPAQUE}*[A-Za-z])${OPAQUE}{16,}(?![A-Za-z0-9_\\-/+=.(\\[]))`, "gi");
// NAME=value with no spaces, as in an env file: any value of 8 or more characters (a variable or a URL is not one)
const SECRET_ENV = /\b([A-Z][A-Z0-9_]*(?:API_?KEY|SECRET|TOKEN|PASSWD|PASSWORD|PWD|PRIVATE_?KEY|ACCESS_?KEY|CREDENTIAL)[A-Z0-9_]*=)([^\s"'`#()$]{8,})(?=\s|$)/gm;

/** Pure. `text` with anything that looks like a key, a token or a password masked. */
export function redact(text) {
  if (typeof text !== "string") return text;
  let out = text;
  for (const [re, to] of SECRET_SHAPES) out = out.replace(re, to);
  out = out.replace(SECRET_ASSIGN, (_m, head, q) => `${head}${q || ""}${MASK}${q || ""}`);
  return out.replace(SECRET_ENV, (m, head, value) => (value.includes("://") || value.includes(MASK) ? m : `${head}${MASK}`));
}

/** Pure. A value from a seat's output, safe to print in a record: no control characters, not too long, masked. */
const printable = (v, max = 160) => redact(String(v ?? "").replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028\u2029\ufeff]/g, "?").slice(0, max));

// ---------------------------------------------------------------- the output shapes

// `FINDING <id>`, in any Markdown dressing, with or without a colon, with or without words after the id. A line
// that sets out to be a finding heading and gives no id still starts a finding (one with no id, so it goes to
// repair): it is never read as more text of the finding before it.
const FINDING_LINE = /^\W*FINDING\b/;
const FINDING_HEAD = /^\W*FINDING\b\s*:?\s*([^\s:,;]\S*)/;
const headId = (line) => { const m = FINDING_HEAD.exec(plain(line)); return m ? m[1].replace(/[:.,;]+$/, "") : null; };
const SECTION_HEAD = /^\s*(?:#{1,6}\s*)?(CHECKED AND FINE|NOT CHECKED)\s*:?\s*$/i;
const NO_FINDINGS = /^\s*(?:#{1,6}\s*)?NO FINDINGS\.?\s*$/im;
const UNREAD_REFUSAL = /\b(?:unverified|could not read|blocked by policy)\b/i;
const VERDICT_HEAD = /^\s*(?:#{1,6}\s*)?VERDICT\s+(\S+?):?\s+(CONFIRMED|REFUTED|UNVERIFIABLE)\b/;

// a seat may dress a heading or a field name in Markdown (**FINDING x**, - **claim:** ...): read through it
const plain = (l) => l.replace(/[*`]/g, "");
const FIELD_LINE = /^\s*(?:[-*]\s+)?\**([A-Za-z-]+)\**:\**\s?(.*)$/;

/**
 * Pure. The dispatcher's floor for a seat's output: a finder's needs a `FINDING <id>` line, or a `NO FINDINGS`
 * line with no unread-refusal words; a skeptic's needs a `VERDICT <id>: CONFIRMED|REFUTED|UNVERIFIABLE` line.
 * No severity tag is asked for: a finder never rates.
 */
export function hasAuditShape(text, kind = "find") {
  if (typeof text !== "string") return false;
  const lines = text.split(/\r?\n/);
  if (kind === "refute") return lines.some((l) => VERDICT_HEAD.test(plain(l)));
  if (lines.some((l) => headId(l))) return true;
  if (UNREAD_REFUSAL.test(text)) return false;
  return NO_FINDINGS.test(text);
}

/** Pure. A seat's finder output -> {findings, checkedFine, notChecked, noFindings}. Fields are `key: value` lines;
 *  `quote:` is followed by a fenced block; a line that starts no field continues the one before it. */
export function parseFindings(text) {
  const out = { findings: [], checkedFine: [], notChecked: [], noFindings: NO_FINDINGS.test(text || "") };
  let cur = null, field = null, section = null, fence = false;
  const push = () => { if (cur) { for (const k of Object.keys(cur)) if (typeof cur[k] === "string") cur[k] = cur[k].trim(); out.findings.push(cur); } cur = null; field = null; };
  for (const raw of String(text || "").split(/\r?\n/)) {
    if (fence) {
      if (/^\s*```/.test(raw)) { fence = false; field = null; } else cur.quote += `${raw}\n`;
      continue;
    }
    if (FINDING_LINE.test(plain(raw))) {
      push(); section = null;
      const id = headId(raw);
      cur = id ? { id } : { id: "", heading: raw.trim() };
      continue;
    }
    const sec = SECTION_HEAD.exec(plain(raw));
    if (sec) { push(); section = /fine/i.test(sec[1]) ? "checkedFine" : "notChecked"; continue; }
    if (cur) {
      const m = FIELD_LINE.exec(raw);
      if (m && FIELD_KEYS.includes(m[1].toLowerCase()) && m[1].toLowerCase() !== "id") {
        field = m[1].toLowerCase();
        cur[field] = m[2];
        continue;
      }
      if (field === "quote" && /^\s*```/.test(raw)) { fence = true; cur.quote = ""; continue; }
      if (field && raw.trim()) cur[field] += `\n${raw.trim()}`;
      continue;
    }
    if (section && raw.trim()) out[section].push(raw.replace(/^\s*[-*]\s+/, "").trim());
  }
  push();
  for (const f of out.findings) tidy(f);
  return out;
}

// the closed-value fields, read leniently: "high (traced end to end)" is high, "Line 42" is 42
function tidy(f) {
  for (const k of ["category", "check", "path", "symbol", "line", "confidence", "absence", "expect", "repairs"]) if (typeof f[k] === "string") f[k] = plain(f[k]).trim();
  const first = (k, re) => { const m = re.exec(String(f[k] ?? "")); if (m) f[k] = m[1].toLowerCase(); };
  first("confidence", /^\s*(high|medium|low|strong|worth exploring|speculative)\b/i);
  first("absence", /^\s*(full-search|sample)\b/i);
  first("expect", /^\s*(no-match|match)\b/i);
  first("line", /^\s*(?:line\s+)?(\d+)\b/i);
  first("category", /^\s*([a-z-]+)\b/i);
  first("check", /^\s*([a-z0-9-]+)\b/i);
}

/** Pure. A skeptic's output -> [{id, verdict, present, ships, reachable, harmful, defence, severity, note}]. */
export function parseVerdicts(text) {
  const out = [];
  let cur = null;
  for (const raw of String(text || "").split(/\r?\n/)) {
    const head = VERDICT_HEAD.exec(plain(raw));
    if (head) { cur = { id: head[1], verdict: head[2] }; out.push(cur); continue; }
    const m = cur && FIELD_LINE.exec(raw);
    if (m && ["present", "ships", "reachable", "harmful", "defence", "defense", "severity", "note"].includes(m[1].toLowerCase()))
      cur[m[1].toLowerCase().replace("defense", "defence")] = plain(m[2]).trim();
  }
  return out;
}

// ---------------------------------------------------------------- field check

const pathOf = (p) => String(p || "").trim().replace(/\\/g, "/").replace(/\/{2,}/g, "/").replace(/^\.\//, "");
// a path git can be asked about as a plain path: no pathspec magic (`:(top)x`, `:/`), no control character
const plainPath = (p) => !p.startsWith(":") && !/[\u0000-\u001f\u007f]/.test(p);
/** A finding id: its category's code, a dash, then letters, digits, dots, dashes and underscores. Safe in a shell
 *  word, a file name and a comma-separated list. */
export const ID_RE = /^[A-Z]+-[A-Za-z0-9._-]{1,80}$/;
const idOk = (id) => ID_RE.test(String(id)) && !String(id).includes("..");
// an id that failed that rule, as it may be written into a record or sent back to a seat: nothing but safe characters
const shownId = (id) => (idOk(id) ? String(id) : printable(id, 90).replace(/[^A-Za-z0-9._-]/g, "?").replace(/\.{2,}/g, "?") || "(no id)");
const isAbsence = (f) => ["full-search", "sample"].includes(String(f.absence || "").toLowerCase());

/** Pure. What a finding lacks or gets wrong, as a list of reasons; empty means it passes the field check. */
export function fieldDefects(f) {
  const d = [];
  for (const k of REQUIRED_FIELDS) if (!String(f[k] ?? "").trim()) d.push(k === "id" && f.heading ? `missing id: the heading '${printable(f.heading, 90)}' names none (write FINDING <id>)` : `missing ${k}`);
  if (d.length) return d;
  const cat = String(f.category).toLowerCase();
  if (!CATEGORIES[cat]) return [`category '${printable(f.category, 40)}' is not one of ${Object.keys(CATEGORIES).join(", ")}`];
  const check = String(f.check).toLowerCase();
  if (check !== "other" && !CHECK_KEYS[cat].includes(check)) d.push(`check '${printable(f.check, 60)}' is not on the ${cat} list (${CHECK_KEYS[cat].join(", ")}, other)`);
  if (!idOk(f.id)) d.push(`id '${shownId(f.id)}' must be ${CATEGORIES[cat]}-<check key>-<slug>: letters, digits, dots, dashes and underscores only, at most 80 after the code, no '..'`);
  else if (!String(f.id).startsWith(`${CATEGORIES[cat]}-`)) d.push(`id must start with ${CATEGORIES[cat]}- (its category)`);
  const p = pathOf(f.path);
  if (!plainPath(String(f.path).trim())) d.push(`path '${printable(f.path)}' must be a plain path from the repo root: no leading ':' and no control character`);
  else if (p.startsWith("/") || /^[A-Za-z]:/.test(p) || p.split("/").includes("..")) d.push(`path '${printable(f.path)}' must be inside the repo`);
  const conf = String(f.confidence).toLowerCase();
  if (LABEL_CATEGORIES.includes(cat)) {
    if (!LABELS.includes(conf)) d.push(`a ${cat} finding carries a label (Strong / Worth exploring / Speculative), got '${printable(f.confidence, 40)}'`);
  } else if (!CONFIDENCES.includes(conf)) d.push(`confidence must be high, medium or low, got '${printable(f.confidence, 40)}'`);
  if (!isAbsence(f) && !/^\d+$/.test(String(f.line).trim())) d.push(`line must be a number, got '${printable(f.line, 40)}'`);
  // a quote like "}" is in every file: it places nothing
  if (!isAbsence(f) && String(f.quote).replace(/\s+/g, "").length < MIN_QUOTE_CHARS) d.push(`quote is too short to place the finding (fewer than ${MIN_QUOTE_CHARS} characters of code)`);
  if (f.absence !== undefined && !isAbsence(f)) d.push(`absence must be full-search or sample, got '${printable(f.absence, 40)}'`);
  if (isAbsence(f) && String(f.line).trim() !== "0") d.push("an absence claim has line 0 and names the folder searched; a finding with code to quote is not an absence claim");
  if (f.expect !== undefined && !["match", "no-match"].includes(String(f.expect).toLowerCase())) d.push(`expect must be match or no-match, got '${printable(f.expect, 40)}'`);
  for (const k of ["claim", "impact"]) {
    const w = SEVERITY_WORD.exec(String(f[k]));
    if (w) d.push(`${k} uses the severity word ${w[1]}: say what goes wrong, for whom, when; the foreman rates after checking`);
  }
  return d;
}

// ---------------------------------------------------------------- existence

const squash = (l) => l.replace(/\s+/g, " ").trim();

/** Pure. Every 1-based line where `quote` (its non-blank lines, whitespace squashed) starts in `fileText`. */
export function quotePositions(fileText, quote) {
  const want = String(quote).split(/\r?\n/).map(squash).filter(Boolean);
  if (!want.length) return [];
  const have = String(fileText).split(/\r?\n/).map((l, i) => [squash(l), i + 1]).filter(([l]) => l);
  const at = [];
  for (let i = 0; i + want.length <= have.length; i++) {
    let ok = have[i][0].includes(want[0]);
    for (let k = 1; ok && k < want.length; k++) ok = have[i + k][0].includes(want[k]);
    if (ok) at.push(have[i][1]);
  }
  return at;
}

const bareSymbol = (s) => (String(s).replace(/\(.*$/, "").trim().split(/[.#:]+|->/).filter(Boolean).pop() || "").trim();

/**
 * The existence check. `show(path)` returns the file's text at the pin, or null when it isn't there.
 * `show.has(path)` says whether a file or a folder is there, `show.kind(path)` which of the two.
 * Returns {status: "exists" | "relocated" | "invented" | "absence", line?, reason?, note?}. A finding whose quoted
 * code is in the file but whose `symbol:` is not is kept, with a note: seats name anonymous code in many ways.
 */
export function existence(f, show) {
  const path = pathOf(f.path);
  if (isAbsence(f)) {   // a claim that something is missing has nothing to quote, but the place it names must be real
    if (path !== "." && path !== "" && show.has && !show.has(path)) return { status: "invented", reason: `${path} is not in the repo at the pin (an absence claim names the file or folder that was searched)` };
    return { status: "absence" };
  }
  const text = show(path);
  if (text === null) return { status: "invented", reason: show.kind && show.kind(path) === "tree" ? `${path} is a folder at the pin, not a file (only an absence claim names a folder)` : `${path} is not in the repo at the pin` };
  const at = quotePositions(text, f.quote);
  if (!at.length) return { status: "invented", reason: `the quoted code is not in ${path} at the pin` };
  const sym = bareSymbol(f.symbol);
  const lost = sym && sym !== "-" && sym !== "module" && !new RegExp(`(?<![A-Za-z0-9_$])${sym.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![A-Za-z0-9_$])`).test(text);
  const note = lost ? { note: `symbol not found: '${sym}' is not in ${path} at the pin (the quoted code is)` } : {};
  const line = Number(f.line), total = text.split(/\r?\n/).length;
  const nearest = at.reduce((a, b) => (Math.abs(b - line) < Math.abs(a - line) ? b : a));
  if (line >= 1 && line <= total && Math.abs(nearest - line) <= NEAR_LINES) return { status: "exists", line, ...note };
  return { status: "relocated", line: nearest, ...note, reason: line >= 1 && line <= total ? `quoted code found at line ${nearest}, not ${line}` : `line ${line} is out of range (${total} lines); quoted code found at line ${nearest}` };
}

// ---------------------------------------------------------------- duplicates, cap, rulings

const dupKey = (f) => `${pathOf(f.path).toLowerCase()}|${bareSymbol(f.symbol).toLowerCase()}|${String(f.check).toLowerCase()}`;
const uniq = (a) => [...new Set(a.filter(Boolean))];

/** Pure. Merge duplicates: the same id in the same file, or the same path, symbol and check key. The first one
 *  seen is kept and remembers every seat family that raised it (the skeptic must come from another). Two findings
 *  that share an id but name different files are two findings: both are kept, the later one under `<id>.2`, and
 *  both are flagged. Returns {kept, merged, clashes}. */
export function dedupe(findings) {
  const kept = [], byId = new Map(), byKey = new Map();
  const low = (v) => String(v).toLowerCase();
  let merged = 0, clashes = 0;
  for (const f of findings) {
    const sameId = byId.get(low(f.id));
    const first = byKey.get(dupKey(f)) || (sameId && low(pathOf(sameId.path)) === low(pathOf(f.path)) ? sameId : null);
    if (first) {
      merged++;
      first.families = uniq([...first.families, ...(f.families || [])]);
      first.components = uniq([...first.components, ...(f.components || [])]);
      first.also_raised_as = uniq([...(first.also_raised_as || []), f.id].filter((x) => x !== first.id));
      if (!first.also_raised_as.length) delete first.also_raised_as;
      continue;
    }
    const k = { ...f, families: uniq(f.families || []), components: uniq(f.components || []) };
    if (sameId) {
      let i = 2;
      while (byId.has(low(`${f.id}.${i}`))) i++;
      k.id = `${f.id}.${i}`;
      k.id_clash = `raised as ${f.id}, which is also the id of a finding in ${sameId.path}: kept apart as ${k.id}`;
      sameId.id_clash = sameId.id_clash || `another finding, in ${k.path}, came with this id: it is kept apart as ${k.id}`;
      clashes++;
    }
    kept.push(k); byId.set(low(k.id), k);
    if (!byKey.has(dupKey(f))) byKey.set(dupKey(f), k);
  }
  return { kept, merged, clashes };
}

/** Pure. At most `max` findings per root cause (the finding's `root:`, else its check key and file). The rest are
 *  listed under the last one kept, never lost. Returns {kept, capped}. */
export function capPerRootCause(findings, max = MAX_PER_ROOT_CAUSE) {
  const seen = new Map(), kept = [], capped = [];
  for (const f of findings) {
    const key = (f.root ? `root:${String(f.root).toLowerCase()}` : `${String(f.check).toLowerCase()}|${pathOf(f.path).toLowerCase()}`);
    const group = seen.get(key) || [];
    if (group.length >= max) { capped.push({ id: f.id, root: key, under: group[group.length - 1].id }); continue; }
    group.push(f); seen.set(key, group); kept.push(f);
  }
  return { kept, capped };
}

const globRe = (g) => new RegExp(`^${pathOf(g).split("**").map((part) => part.split("*").map((x) => x.replace(/[.+?^${}()|[\]\\]/g, "\\$&")).join("[^/]*")).join(".*")}$`, "i");

/**
 * Pure. The rulings file (templates/AUDIT-RULINGS.md): rows `| R<n> | kind | finding id | check key | path | the
 * owner's words | revisit when |`. A row counts only with the owner's words filled in. Returns {rulings, ignored}.
 */
export function parseRulings(text) {
  const rulings = [], ignored = [];
  for (const line of String(text || "").split(/\r?\n/)) {
    const cells = line.split("|").map((c) => c.trim());
    if (!/^R\d+$/.test(cells[1] || "")) continue;
    const [, r, kind, id, check, path, words, revisit] = cells;
    const blank = (v) => !v || v === "-" || v.includes("<");
    const clean = (v) => String(v || "").replace(/`/g, "").trim();
    if (blank(words)) { ignored.push(`${r}: no owner's words, not applied`); continue; }
    if (blank(id) && (blank(check) || blank(path))) { ignored.push(`${r}: names no finding id and no check key with a path, not applied`); continue; }
    rulings.push({ r, kind: clean(kind).toLowerCase(), id: blank(id) ? null : clean(id), check: blank(check) ? null : clean(check).toLowerCase(), path: blank(path) ? null : clean(path), words, revisit: blank(revisit) ? "" : revisit });
  }
  return { rulings, ignored };
}

/** Pure. The ruling that covers this finding, or null: its id, or its check key on a path the ruling's pattern matches. */
export function rulingFor(f, rulings) {
  return rulings.find((x) => (x.id && x.id.toLowerCase() === String(f.id).toLowerCase())
    || (x.check && x.path && x.check === String(f.check).toLowerCase() && globRe(x.path).test(pathOf(f.path)))) || null;
}

// ---------------------------------------------------------------- the sample and the skeptic

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** Pure. The random sample of the findings nothing else sends to the skeptic: 20%, at least 5, all when fewer
 *  than 10. The same ids and seed always give the same sample. */
export function drawSample(ids, seed) {
  const pool = [...ids].sort();
  if (pool.length < 10) return pool;
  const rnd = mulberry32(Number(seed));
  for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
  return pool.slice(0, Math.max(5, Math.ceil(pool.length * 0.2))).sort();
}

/** Pure. A skeptic family for a finding: the first of `families` that did not raise it, or null (single family). */
export function skepticFamily(f, families) {
  return families.find((x) => !(f.families || []).includes(x)) || null;
}

/** Pure. Who goes to the skeptic and why. `provisional` maps id -> the foreman's provisional rating. */
export function challengeSet(findings, { provisional = {}, contradictions = [], seed, families = [] }) {
  const why = new Map();
  const add = (id, reason) => why.set(id, [...(why.get(id) || []), reason]);
  for (const f of findings) {
    const p = String(provisional[f.id] || "").toUpperCase();
    if (p === "CRITICAL" || p === "HIGH") add(f.id, `provisional ${p}`);
    const conf = String(f.confidence).toLowerCase();
    if (conf === "low" || conf === "speculative" || String(f.absence || "").toLowerCase() === "sample") add(f.id, "low confidence");
    if (contradictions.includes(f.id)) add(f.id, "contradiction between finders");
  }
  const rest = findings.filter((f) => !why.has(f.id)).map((f) => f.id);
  const sample = drawSample(rest, seed);
  for (const id of sample) add(id, "random sample");
  const challenged = findings.filter((f) => why.has(f.id)).map((f) => {
    const fam = skepticFamily(f, families);
    return { id: f.id, why: why.get(f.id), skeptic: fam || "single family: not independently checked" };
  });
  return { seed: Number(seed), sample_size: sample.length, sample_pool: rest.length, challenged, unchallenged: rest.filter((id) => !sample.includes(id)) };
}

const CITE = /([A-Za-z0-9_.\-/\\[\]()@+]+):(\d+)/;
const citeOf = (s) => { const m = CITE.exec(String(s || "")); return m ? { path: pathOf(m[1]), line: Number(m[2]) } : null; };
// a cite outside the repo, or one git can't look up, is not real; it never stops the run
const realCite = (c, show) => {
  if (c.path.startsWith("/") || /^[A-Za-z]:/.test(c.path) || c.path.split("/").includes("..")) return false;
  if (!show) return true;
  let t;
  try { t = show(c.path); } catch { return false; }
  return t !== null && c.line >= 1 && c.line <= t.split(/\r?\n/).length;
};

/**
 * A skeptic's verdict, held to the rules. `skepticFam` is the family that gave it; `show` reads a file at the pin.
 * Refused when the skeptic is of a finder's own family. REFUTED needs a cited defence that is real at the pin;
 * CONFIRMED needs four yes answers, each with a real file:line. Otherwise UNVERIFIABLE, with the reason.
 */
export function ruleVerdict(v, finding, skepticFam, show) {
  // a skeptic's words go into the status record: anything in them that looks like a key is masked first
  const r = ruleVerdictRaw(v, finding, skepticFam, show);
  for (const k of ["note", "defence", "reason"]) if (typeof r[k] === "string") r[k] = printable(r[k], 600);
  return r;
}
function ruleVerdictRaw(v, finding, skepticFam, show) {
  if ((finding.families || []).includes(skepticFam))
    return { verdict: "REFUSED", reason: `the skeptic is of the finder's own family (${skepticFam}): seat another family` };
  const out = { verdict: v.verdict, ...(v.severity ? { severity: (SEVERITY_WORD.exec(v.severity.toUpperCase()) || [])[1] } : {}), ...(v.note ? { note: v.note } : {}) };
  const gates = ["present", "ships", "reachable", "harmful"];
  if (v.verdict === "REFUTED") {
    const c = citeOf(v.defence);
    if (!c) return { ...out, verdict: "UNVERIFIABLE", reason: "REFUTED without a cited defence (file:line)" };
    if (!realCite(c, show)) return { ...out, verdict: "UNVERIFIABLE", reason: `the cited defence ${c.path}:${c.line} is not in the repo at the pin` };
    if (!gates.some((g) => /^no\b/i.test(v[g] || ""))) return { ...out, verdict: "UNVERIFIABLE", reason: "REFUTED, but none of present, ships, reachable, harmful is answered no" };
    return { ...out, defence: v.defence };
  }
  if (v.verdict === "CONFIRMED") {
    for (const g of gates) {
      if (!/^yes\b/i.test(v[g] || "")) return { ...out, verdict: "UNVERIFIABLE", reason: `CONFIRMED, but '${g}' is not answered yes` };
      const c = citeOf(v[g]);
      if (!c) return { ...out, verdict: "UNVERIFIABLE", reason: `CONFIRMED, but '${g}' cites no file:line` };
      if (!realCite(c, show)) return { ...out, verdict: "UNVERIFIABLE", reason: `'${g}' cites ${c.path}:${c.line}, which is not in the repo at the pin` };
    }
    return out;
  }
  return { ...out, verdict: "UNVERIFIABLE", reason: v.note || "the skeptic could not tell" };
}

/**
 * Pure. Several verdicts came back for one finding (`list` is ruleVerdict's results, in the order read): which one
 * counts. A refused one never counts beside a real one. Verdicts that agree: the first, flagged. Verdicts that
 * disagree: UNVERIFIABLE, with both named, never a silent first-wins. Returns {ruled, flag?}.
 */
export function pickVerdict(list) {
  const real = list.filter((r) => r.verdict !== "REFUSED");
  if (!real.length) return { ruled: list[0] };
  if (real.length === 1) return { ruled: real[0] };
  const said = [...new Set(real.map((r) => r.verdict))];
  if (said.length === 1) return { ruled: real[0], flag: `${real.length} verdicts came back, all ${said[0]}: the first is used` };
  const why = `${real.length} skeptic verdicts disagree (${real.map((r) => r.verdict).join(", ")}): read both answers`;
  return { ruled: { verdict: "UNVERIFIABLE", reason: why }, flag: why };
}

/** What a finding's own command can say. "present" and "absent" say the code is, or is not, there: neither says
 *  it is harmful. "refuted" is only ever a claim that something is missing, met by a command that found it. */
export const SETTLED = Object.freeze(["present by command", "absent by command", "refuted by command"]);

/** Pure. A finding's status after phase 5. `ruled` is ruleVerdict's result, or undefined when none came back. */
export function statusOf(f, { challenged, ruled, settled, provisional, notReproduced = false }) {
  const p = String(provisional || "").toUpperCase(), serious = p === "CRITICAL" || p === "HIGH";
  const cmd = SETTLED.includes(settled) ? settled : null;
  const single = !!challenged && /^single family/.test(challenged.skeptic);
  const judged = !!challenged && !single && !!ruled && (ruled.verdict === "CONFIRMED" || ruled.verdict === "REFUTED");
  if (cmd && !judged) {
    // a command's result never stands in for the skeptic on a provisional HIGH or CRITICAL
    if (serious && !single) {
      const why = !challenged ? "it was never sent to a skeptic (run sample again with --provisional)" : !ruled ? "no skeptic verdict came back" : ruled.reason || "the skeptic could not tell";
      return { status: "unverifiable", note: `${cmd}, but ${why}: on a provisional ${p} a command's result does not stand in for the skeptic` };
    }
    const note = single ? "single family: not independently checked" : !challenged ? "" : !ruled ? "no skeptic verdict came back" : `the skeptic: ${ruled.reason || "could not tell"}`;
    return { status: cmd, ...(note ? { note } : {}) };
  }
  if (cmd) {
    // a command and a skeptic that disagree are both evidence: the owner sees both
    const against = cmd === "refuted by command" ? ruled.verdict === "CONFIRMED" : ruled.verdict === "REFUTED";
    if (against) return { status: "disputed", note: `${cmd}, but the skeptic says ${ruled.verdict}${ruled.defence ? ` (${ruled.defence})` : ""}` };
    const base = statusBySkeptic({ challenged, ruled, p, serious, notReproduced });   // they agree: the skeptic's verdict is the status
    return { ...base, note: base.note ? `${base.note}; also ${cmd}` : `also ${cmd}` };
  }
  return statusBySkeptic({ challenged, ruled, p, serious, notReproduced });
}

function statusBySkeptic({ challenged, ruled, p, serious, notReproduced }) {
  if (!challenged) return { status: "unchallenged", ...(serious ? { note: `provisional ${p}, yet not in the challenge set: run sample again with --provisional` } : {}) };
  if (/^single family/.test(challenged.skeptic)) return { status: "unchallenged", note: "single family: not independently checked" };
  if (!ruled || ruled.verdict === "REFUSED") return { status: "unverifiable", note: ruled ? ruled.reason : "no skeptic verdict came back" };
  if (ruled.verdict === "REFUTED") {
    if (serious && notReproduced) return { status: "disputed", note: `refuted (${ruled.defence}), but the foreman could not reproduce it from the cited defence` };
    return { status: "refuted", defence: ruled.defence, ...(serious ? { note: "reproduce the cited defence before it stands; if it can't be reproduced, this is disputed" } : {}) };
  }
  if (ruled.verdict === "CONFIRMED") {
    if (serious && ruled.severity && ruled.severity !== p && ["CRITICAL", "HIGH"].includes(ruled.severity))
      return { status: "disputed", note: `the foreman rates it ${p}, the skeptic ${ruled.severity}` };
    return { status: "confirmed", ...(ruled.severity ? { skeptic_severity: ruled.severity } : {}) };
  }
  return { status: "unverifiable", note: ruled.reason };
}

// ---------------------------------------------------------------- the command allowlist

const GIT_SUBCOMMANDS = ["grep", "ls-files", "show", "log"];
const GIT_FLAGS = ["-n", "-i", "-F", "-w", "-l", "-e"];

/** Pure. Split a command line into words, honouring quotes. Shell syntax outside quotes is refused (null). */
export function words(cmd) {
  const out = [];
  let cur = "", quote = null, any = false;
  for (let i = 0; i < cmd.length; i++) {
    const c = cmd[i];
    if (quote) {
      if (c === quote) quote = null;
      else if (c === "\\" && quote === '"' && (cmd[i + 1] === '"' || cmd[i + 1] === "\\")) cur += cmd[++i];
      else cur += c;
    } else if (c === '"' || c === "'") { quote = c; any = true; }
    else if (/\s/.test(c)) { if (cur || any) out.push(cur); cur = ""; any = false; }
    else if ("|&;<>$`(){}\\\n".includes(c)) return null;
    else cur += c;
  }
  if (quote) return null;
  if (cur || any) out.push(cur);
  return out;
}

const samePin = (rev, pin) => /^[0-9a-f]{7,40}$/i.test(rev) && String(pin).toLowerCase().startsWith(rev.toLowerCase());

/**
 * Pure. May this how-to-check command run? Returns {ok: true, tool: true, command} for an "Audit tools" command
 * given word for word, {ok: true, argv} for an allowed git read (argv starts at the subcommand, with the pin added
 * where the command named no revision), or {ok: false, reason}.
 */
export function allowCommand(cmd, { pin, tools = [] } = {}) {
  const line = String(cmd || "").trim();
  if (!line) return { ok: false, reason: "no command" };
  if (tools.includes(line)) return { ok: true, tool: true, command: line };
  const w = words(line);
  if (!w) return { ok: false, reason: "shell syntax (a pipe, a redirect, a variable, a substitution) is never run" };
  if (w[0] !== "git") return { ok: false, reason: `only git reads and the profile's "Audit tools" commands run; '${w[0]}' is neither` };
  const sub = w[1];
  if (!GIT_SUBCOMMANDS.includes(sub)) return { ok: false, reason: `git ${sub ?? ""} is not one of git ${GIT_SUBCOMMANDS.join(", git ")}` };
  const flags = [], pos = [], paths = [];
  let patternByFlag = false;
  for (let i = 2; i < w.length; i++) {
    const a = w[i];
    if (a === "--") { paths.push(...w.slice(i + 1)); break; }
    if (a.startsWith("-")) {
      if (!GIT_FLAGS.includes(a)) return { ok: false, reason: `the argument '${a}' is refused: only ${GIT_FLAGS.join(" ")} are accepted` };
      flags.push(a);
      if (a === "-e" && sub === "grep") { if (w[i + 1] === undefined) return { ok: false, reason: "-e needs a pattern" }; flags.push(w[++i]); patternByFlag = true; }
      else if (a === "-n" && sub === "log") { if (!/^\d+$/.test(w[i + 1] || "")) return { ok: false, reason: "git log -n needs a number" }; flags.push(w[++i]); }
      continue;
    }
    pos.push(a);
  }
  // a path stays inside the repo and is a plain path or glob: git's pathspec magic (`:(top)`, `:(exclude)`, `:/`) is refused
  const badPath = (p) => (p.startsWith(":") ? `the path '${p}' starts with ':' (pathspec magic is refused)` : p.startsWith("/") || /^[A-Za-z]:/.test(p) || pathOf(p).split("/").includes("..") ? `the path '${p}' is outside the repo` : null);
  for (const p of paths) if (badPath(p)) return { ok: false, reason: badPath(p) };
  if (sub === "show") {
    if (paths.length || pos.length !== 1 || !pos[0].includes(":")) return { ok: false, reason: "git show takes exactly <pin>:<path>" };
    const [rev, ...rest] = pos[0].split(":");
    if (!samePin(rev, pin)) return { ok: false, reason: `git show reads only the pin (${String(pin).slice(0, 12)}), not '${rev}'` };
    if (badPath(rest.join(":"))) return { ok: false, reason: badPath(rest.join(":")) };
    return { ok: true, argv: ["show", ...flags, `${pin}:${rest.join(":")}`] };
  }
  if (sub === "ls-files") {
    for (const p of pos) if (badPath(p)) return { ok: false, reason: badPath(p) };
    return { ok: true, argv: ["ls-files", ...flags, "--", ...pos, ...paths], headMustBePin: true };
  }
  if (sub === "grep") {
    const pattern = patternByFlag ? [] : pos.slice(0, 1), revs = patternByFlag ? pos : pos.slice(1);
    if (!patternByFlag && !pattern.length) return { ok: false, reason: "git grep needs a pattern" };
    const given = patternByFlag ? flags.filter((_x, i) => flags[i - 1] === "-e") : pattern;
    if (given.some((x) => !x.trim())) return { ok: false, reason: "an empty pattern matches every line and settles nothing" };
    if (revs.length > 1 || (revs.length === 1 && !samePin(revs[0], pin))) return { ok: false, reason: `git grep reads only the pin (${String(pin).slice(0, 12)})` };
    return { ok: true, argv: ["grep", ...flags, ...pattern, pin, "--", ...paths] };
  }
  if (pos.length > 1 || (pos.length === 1 && !samePin(pos[0], pin))) return { ok: false, reason: `git log reads only the pin (${String(pin).slice(0, 12)})` };
  return { ok: true, argv: ["log", ...flags, pin, "--", ...paths] };
}

const gitEnv = () => ({ ...process.env, GIT_PAGER: "cat", GIT_TERMINAL_PROMPT: "0" });

/** Runs one allowed command. Returns {ran: true, exit, output} or {ran: false, reason}. Git runs without a shell. */
export function runAllowed(cmd, { repo, pin, tools = [] }) {
  const a = allowCommand(cmd, { pin, tools });
  if (!a.ok) return { ran: false, reason: a.reason };
  if (a.tool) {
    const r = spawnSync(a.command, { cwd: repo, shell: true, encoding: "utf8", env: gitEnv(), maxBuffer: 1 << 26 });
    if (r.error) return { ran: false, reason: `the tool did not start: ${r.error.message}` };
    return { ran: true, tool: true, exit: r.status, output: redact(`${r.stdout || ""}${r.stderr || ""}`) };
  }
  if (a.headMustBePin) {
    const head = spawnSync("git", ["--no-pager", "-C", repo, "rev-parse", "HEAD"], { encoding: "utf8", env: gitEnv() });
    if (head.status !== 0) return { ran: false, reason: `can't read HEAD in ${repo}: ${String(head.stderr).trim()}` };
    if (head.stdout.trim() !== pin) return { ran: false, reason: `git ls-files reads the checkout, and its HEAD (${head.stdout.trim().slice(0, 12)}) is not the pin` };
  }
  const r = spawnSync("git", ["--no-pager", "-C", repo, ...a.argv], { encoding: "utf8", env: gitEnv(), maxBuffer: 1 << 26 });
  if (r.error) return { ran: false, reason: `git did not start: ${r.error.message}` };
  if (r.status !== 0 && r.status !== 1) return { ran: false, reason: `git ${a.argv[0]} exit ${r.status}: ${String(r.stderr).trim().slice(0, 200)}` };
  return { ran: true, exit: r.status, output: redact(r.stdout || "") };
}

/** A finding settled by its own command: only with `expect:`, only on the allowlist, and never from a tool's exit
 *  code alone (a tool's output is read by the foreman). Returns {settled: one of SETTLED, or null with `why`}.
 *  A finding in the gate record has already had its file and quote found at the pin, so a command that expected
 *  a match and found none proves only that the command looked in the wrong place: it settles nothing. Only a
 *  re-check of an earlier job (`ctx.recheck`), which has no quote to go by, reads that as "gone". */
export function settle(f, ctx) {
  if (!f.expect) return { settled: null, why: "no expect: line, so the command's output is for the foreman to read" };
  if (f.verify_masked) return { settled: null, why: "its command held something that looked like a key and was masked, so it can't be run as written: the foreman checks it by hand" };
  const r = runAllowed(f.verify, ctx);
  if (!r.ran) return { settled: null, why: r.reason };
  if (r.tool) return { settled: null, why: "an audit tool's output is triaged by the foreman", exit: r.exit, output: r.output.slice(0, 2000) };
  const matched = r.output.trim().length > 0;
  const want = String(f.expect).toLowerCase() === "match";
  const output = r.output.slice(0, 2000);
  if (want && matched) return { settled: "present by command", output };
  if (!want && !matched) return { settled: "absent by command", output };
  if (!want || ctx.recheck) return { settled: "refuted by command", output };
  return { settled: null, why: "not settled: its command expected a match and found none, yet the gate found the finding's file and quoted code at the pin. The command searched the wrong place or the wrong words, so it proves nothing either way: the foreman reads it" };
}

// ---------------------------------------------------------------- the check pipeline

/** `git show <pin>:<path>` as a function: the text, or null when the path isn't in the tree at the pin. */
export function showAt(repo, pin) {
  const cache = new Map(), kinds = new Map();
  // "blob" (a file), "tree" (a folder) or null (not in the tree at the pin). ls-tree prints nothing for a path that
  // isn't there and fails only on a real error, so "not there" and "git broke" can't be mistaken for each other.
  // The entry must carry the very name asked for: `src/` would list the folder's files, and a pattern is no path.
  const kind = (asked) => {
    const path = String(asked).replace(/\/+$/, "");
    if (!path || !plainPath(path)) return null;   // git is never handed pathspec magic or a control character
    if (kinds.has(path)) return kinds.get(path);
    const r = spawnSync("git", ["--no-pager", "--literal-pathspecs", "-C", repo, "ls-tree", "-z", pin, "--", path], { encoding: "utf8", env: gitEnv() });
    if (r.error || r.status !== 0) throw new Error(`can't read ${path} at ${String(pin).slice(0, 12)} in ${repo}: ${r.error ? r.error.message : String(r.stderr).trim()}`);
    const entry = r.stdout.split("\0").map((l) => /^\d+ (\w+) [0-9a-f]+\t([\s\S]*)$/.exec(l)).find((m) => m && m[2] === path);
    kinds.set(path, entry ? entry[1] : null);
    return kinds.get(path);
  };
  const show = (path) => {
    if (cache.has(path)) return cache.get(path);
    let text = null;   // a folder is not a file, with or without its trailing slash
    if (!String(path).endsWith("/") && kind(path) === "blob") text = execFileSync("git", ["--no-pager", "-C", repo, "show", `${pin}:${path}`], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], env: gitEnv(), maxBuffer: 1 << 28 });
    cache.set(path, text);
    return text;
  };
  show.kind = kind;
  show.has = (path) => kind(path) !== null;   // a file or a folder in the tree at the pin
  return show;
}

const SECRET_KEY = "secret-in-code";
// what a secret-in-code finding quoted that could be the secret itself: each quoted literal, and each bare value after = or :
const secretPieces = (quote) => uniq([...String(quote).matchAll(/(["'`])((?:\\.|(?!\1)[^\\\r\n]){4,})\1/g)].map((m) => m[2])
  .concat([...String(quote).matchAll(/[=:]\s*([^\s"'`;,(){}[\]]{6,})/g)].map((m) => m[1])));

/** A finding as it may be written down: every text field masked. A secret-in-code finding quotes the secret by
 *  design, in whatever shape it has, so its whole quote is replaced, and whatever the quote held is masked in its
 *  other fields too. Returns [the safe copy, how many fields changed]. */
const redactFinding = (f) => {
  let n = 0;
  const out = {};
  const isSecret = String(f.check).toLowerCase() === SECRET_KEY;
  const pieces = isSecret ? secretPieces(f.quote) : [];
  for (const [k, v] of Object.entries(f)) {
    out[k] = typeof v === "string" ? redact(v) : v;
    if (isSecret && ["claim", "impact", "verify", "root"].includes(k)) for (const piece of pieces) out[k] = out[k].split(piece).join(MASK);
    if (isSecret && k === "quote") out[k] = `${MASK} (the quoted code of a ${SECRET_KEY} finding is never written down: read ${pathOf(f.path)} line ${f.line} at the pin)`;
    if (out[k] !== v) n++;
  }
  if (n || isSecret) out.secret_like = true;
  if (out.verify !== f.verify) out.verify_masked = true;   // the command on record is no longer the one the finder wrote
  return [out, n];
};

/**
 * The whole phase 4 check over parsed seat outputs. `seats` is [{family, component, file, text}]; `roots` maps a
 * finding id to the root cause the foreman gave it (near-duplicates the script could not match).
 * Returns the gate record: findings (kept), repair, not_checked, invented, suppressed, capped, secret_like, and counts.
 */
export function gate(seats, { show, rulings = [], repairRound = false, roots = {} }) {
  const rec = { findings: [], repair: [], not_checked: [], invented: [], suppressed: [], capped: [], no_coverage: [], secret_like: [], check_errors: [], id_clashes: [], roots_unknown: [], counts: {} };
  const passed = [], defective = [];
  const coverage = new Map(), position = new Map();
  let raised = 0, relocated = 0, redacted = 0;
  for (const seat of seats) {
    const parsed = parseFindings(seat.text);
    // a seat's repair answer carries no coverage sections: coverage is asked of a seat once, over all its answers
    const who = `${seat.component} (${seat.family})`;
    coverage.set(who, coverage.get(who) || parsed.checkedFine.length > 0 || parsed.notChecked.length > 0);
    for (const line of parsed.notChecked) rec.not_checked.push({ component: seat.component, family: seat.family, what: printable(line, 1000) });
    for (const raw of parsed.findings) {
      raised++;
      position.set(who, (position.get(who) || 0) + 1);
      // where the seat raised it: the handle a repair names when the id itself was the defect
      const ref = `${seat.component}/${seat.family}#${position.get(who)}`;
      const f = { ...raw, families: [seat.family], components: [seat.component] };
      const id = shownId(f.id);
      const isSecret = String(f.check || "").toLowerCase().replace(/[*`\s]/g, "") === SECRET_KEY;
      const defects = fieldDefects(f).map((d) => redact(d));
      if (defects.length) {
        if (isSecret) rec.secret_like.push(`${id} (${ref}, sent to repair)`);
        defective.push({ id, ref, was: String(f.id), component: seat.component, family: seat.family, defects });
        continue;
      }
      f.category = String(f.category).toLowerCase(); f.check = String(f.check).toLowerCase(); f.path = pathOf(f.path);
      let ex;
      try { ex = existence(f, show); } catch (e) {
        // one finding git can't look up never stops the run: it is set aside by name, and the rest are checked
        const why = printable(String(e && e.message ? e.message : e).split(/\r?\n/)[0], 300);
        rec.check_errors.push(`${id} (${ref}): ${why}`);
        rec.not_checked.push({ component: seat.component, family: seat.family, what: `finding ${id} (${ref}): could not be checked against the pin: ${why}` });
        if (isSecret) rec.secret_like.push(`${id} (${ref}, not checked)`);
        continue;
      }
      if (ex.status === "invented") {
        rec.invented.push({ id, ref, component: seat.component, family: seat.family, reason: printable(ex.reason, 400) });
        if (isSecret) rec.secret_like.push(`${id} (${ref}, dropped as invented)`);
        continue;
      }
      if (ex.status === "relocated") { relocated++; f.relocated = `line ${f.line} -> ${ex.line}`; f.line = String(ex.line); }
      if (ex.note) f.symbol_note = ex.note;
      const [safe, n] = redactFinding(f);
      redacted += n;
      if (safe.secret_like) rec.secret_like.push(safe.id);
      passed.push(safe);
    }
  }
  for (const [who, covered] of coverage) if (!covered) rec.no_coverage.push(`${who}: the seat gave no "CHECKED AND FINE" or "NOT CHECKED" section`);
  // a defective finding whose repaired copy passed is done with. The copy is the one with the same id, or, when the
  // id itself was the defect, the one whose `repairs:` line names the defective one (its ref, or the id it had)
  const low = (v) => String(v).toLowerCase();
  const passedIds = new Set(passed.map((f) => low(f.id)));
  const repairsNamed = new Set(passed.filter((f) => f.repairs).map((f) => low(f.repairs)));
  let repaired = 0;
  for (const { was, ...d } of defective) {
    if (passedIds.has(low(d.id)) || [d.ref, d.id, was].some((x) => x && repairsNamed.has(low(x)))) repaired++;
    else if (repairRound) rec.not_checked.push({ component: d.component, family: d.family, what: `finding ${d.id} (${d.ref}): ${d.defects.join("; ")} (after its repair round)` });
    else rec.repair.push(d);
  }
  const { kept: unique, merged, clashes } = dedupe(passed);
  rec.id_clashes = unique.filter((f) => f.id_clash).map((f) => `${f.id}: ${f.id_clash}`);
  const live = [];
  for (const f of unique) {
    const r = rulingFor(f, rulings);
    if (r) rec.suppressed.push({ id: f.id, by: r.r, note: `suppressed by ruling ${r.r}` }); else live.push(f);
  }
  for (const [id, root] of Object.entries(roots)) {
    const f = live.find((x) => low(x.id) === low(id));
    if (f) f.root = printable(root, 200); else rec.roots_unknown.push(printable(id, 90));
  }
  const { kept, capped } = capPerRootCause(live);
  rec.findings = kept; rec.capped = capped; rec.secret_like = uniq(rec.secret_like);
  rec.counts = { raised, kept: kept.length, repair: rec.repair.length, repaired, not_checked: rec.not_checked.length, invented: rec.invented.length, relocated, duplicates_merged: merged, same_id_kept_apart: clashes, suppressed: rec.suppressed.length, capped: capped.length, redacted_fields: redacted, check_errors: rec.check_errors.length };
  return rec;
}

// ---------------------------------------------------------------- CLI

function arg(name, fallback, argv) {
  const flag = `--${name}`;
  const at = argv.flatMap((a, i) => (a === flag ? [i] : []));
  if (at.length === 0) return fallback;
  if (at.length > 1) throw new Usage(`${flag} was supplied ${at.length} times`);
  const v = argv[at[0] + 1];
  if (v === undefined || v === "" || v.startsWith("--")) throw new Usage(`${flag} needs a non-empty value`);
  return v;
}
const must = (name, argv) => { const v = arg(name, undefined, argv); if (v === undefined) throw new Usage(`--${name} is required`); return v; };
const readJson = (p) => JSON.parse(readFileSync(resolve(p), "utf8"));
const writeJson = (p, data) => { mkdirSync(dirname(resolve(p)), { recursive: true }); writeFileSync(resolve(p), `${JSON.stringify(data, null, 2)}\n`); };
const toolsOf = (argv) => { const t = arg("tools", undefined, argv); return t ? readFileSync(resolve(t), "utf8").split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith("#")) : []; };
const list = (v) => String(v || "").split(",").map((x) => x.trim()).filter(Boolean);

function fullPin(repo, pin) {
  if (!/^[0-9a-f]{7,40}$/i.test(pin || "")) throw new Usage("--pin must be a 7-40 character commit sha");
  return execFileSync("git", ["--no-pager", "-C", repo, "rev-parse", "--verify", `${pin}^{commit}`], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], env: gitEnv() }).trim();
}

/** Is `child` the folder `parent` or somewhere under it? Links are followed where the paths exist. */
export function isInside(child, parent) {
  const real = (x) => { try { return realpathSync(resolve(x)); } catch { return resolve(x); } };
  const rel = relative(real(parent), real(child));
  return rel === "" || (!rel.startsWith("..") && !isAbsolute(rel));
}

/** The rulings file must be tracked, and must not be a file of the repo under audit (`repo`): an untracked or
 *  repo-supplied file never adds an exemption. */
export function trackedRulings(file, repo) {
  const abs = resolve(file);
  if (repo && isInside(abs, repo)) throw new Usage(`the rulings file ${file} is inside --repo, the code under audit: repo text never adds an exemption. Keep the rulings in the records (the profile's "Audit rulings" row) and give --repo the audit's worktree at the pin`);
  if (!existsSync(abs)) throw new Error(`the rulings file ${file} doesn't exist (copy templates/AUDIT-RULINGS.md, commit it, then run again; or leave --rulings out)`);
  const r = spawnSync("git", ["--no-pager", "-C", dirname(abs), "ls-files", "--error-unmatch", "--", abs], { encoding: "utf8", env: gitEnv() });
  if (r.status !== 0) throw new Error(`the rulings file ${file} is not tracked by git: only a tracked file's rulings count`);
  return parseRulings(readFileSync(abs, "utf8"));
}

function main() {
  const argv = process.argv.slice(2);
  if (argv.includes("--self-test")) return selfTest();
  const cmd = argv[0];
  try {
    if (cmd === "allow") {
      const pin = must("pin", argv);
      const a = allowCommand(argv[1], { pin, tools: toolsOf(argv) });
      console.log(a.ok ? `AUDIT_GATE_ALLOWED ${a.tool ? "an audit tool, word for word" : `git ${a.argv.join(" ")}`}` : `AUDIT_GATE_REFUSED ${a.reason}`);
      process.exit(a.ok ? 0 : 1);
    }
    if (cmd === "sample") {
      const g = readJson(must("gate", argv));
      const seed = must("seed", argv);
      if (!/^\d+$/.test(seed)) throw new Usage("--seed must be a whole number (record it in the run record)");
      const prov = arg("provisional", undefined, argv);
      const set = challengeSet(g.findings, { provisional: prov ? readJson(prov) : {}, contradictions: list(arg("contradictions", "", argv)), seed, families: list(must("families", argv)) });
      writeJson(must("out", argv), set);
      console.log(`AUDIT_GATE_CHALLENGE seed=${set.seed} challenged=${set.challenged.length} sample=${set.sample_size}/${set.sample_pool} unchallenged=${set.unchallenged.length} single_family=${set.challenged.filter((c) => /^single family/.test(c.skeptic)).length}`);
      return;
    }
    const repo = resolve(must("repo", argv));
    const pin = fullPin(repo, must("pin", argv));
    if (cmd === "check") {
      const inputs = readJson(must("inputs", argv));
      if (!Array.isArray(inputs) || !inputs.length) throw new Usage("--inputs must be a non-empty list of {file, family, component}");
      const seats = inputs.map((x) => {
        if (!x || !x.file || !x.family || !x.component) throw new Usage("every --inputs row needs file, family and component");
        return { ...x, text: readFileSync(resolve(x.file), "utf8") };
      });
      const rulingsArg = arg("rulings", undefined, argv);
      const ruled = rulingsArg ? trackedRulings(rulingsArg, repo) : { rulings: [], ignored: [] };
      const rootsArg = arg("roots", undefined, argv);
      const roots = rootsArg ? readJson(rootsArg) : {};
      if (!roots || typeof roots !== "object" || Array.isArray(roots) || Object.values(roots).some((v) => typeof v !== "string" || !v.trim())) throw new Usage('--roots must be a JSON object {"<finding id>": "<the root cause, in a few words>"}');
      const rec = { pin, repair_round: argv.includes("--repair-round"), ...gate(seats, { show: showAt(repo, pin), rulings: ruled.rulings, repairRound: argv.includes("--repair-round"), roots }), rulings_ignored: ruled.ignored };
      writeJson(must("out", argv), rec);
      for (const l of ruled.ignored) console.log(`AUDIT_GATE_RULING_IGNORED ${l}`);
      for (const l of rec.no_coverage) console.log(`AUDIT_GATE_NO_COVERAGE ${l}`);
      for (const l of rec.check_errors) console.log(`AUDIT_GATE_CHECK_ERROR ${l}`);
      for (const l of rec.id_clashes) console.log(`AUDIT_GATE_SAME_ID ${l}`);
      for (const l of rec.roots_unknown) console.log(`AUDIT_GATE_ROOT_UNKNOWN ${l}: --roots names a finding that is not among the kept ones`);
      console.log(`AUDIT_GATE ${Object.entries(rec.counts).map(([k, v]) => `${k}=${v}`).join(" ")}`);
      if (rec.secret_like.length) console.log(`AUDIT_GATE_SECRET_LIKE ${rec.secret_like.join(", ")}: a finding of a secret in code, or text that looks like a key, was masked. Open the file at the pin; if the secret is live, tell the owner now. It is never a finding or a job`);
      if (rec.repair.length) console.log(`AUDIT_GATE_REPAIR ${rec.repair.length} finding(s) go back to their seats once, then run check again with --repair-round`);
      // every finding failing its lookup is git failing, not the seats: an error, never "nothing found"
      if (rec.check_errors.length && rec.check_errors.length === rec.counts.raised) throw new Error(`no finding could be checked against the pin (${rec.check_errors[0]})`);
    } else if (cmd === "settle") {
      const g = readJson(must("gate", argv)), ctx = { repo, pin, tools: toolsOf(argv) };
      const out = g.findings.map((f) => ({ id: f.id, verify: f.verify, ...settle(f, ctx) }));
      writeJson(must("out", argv), { pin, settled: out });
      const n = (s) => out.filter((x) => x.settled === s).length;
      console.log(`AUDIT_GATE_SETTLED ${SETTLED.map((x) => `${x.replace(/ /g, "_")}=${n(x)}`).join(" ")} left_for_the_foreman=${out.filter((x) => !x.settled).length}`);
    } else if (cmd === "recheck") {
      const items = readJson(must("items", argv)), ctx = { repo, pin, tools: toolsOf(argv), recheck: true };
      if (!Array.isArray(items)) throw new Usage("--items must be a list of {job, verify, expect}");
      for (const it of items) {
        const s = settle({ verify: it.verify, expect: it.expect }, ctx);
        // the ticket's check came out as the ticket said it would while the defect stands: it is still there
        const word = s.settled === "refuted by command" ? "resolved by command" : s.settled ? "still present" : `not settled: ${s.why}`;
        console.log(`AUDIT_RECHECK ${printable(it.job, 80)}: ${word}`);
      }
    } else if (cmd === "verdicts") {
      const g = readJson(must("gate", argv)), ch = readJson(must("challenge", argv)), inputs = readJson(must("inputs", argv));
      const settledArg = arg("settled", undefined, argv), provArg = arg("provisional", undefined, argv);
      const settled = Object.fromEntries((settledArg ? readJson(settledArg).settled : []).map((s) => [s.id, s.settled]));
      const provisional = provArg ? readJson(provArg) : {};
      const notRepro = list(arg("not-reproduced", "", argv));
      const show = showAt(repo, pin), byId = new Map(g.findings.map((f) => [f.id.toLowerCase(), f])), came = new Map(), ruled = new Map(), flags = [];
      for (const x of inputs) {
        if (!x || !x.file || !x.family) throw new Usage("every --inputs row needs file and family");
        for (const v of parseVerdicts(readFileSync(resolve(x.file), "utf8"))) {
          const f = byId.get(v.id.toLowerCase());
          if (!f) { console.log(`AUDIT_GATE_VERDICT_UNKNOWN ${printable(v.id, 90)}: no such finding in the gate record`); continue; }
          const r = ruleVerdict(v, f, x.family, show);
          if (r.verdict === "REFUSED") console.log(`AUDIT_GATE_VERDICT_REFUSED ${f.id}: ${r.reason}`);
          came.set(f.id, [...(came.get(f.id) || []), r]);
        }
      }
      for (const [id, list] of came) {
        const picked = pickVerdict(list);
        ruled.set(id, picked.ruled);
        if (picked.flag) { flags.push({ id, flag: picked.flag }); console.log(`AUDIT_GATE_VERDICT_DUPLICATE ${id}: ${picked.flag}`); }
      }
      const chById = new Map(ch.challenged.map((c) => [c.id, c]));
      const out = g.findings.map((f) => ({ id: f.id, ...statusOf(f, { challenged: chById.get(f.id), ruled: ruled.get(f.id), settled: settled[f.id], provisional: provisional[f.id], notReproduced: notRepro.includes(f.id) }) }));
      const counts = {};
      for (const s of out) counts[s.status] = (counts[s.status] || 0) + 1;
      const sampleIds = ch.challenged.filter((c) => c.why.length === 1 && c.why[0] === "random sample").map((c) => c.id);
      const sampleJudged = out.filter((s) => sampleIds.includes(s.id) && ["confirmed", "refuted", "disputed"].includes(s.status)).length;
      const sampleRefuted = out.filter((s) => sampleIds.includes(s.id) && s.status === "refuted").length;
      writeJson(must("out", argv), { pin, seed: ch.seed, counts, sample: { size: sampleIds.length, judged: sampleJudged, refuted: sampleRefuted }, duplicate_verdicts: flags, statuses: out });
      console.log(`AUDIT_GATE_STATUS ${Object.entries(counts).map(([k, v]) => `${k.replace(/ /g, "_")}=${v}`).join(" ")}`);
      console.log(`AUDIT_GATE_SAMPLE refuted ${sampleRefuted} of ${sampleJudged} judged in the random sample of ${sampleIds.length} (a rough estimate)`);
    } else throw new Usage("usage: audit-gate.mjs check|settle|recheck|sample|verdicts|allow|--self-test (see the header)");
  } catch (e) {
    if (e instanceof Usage) { console.error(`AUDIT_GATE_USAGE ${e.message}`); process.exit(2); }
    console.error(`AUDIT_GATE_ERROR ${String(e.stderr || e.message).trim().slice(0, 300)}`);
    process.exit(3);
  }
}

// ---------------------------------------------------------------- self-test

function selfTest() {
  const root = mkdtempSync(join(tmpdir(), "audit-gate-"));
  const results = [];
  const t = (name, fn) => { let ok; try { ok = fn() !== false; } catch (e) { ok = false; name += ` (${e.message})`; } results.push([ok, name]); };
  try {
    const repo = join(root, "repo");
    mkdirSync(join(repo, "src"), { recursive: true });
    const g = (...a) => execFileSync("git", ["-C", repo, ...a], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("config", "commit.gpgsign", "false");
    const code = ["function getOrder(req, res) {", "  const order = db.orders.find(req.params.id);", "  return res.json(order);", "}", "", ...Array(20).fill("// filler"), "function save(x) {", "  try { write(x); } catch (e) {}", "}", ""].join("\n");
    writeFileSync(join(repo, "src", "orders.js"), code);
    const records = join(root, "records");
    mkdirSync(records);
    const gr = (...a) => execFileSync("git", ["-C", records, ...a], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
    gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t"); gr("config", "user.name", "t"); gr("config", "commit.gpgsign", "false");
    writeFileSync(join(records, "RULINGS.md"), "| R | Kind | Finding id | Check key | Path | The owner's words | Revisit when |\n|---|---|---|---|---|---|---|\n| R1 | intentional | - | swallowed-error | `src/**` | \"best effort by design\" | a write that must not be lost |\n| R2 | rejected | SEC-x | - | - | <the owner's words> | - |\n");
    gr("add", "-A"); gr("commit", "-q", "-m", "rulings");
    g("add", "-A"); g("commit", "-q", "-m", "a");
    const pin = g("rev-parse", "HEAD");
    const show = showAt(repo, pin);
    const base = { id: "SEC-authz-missing-orders", category: "security", check: "authz-missing", path: "src/orders.js", symbol: "getOrder", line: "2",
      claim: "getOrder returns any order by id without checking who asks.", quote: "const order = db.orders.find(req.params.id);",
      impact: "any signed-in user reads another user's order, on every request.", confidence: "high", verify: 'git grep -n "orders.find(req.params.id)" -- src/orders.js', expect: "match" };
    const block = (f) => [`FINDING ${f.id}`, ...Object.entries(f).filter(([k]) => k !== "id" && k !== "quote").map(([k, v]) => `${k}: ${v}`), "quote:", "```", f.quote, "```"].join("\n");
    const seatText = (...fs) => `${fs.map(block).join("\n\n")}\n\nCHECKED AND FINE\n- input parsing in src/orders.js\n\nNOT CHECKED\n- the admin routes: out of this component\n`;

    // the output shapes
    t("a finder's output passes the floor without a severity tag", () => hasAuditShape(seatText(base)) && !/\[(CRITICAL|MODERATE|MINOR)\]/.test(seatText(base)));
    t("NO FINDINGS passes; a refusal that says it does not", () => hasAuditShape("NO FINDINGS\n\nCHECKED AND FINE\n- all of it\n") && !hasAuditShape("I could not read the repository.\nNO FINDINGS\n") && !hasAuditShape("some chatter"));
    t("a skeptic's output needs a VERDICT line", () => hasAuditShape("VERDICT SEC-x: REFUTED\ndefence: a.js:1", "refute") && !hasAuditShape(seatText(base), "refute"));
    t("the parser reads every field, the fenced quote and both sections", () => {
      const p = parseFindings(seatText(base));
      return p.findings.length === 1 && REQUIRED_FIELDS.every((k) => p.findings[0][k] === base[k]) && p.checkedFine.length === 1 && p.notChecked.length === 1;
    });
    // fields
    for (const k of REQUIRED_FIELDS.filter((x) => x !== "id")) {
      t(`a finding missing '${k}' goes to repair, then to not checked`, () => {
        const bad = { ...base }; delete bad[k];
        const text = seatText(bad).replace(k === "quote" ? "quote:\n```\nundefined\n```" : "\u0000", "");
        const one = gate([{ family: "A", component: "api", text }], { show });
        const two = gate([{ family: "A", component: "api", text }], { show, repairRound: true });
        return one.repair.length === 1 && one.repair[0].defects.join().includes(`missing ${k}`) && one.findings.length === 0
          && two.repair.length === 0 && two.not_checked.some((n) => n.what.includes(`missing ${k}`));
      });
    }
    t("Markdown dressing and a trailing remark on a closed value are read through", () => {
      const p = parseFindings(`**FINDING ${base.id}**\n- **category:** Security\n- **check:** \`authz-missing\`\n- **path:** \`src/orders.js\`\n- **symbol:** \`getOrder\`\n- **line:** Line 2\n- **claim:** x\n- **quote:**\n\`\`\`js\n${base.quote}\n\`\`\`\n- **impact:** y\n- **confidence:** High (traced end to end)\n- **verify:** read it\n\n## CHECKED AND FINE\n- a\n`).findings[0];
      const v = parseVerdicts(`**VERDICT ${base.id}: REFUTED**\n- **reachable:** no \`src/orders.js:1\`\n- **defense:** \`src/orders.js:1\` never mounted\n`)[0];
      return fieldDefects(p).length === 0 && p.confidence === "high" && p.line === "2" && existence(p, show).status === "exists" && v.verdict === "REFUTED" && /^src\/orders\.js:1/.test(v.defence);
    });
    t("the repair round: a repaired copy replaces the defective one, an unrepaired one is set aside", () => {
      const bad = { ...base }; delete bad.impact;
      const worse = { ...base, id: "SEC-authz-missing-other", symbol: "save" }; delete worse.claim;
      const seats = [{ family: "A", component: "api", text: seatText(bad, worse) }, { family: "A", component: "api", text: seatText(base) }];
      const r = gate(seats, { show, repairRound: true });
      return r.findings.length === 1 && r.counts.repaired === 1 && r.not_checked.filter((n) => /repair round/.test(n.what)).length === 1 && r.counts.raised === 3;
    });
    t("a finding with no id line at all is not a finding", () => parseFindings("category: security\nclaim: x\n").findings.length === 0);
    t("a check key off the closed list, a wrong id prefix and a severity word are defects", () => {
      const d = fieldDefects({ ...base, check: "made-up", id: "COR-x", impact: "CRITICAL: everything breaks" }).join(" | ");
      return d.includes("not on the security list") && d.includes("must start with SEC-") && d.includes("severity word CRITICAL");
    });
    t("a quote too short to place anything is a defect", () => fieldDefects({ ...base, quote: "}" }).join().includes("too short") && fieldDefects({ ...base, quote: "x", absence: "full-search", line: "0" }).length === 0);
    t("an architecture finding carries a label, never high/medium/low", () => fieldDefects({ ...base, id: "ARCH-x", category: "architecture", check: "duplicated-logic", confidence: "high" }).length === 1
      && fieldDefects({ ...base, id: "ARCH-x", category: "architecture", check: "duplicated-logic", confidence: "Worth exploring" }).length === 0);
    // existence
    t("a real finding exists", () => existence(base, show).status === "exists");
    t("existence: a missing file is invented", () => existence({ ...base, path: "src/nope.js" }, show).status === "invented");
    t("existence: a line out of range with the quote in the file is relocated to the real line", () => { const e = existence({ ...base, line: "900" }, show); return e.status === "relocated" && e.line === 2; });
    t("existence: the quote found and the symbol not is kept, with a 'symbol not found' note", () => {
      const named = ["top-level", "anonymous handler", "GET /orders", "<anonymous>", "n/a", "getInvoice"].map((symbol) => existence({ ...base, symbol }, show));
      const r = gate([{ family: "A", component: "api", text: seatText({ ...base, symbol: "anonymous handler" }) }], { show });
      return named.every((e) => e.status === "exists" && /^symbol not found: /.test(e.note)) && !existence(base, show).note && !existence({ ...base, symbol: "-" }, show).note
        && r.findings.length === 1 && r.counts.invented === 0 && /^symbol not found/.test(r.findings[0].symbol_note)
        && existence({ ...base, symbol: "getInvoice", quote: "const order = db.orders.findForUser(user, id);" }, show).status === "invented";
    });
    t("existence: a folder is not a file, with or without its trailing slash", () => ["src", "src/", "src/orders.js/"].every((path) => existence({ ...base, path }, show).status === "invented")
      && /is a folder at the pin/.test(existence({ ...base, path: "src" }, show).reason) && show("src/") === null && show.kind("src/") === "tree" && show.kind("src/orders.js") === "blob");
    t("a path git can't take as a plain path never reaches git, and never stops the check", () => {
      const odd = [":(top)src/orders.js", ":/", ":(exclude)x", "a\u0000b", "src/orders.js\tx", "src/*", "*", "--help", "SRC/orders.js", ".git/config"];
      const kept = gate([{ family: "A", component: "api", text: seatText({ ...base, id: "SEC-odd-path", path: ":(top)src/orders.js" }, base) }], { show });
      return odd.every((path) => existence({ ...base, path }, show).status === "invented") && existence({ ...base, path: "src//orders.js" }, show).status === "exists"
        && fieldDefects({ ...base, path: ":(top)src/orders.js" }).join().includes("no leading ':'") && fieldDefects({ ...base, path: "a\u0000b" }).join().includes("control character")
        && fieldDefects({ ...base, path: "src//orders.js" }).length === 0 && pathOf("src//orders.js") === "src/orders.js"
        && kept.findings.length === 1 && kept.repair.length === 1 && kept.repair[0].id === "SEC-odd-path";
    });
    t("one finding git fails on is set aside by its id and seat; the rest are still checked", () => {
      const broken = (path) => { if (path === "src/boom.js") throw new Error("fatal: bad object\nmore"); return show(path); };
      broken.has = show.has; broken.kind = show.kind;
      const r = gate([{ family: "B", component: "api", text: seatText({ ...base, id: "SEC-boom", path: "src/boom.js" }, base) }], { show: broken });
      return r.findings.length === 1 && r.findings[0].id === base.id && r.counts.check_errors === 1 && r.check_errors[0] === "SEC-boom (api/B#1): fatal: bad object"
        && r.not_checked.some((n) => n.family === "B" && /^finding SEC-boom \(api\/B#1\): could not be checked against the pin: fatal: bad object$/.test(n.what));
    });
    t("existence: a quote found elsewhere in the file is relocated", () => { const e = existence({ ...base, symbol: "save", line: "3", quote: "try { write(x); } catch (e) {}" }, show); return e.status === "relocated" && e.line === 27; });
    t("existence: a quote that is nowhere in the file is invented", () => existence({ ...base, quote: "const order = db.orders.findForUser(user, id);" }, show).status === "invented");
    t("the gate drops and counts an invented finding and fixes a relocated line", () => {
      const r = gate([{ family: "A", component: "api", text: seatText({ ...base, id: "SEC-a", path: "src/nope.js" }, { ...base, line: "40" }) }], { show });
      return r.counts.invented === 1 && r.counts.relocated === 1 && r.findings.length === 1 && r.findings[0].line === "2";
    });
    // redaction
    const key = `sk-or-v1-${"a".repeat(24)}`, aws = `AKIA${"ABCDEFGH".repeat(2)}`, fnd0 = { ...base, families: ["A"] };
    t("redaction masks keys and tokens and keeps the name of an assignment", () => {
      const r = redact(`use ${key} and ${aws}; password = "${"x".repeat(20)}"`);
      return !r.includes(key) && !r.includes(aws) && r.includes("password = \"[REDACTED]") && redact("nothing secret here") === "nothing secret here";
    });
    t("redaction: a name with a prefix or a suffix, quoted or as an env line", () => {
      const cases = ["AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", 'DB_PASSWORD = "Sup3rS3cretPassw0rd99"', "GITHUB_TOKEN=abcdefghijklmnopqrstuvwxyz012345", 'OPENAI_API_KEY: "abcdefghijklmnopqrstuvwxyz"',
        'const apiKey: string = "abcd1234"', '"clientSecret": "s3cr3t-value"', "db_password: correcthorse42battery", ":password => 'hunter2hunter'", "DB_PASSWORD=correcthorsebatterystaple"];
      const out = cases.map(redact);
      return out.every((r, i) => r !== cases[i] && r.includes(MASK) && !/wJalr|Sup3r|abcdefghij|abcd1234|s3cr3t|correcthorse|hunter2/.test(r))
        && out[0] === `AWS_SECRET_ACCESS_KEY=${MASK}` && out[1] === `DB_PASSWORD = "${MASK}"` && out[3] === `OPENAI_API_KEY: "${MASK}"` && out[4] === `const apiKey: string = "${MASK}"`;
    });
    t("redaction: a short quoted password, and one with spaces and symbols", () => redact('password = "hunter2hunter"') === `password = "${MASK}"` && redact('password = "p@ss w0rd!! with symbols 123456"') === `password = "${MASK}"`
      && redact('const secretKey = "abc"; const x = 1') === `const secretKey = "${MASK}"; const x = 1` && redact("pwd='a'") === `pwd='${MASK}'`);
    t("redaction: a private key block is masked whole, through its END line", () => {
      const pem = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEAxyzxyzxyzxyzxyzxyz\nabcdabcdabcd\n-----END RSA PRIVATE KEY-----";
      const cut = "before\n-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAA\nAAAAB3NzaC1yc2E";
      return redact(`key:\n${pem}\nafter`) === `key:\n${MASK}\nafter` && redact(cut) === `before\n${MASK}` && redact(`${pem}\n${pem}`) === `${MASK}\n${MASK}`;
    });
    t("redaction: token shapes of code hosts and payment keys", () => ["github" + "_pat_11ABCDEFG0abcdefghijkl_mnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd", "sk" + "_live_51H8abcdefghijklmnopqrstuvwxyz", "rk" + "_live_51H8abcdefghijklmnopqrstuvwxyz", "gl" + "pat-abcdefghijklmnopqrst", `ghp_${"a1".repeat(18)}`]
      .every((tok) => redact(`use ${tok} here`) === `use ${MASK} here`));
    t("redaction: the password in scheme://user:password@host", () => redact("postgres://admin:S3cretPass@db.example.com:5432/prod") === `postgres://admin:${MASK}@db.example.com:5432/prod`
      && redact("redis://:p4ss@cache:6379") === `redis://:${MASK}@cache:6379` && redact("http://localhost:8080/path@x and https://user@host/x") === "http://localhost:8080/path@x and https://user@host/x");
    t("redaction: an Authorization header, Basic or Bearer", () => redact("Authorization: Basic dXNlcjpwYXNzd29yZHBhc3N3b3Jk") === `Authorization: Basic ${MASK}` && redact('"Authorization": "Bearer abc.def-ghi_123"') === `"Authorization": "Bearer ${MASK}"`
      && redact("curl -H 'Authorization: Bearer shorttok1'") === `curl -H 'Authorization: Bearer ${MASK}'` && redact(`Bearer ${"x".repeat(40)}`) === `Bearer ${MASK}` && redact("a bearer token is sent") === "a bearer token is sent");
    t("redaction leaves ordinary code alone", () => ["tokenizer: createTokenizerInstance", 'password = request.form.get("pw")', "const token = await getToken(user);", "if (password == \"\") return;", "token === expectedToken", "secret = config.secrets.lookup(name)",
      "apiKey: process.env.API_KEY,", "password: str", "tokens = []", "max_tokens: 4096", "TOKEN=$OTHER_TOKEN", "TOKEN_URL=https://auth.example.com/oauth/token", "std::secret::Key", "the token: it is never checked", "passwordResetHandler(req, res)", 'git grep -n -F -e "password = " -- src/']
      .every((line) => redact(line) === line));
    t("a secret-in-code finding has its whole quote masked, whatever the secret looks like, and is always flagged", () => {
      writeFileSync(join(repo, "src", "db.yml"), "db:\n  user: admin\n  pass: hunter2\n  dsn: tiger-lily\n"); g("add", "-A"); g("commit", "-q", "-m", "db");
      const s2 = showAt(repo, g("rev-parse", "HEAD"));
      const f = { ...base, id: "SEC-secret-in-code-db", check: "secret-in-code", path: "src/db.yml", symbol: "-", line: "3", quote: "  pass: hunter2\n  dsn: tiger-lily", claim: "the database pass hunter2 is committed in src/db.yml.", verify: 'git grep -n -F -e "tiger-lily" -- src/db.yml' };
      const r = gate([{ family: "A", component: "cfg", text: seatText(f, { ...f, id: "SEC-secret-in-code-ghost", path: "src/nope.yml" }, { ...f, id: "sec bad id" }) }], { show: s2 });
      const k = r.findings[0], all = JSON.stringify(r);
      return r.findings.length === 1 && k.secret_like && k.quote.startsWith(MASK) && k.quote.includes("src/db.yml line 3") && !all.includes("hunter2") && !all.includes("tiger-lily") && k.verify_masked && settle(k, { repo, pin }).settled === null
        && r.secret_like.length === 3 && gate([{ family: "A", component: "cfg", text: seatText(f) }, { family: "B", component: "cfg", text: seatText(f) }], { show: s2 }).secret_like.length === 1 && r.secret_like[0] === "SEC-secret-in-code-db" && r.secret_like.some((x) => /SEC-secret-in-code-ghost .*dropped as invented/.test(x)) && r.secret_like.some((x) => /sent to repair/.test(x));
    });
    t("defects, an invented finding's reason and a skeptic's note and defence are masked too", () => {
      const pw = `ghp_${"z9".repeat(18)}`;
      const r = gate([{ family: "A", component: "api", text: seatText({ ...base, id: "SEC-a", confidence: pw }, { ...base, id: "SEC-b", path: `src/${pw}.js` }, { ...base, id: "SEC-c", symbol: pw, quote: "nothing like this is in the file" }) }], { show });
      const v = ruleVerdict({ verdict: "REFUTED", reachable: "no", defence: `src/orders.js:1 guarded by ${pw}`, note: `password = "hunter2"` }, fnd0, "B", show);
      const u = ruleVerdict({ verdict: "UNVERIFIABLE", note: `needs the live key ${pw}` }, fnd0, "B", show);
      return r.repair.length === 1 && r.invented.length === 2 && !JSON.stringify([r, v, u]).includes(pw) && !JSON.stringify(v).includes("hunter2") && v.verdict === "REFUTED" && v.defence.includes(MASK) && u.reason.includes(MASK);
    });
    t("a finding that quotes a key is masked before it is written, and flagged", () => {
      writeFileSync(join(repo, "src", "cfg.js"), `const API_TOKEN = "${key}";\n`); g("add", "-A"); g("commit", "-q", "-m", "cfg");
      const pin2 = g("rev-parse", "HEAD");
      const f = { ...base, id: "SEC-secret-cfg", check: "secret-in-code", path: "src/cfg.js", symbol: "API_TOKEN", line: "1", quote: `const API_TOKEN = "${key}";`, claim: "a key is committed in src/cfg.js." };
      const r = gate([{ family: "A", component: "cfg", text: seatText(f) }], { show: showAt(repo, pin2) });
      return r.findings.length === 1 && r.findings[0].secret_like && !JSON.stringify(r).includes(key) && r.counts.redacted_fields >= 1;
    });
    // headings and ids
    t("a FINDING heading is read with a colon, with words after the id, and in any Markdown dressing", () => {
      const heads = [`FINDING: ${base.id}`, `### FINDING ${base.id} \u2014 missing auth`, `**FINDING ${base.id}:** no owner check`, `- FINDING ${base.id}`, `> ## \`FINDING ${base.id}\``, `FINDING ${base.id}.`];
      return heads.every((h) => { const p = parseFindings(seatText(base).replace(`FINDING ${base.id}`, h)).findings; return p.length === 1 && p[0].id === base.id && fieldDefects(p[0]).length === 0 && hasAuditShape(h); })
        && !hasAuditShape("NO FINDINGS HERE, I could not read it") && parseFindings("FINDINGS\n- none").findings.length === 0;
    });
    t("a FINDING line that gives no usable id starts a finding that goes to repair: it is never merged into the one before", () => {
      const text = `${block(base)}\n\nFINDING\ncategory: security\nclaim: a second thing\n\n### FINDING: \u2014 no id here\ncategory: data\n\nCHECKED AND FINE\n- x\n`;
      const p = parseFindings(text), r = gate([{ family: "A", component: "api", text }], { show });
      return p.findings.length === 3 && p.findings[0].category === "security" && p.findings[0].claim === base.claim && p.findings[1].id === "" && p.findings[1].claim === "a second thing"
        && r.findings.length === 1 && r.repair.length === 2 && /^missing id: the heading 'FINDING' names none/.test(r.repair[0].defects[0]) && r.repair[0].ref === "api/A#2" && r.repair[1].ref === "api/A#3";
    });
    t("a finding id is the category code, a dash, then letters, digits, dots, dashes and underscores: nothing a shell or a path could read", () => {
      const bad = ["SEC-$(touch pwned)", "SEC-a;b", "SEC-a,b", "SEC-../../etc", "SEC-a..b", "SEC-a/b", "SEC-a b", "sec-lower", "SEC-", `SEC-${"x".repeat(81)}`, "SEC-a\u200bb", "SEC-a|b", "SEC-`id`", "SEC-a'b"];
      const r = gate([{ family: "A", component: "api", text: seatText({ ...base, id: "SEC-$(touch\u200bpwned);x,y" }) }], { show });
      return bad.every((id) => fieldDefects({ ...base, id }).some((d) => /^id '/.test(d))) && ["SEC-a", "SEC-authz-missing.orders_get-2", `SEC-${"x".repeat(80)}`].every((id) => fieldDefects({ ...base, id }).length === 0)
        && fieldDefects({ ...base, id: "COR-x" }).join().includes("must start with SEC-") && r.findings.length === 0 && r.repair.length === 1 && /^[A-Za-z0-9._?-]+$/.test(r.repair[0].id) && r.repair[0].ref === "api/A#1" && !/\$\(|;x|​/.test(JSON.stringify(r.repair));
    });
    t("a repair of a bad id lands: its `repairs:` line names the ref (or the old id), and a repair answer needs no coverage sections", () => {
      const first = seatText({ ...base, id: "SEC-bad;id" }, { ...base, id: "SEC-other", symbol: "save", line: "27", quote: "try { write(x); } catch (e) {}", impact: undefined }).replace("impact: undefined\n", "");
      const one = gate([{ family: "B", component: "api", text: first }], { show });
      const answer = `${block({ ...base, id: "SEC-authz-missing-orders-get", repairs: one.repair[0].ref })}\n\n${block({ ...base, id: "SEC-other", symbol: "save", line: "27", quote: "try { write(x); } catch (e) {}" })}\n`;
      const two = gate([{ family: "B", component: "api", text: first }, { family: "B", component: "api", text: answer }], { show, repairRound: true });
      const byOldId = gate([{ family: "B", component: "api", text: first }, { family: "B", component: "api", text: answer.replace(`repairs: ${one.repair[0].ref}`, "repairs: SEC-bad;id") }], { show, repairRound: true });
      const unnamed = gate([{ family: "B", component: "api", text: first }, { family: "B", component: "api", text: answer.replace(/repairs: .*\n/, "") }], { show, repairRound: true });
      return one.repair.length === 2 && one.repair[0].ref === "api/B#1" && one.no_coverage.length === 0
        && two.findings.length === 2 && two.counts.repaired === 2 && two.not_checked.filter((n) => /repair round/.test(n.what)).length === 0 && two.no_coverage.length === 0
        && byOldId.counts.repaired === 2 && unnamed.counts.repaired === 1 && unnamed.findings.length === 2 && unnamed.not_checked.filter((n) => /repair round/.test(n.what)).length === 1
        && gate([{ family: "B", component: "db", text: block(base) }], { show }).no_coverage.length === 1;
    });
    // duplicates, cap, rulings
    t("the same id on two files is two findings: both kept, the later renamed and both flagged, never merged", () => {
      const other = { ...base, path: "src/cfg2.js", symbol: "-", line: "1", quote: "const order = db.orders.find(req.params.id);" };
      const d = dedupe([{ ...base, families: ["A"], components: ["a"] }, { ...other, families: ["B"], components: ["b"] }, { ...other, path: "src/third.js", families: ["B"], components: ["b"] }]);
      const same = dedupe([{ ...base, families: ["A"], components: ["a"] }, { ...base, symbol: "other", families: ["B"], components: ["b"] }]);
      return d.kept.length === 3 && d.merged === 0 && d.clashes === 2 && d.kept.map((f) => f.id).join() === `${base.id},${base.id}.2,${base.id}.3` && d.kept.every((f) => f.id_clash) && d.kept[0].families.join() === "A"
        && same.kept.length === 1 && same.merged === 1 && same.clashes === 0 && !same.kept[0].id_clash;
    });
    t("--roots: the foreman's root cause for near-duplicates is applied before the cap, and an unknown id is said", () => {
      // four findings the script can't match: one file, four check keys
      const text = seatText(...["authz-missing", "other", "data-exposure", "unsafe-default"].map((check, i) => ({ ...base, id: `SEC-r-${i + 1}`, symbol: "-", check })));
      const plainRun = gate([{ family: "A", component: "api", text }], { show });
      const r = gate([{ family: "A", component: "api", text }], { show, roots: { "SEC-r-1": "no owner check", "SEC-r-2": "no owner check", "SEC-r-3": "no owner check", "SEC-r-4": "no owner check", "SEC-gone": "x" } });
      return plainRun.findings.length === 4 && r.findings.length === 3 && r.capped.length === 1 && r.capped[0].id === "SEC-r-4" && r.findings.every((f) => f.root === "no owner check") && r.roots_unknown.join() === "SEC-gone";
    });
    t("duplicates merge by id, and the kept finding remembers both families", () => {
      const r = gate([{ family: "A", component: "api", text: seatText(base) }, { family: "B", component: "api", text: seatText({ ...base, claim: "the same thing, said by another seat." }) }], { show });
      return r.findings.length === 1 && r.counts.duplicates_merged === 1 && r.findings[0].families.join() === "A,B";
    });
    t("duplicates merge by path, symbol and check key when the ids differ", () => {
      const r = gate([{ family: "A", component: "api", text: seatText(base, { ...base, id: "SEC-authz-missing-get-order-2" }) }], { show });
      return r.findings.length === 1 && r.findings[0].also_raised_as.join() === "SEC-authz-missing-get-order-2";
    });
    t("at most 3 findings per root cause; the rest are listed, never lost", () => {
      const many = [1, 2, 3, 4, 5].map((i) => ({ ...base, id: `SEC-r-${i}`, symbol: `s${i}`, root: "no ownership check on reads" }));
      const { kept, capped } = capPerRootCause(many);
      return kept.length === 3 && capped.length === 2 && capped[0].under === "SEC-r-3";
    });
    t("a ruling suppresses and counts; a ruling without the owner's words is not applied", () => {
      const { rulings, ignored } = trackedRulings(join(records, "RULINGS.md"), repo);
      const sw = { ...base, id: "COR-swallowed-save", category: "correctness", check: "swallowed-error", symbol: "save", line: "27", quote: "try { write(x); } catch (e) {}" };
      const r = gate([{ family: "A", component: "api", text: seatText(sw, base, { ...base, id: "SEC-x", symbol: "module", check: "other" }) }], { show, rulings });
      return rulings.length === 1 && ignored.length === 1 && r.counts.suppressed === 1 && r.suppressed[0].note === "suppressed by ruling R1" && r.findings.length === 2;
    });
    t("an untracked rulings file is refused", () => { writeFileSync(join(records, "LOOSE.md"), "| R1 | intentional | SEC-x | - | - | \"ok\" | - |\n"); try { trackedRulings(join(records, "LOOSE.md"), repo); return false; } catch (e) { return /not tracked/.test(e.message); } });
    t("a rulings file inside the repo under audit is refused, tracked or not", () => {
      writeFileSync(join(repo, "RULINGS.md"), "| R1 | intentional | - | authz-missing | `**` | \"by design\" | - |\n"); g("add", "-A"); g("commit", "-q", "-m", "a planted rulings file");
      const refused = (f) => { try { trackedRulings(f, repo); return false; } catch (e) { return e instanceof Usage && /inside --repo/.test(e.message); } };
      const ok = refused(join(repo, "RULINGS.md")) && refused(join(repo, "src", "..", "RULINGS.md")) && isInside(join(repo, "src"), repo) && !isInside(records, repo) && !isInside(`${repo}-other`, repo);
      g("rm", "-q", "RULINGS.md"); g("commit", "-q", "-m", "gone");
      return ok;
    });
    // the sample and the skeptic
    const ids = (n) => Array.from({ length: n }, (_, i) => `COR-f-${String(i).padStart(3, "0")}`);
    t("the sample is seeded: the same seed gives the same draw, another seed another", () => drawSample(ids(60), 7).join() === drawSample(ids(60), 7).join() && drawSample(ids(60), 7).join() !== drawSample(ids(60), 8).join());
    t("the sample is 20%, at least 5, and all when fewer than 10", () => drawSample(ids(60), 1).length === 12 && drawSample(ids(12), 1).length === 5 && drawSample(ids(9), 1).length === 9 && drawSample(ids(3), 1).length === 3);
    t("who goes to the skeptic: serious, low confidence, contradictions, and the sample", () => {
      const fs = ids(30).map((id, i) => ({ id, confidence: i === 1 ? "low" : "high", families: ["A"] }));
      const c = challengeSet(fs, { provisional: { [fs[0].id]: "HIGH" }, contradictions: [fs[2].id], seed: 3, families: ["A", "B"] });
      const by = Object.fromEntries(c.challenged.map((x) => [x.id, x]));
      return by[fs[0].id].why[0] === "provisional HIGH" && by[fs[1].id].why[0] === "low confidence" && by[fs[2].id].why[0] === "contradiction between finders"
        && c.sample_size === 6 && c.challenged.length === 9 && c.unchallenged.length === 21 && c.challenged.every((x) => x.skeptic === "B");
    });
    t("one family only: nothing is independently checked", () => challengeSet([{ id: "COR-a", confidence: "low", families: ["A"] }], { seed: 1, families: ["A"] }).challenged[0].skeptic === "single family: not independently checked"
      && statusOf({}, { challenged: { skeptic: "single family: not independently checked" } }).status === "unchallenged");
    const fnd = { ...base, families: ["A"] };
    const yes = { present: "yes src/orders.js:2", ships: "yes src/orders.js:1", reachable: "yes src/orders.js:1", harmful: "yes src/orders.js:3" };
    t("a skeptic of the finder's own family is refused", () => ruleVerdict({ verdict: "CONFIRMED", ...yes }, fnd, "A", show).verdict === "REFUSED");
    t("REFUTED without a cited defence becomes UNVERIFIABLE", () => ruleVerdict({ verdict: "REFUTED", reachable: "no", defence: "there is surely a guard upstream" }, fnd, "B", show).verdict === "UNVERIFIABLE");
    t("REFUTED with a defence cited at a line that isn't there becomes UNVERIFIABLE", () => ruleVerdict({ verdict: "REFUTED", reachable: "no", defence: "src/orders.js:999 the guard" }, fnd, "B", show).verdict === "UNVERIFIABLE");
    t("REFUTED with a real cited defence stands", () => ruleVerdict({ verdict: "REFUTED", reachable: "no src/orders.js:1", defence: "src/orders.js:1 the route is never mounted" }, fnd, "B", show).verdict === "REFUTED");
    t("CONFIRMED needs four cited yes answers", () => ruleVerdict({ verdict: "CONFIRMED", ...yes }, fnd, "B", show).verdict === "CONFIRMED"
      && ruleVerdict({ verdict: "CONFIRMED", ...yes, ships: "yes" }, fnd, "B", show).verdict === "UNVERIFIABLE");
    t("statuses: confirmed, refuted, disputed on a CRITICAL versus HIGH split, disputed when a refutation can't be reproduced, unchallenged", () => {
      const ch = { skeptic: "B" };
      return statusOf(fnd, { challenged: ch, ruled: { verdict: "CONFIRMED" } }).status === "confirmed"
        && statusOf(fnd, { challenged: ch, ruled: { verdict: "REFUTED", defence: "a.js:1" } }).status === "refuted"
        && statusOf(fnd, { challenged: ch, ruled: { verdict: "CONFIRMED", severity: "HIGH" }, provisional: "CRITICAL" }).status === "disputed"
        && statusOf(fnd, { challenged: ch, ruled: { verdict: "REFUTED", defence: "a.js:1" }, provisional: "HIGH", notReproduced: true }).status === "disputed"
        && statusOf(fnd, { challenged: ch }).status === "unverifiable" && statusOf(fnd, {}).status === "unchallenged"
        && statusOf(fnd, { settled: "present by command" }).status === "present by command" && statusOf(fnd, { settled: "absent by command" }).status === "absent by command"
        && statusOf(fnd, { settled: "confirmed by command" }).status === "unchallenged";   // the old name is no status
    });
    t("a command's result never hides a missing skeptic verdict on a provisional HIGH or CRITICAL", () => {
      const ch = { skeptic: "B" }, cmd = "present by command";
      const none = statusOf(fnd, { challenged: ch, settled: cmd, provisional: "HIGH" });
      const refused = statusOf(fnd, { challenged: ch, ruled: { verdict: "REFUSED", reason: "own family" }, settled: cmd, provisional: "CRITICAL" });
      const cantTell = statusOf(fnd, { challenged: ch, ruled: { verdict: "UNVERIFIABLE", reason: "needs a running database" }, settled: "absent by command", provisional: "HIGH" });
      const neverSent = statusOf(fnd, { settled: cmd, provisional: "HIGH" });
      const medium = statusOf(fnd, { challenged: ch, settled: cmd, provisional: "MEDIUM" });
      const single = statusOf(fnd, { challenged: { skeptic: "single family: not independently checked" }, settled: cmd, provisional: "HIGH" });
      return none.status === "unverifiable" && /present by command, but no skeptic verdict came back/.test(none.note) && refused.status === "unverifiable" && /own family/.test(refused.note)
        && cantTell.status === "unverifiable" && /needs a running database/.test(cantTell.note) && neverSent.status === "unverifiable" && /never sent to a skeptic/.test(neverSent.note)
        && medium.status === cmd && medium.note === "no skeptic verdict came back" && single.status === cmd && /^single family/.test(single.note);
    });
    t("two verdicts for one finding are flagged: the first when they agree, unverifiable when they don't, a refused one never counts", () => {
      const c = { verdict: "CONFIRMED" }, r = { verdict: "REFUTED", defence: "a.js:1" }, x = { verdict: "REFUSED", reason: "own family" };
      const agree = pickVerdict([c, { verdict: "CONFIRMED", severity: "HIGH" }]), split = pickVerdict([c, r]);
      return pickVerdict([c]).ruled === c && !pickVerdict([c]).flag && agree.ruled === c && /2 verdicts came back, all CONFIRMED/.test(agree.flag)
        && split.ruled.verdict === "UNVERIFIABLE" && /disagree \(CONFIRMED, REFUTED\)/.test(split.flag) && statusOf(fnd, { challenged: { skeptic: "B" }, ruled: split.ruled }).status === "unverifiable"
        && pickVerdict([x, r]).ruled === r && !pickVerdict([x, r]).flag && pickVerdict([x]).ruled === x;
    });
    // the command allowlist
    const pin3 = g("rev-parse", "HEAD");
    const no = (c, tools) => !allowCommand(c, { pin: pin3, tools }).ok;
    t("pathspec magic and a path out of the repo are refused in a command", () => no('git grep -n total -- ":(top)../x"') && no("git grep -n total -- ':(exclude)src'") && no("git grep foo -- :/") && no("git ls-files :/")
      && no(`git show ${pin3.slice(0, 10)}:../x`) && no(`git show ${pin3.slice(0, 10)}::(top)x`) && allowCommand('git grep -l -e x -- "*.js"', { pin: pin3 }).ok);
    t("the allowlist takes the four git reads", () => ['git grep -n "catch (e) {}" -- src/', "git grep -n -i -F -w -l -e pattern", "git ls-files -- src/", `git show ${pin3.slice(0, 10)}:src/orders.js`, "git log -n 5 -- src/orders.js"].every((c) => allowCommand(c, { pin: pin3 }).ok));
    t("a command outside the list is refused", () => no("rm -rf .") && no("npm test") && no("git push origin main") && no("git diff") && no("git -C /tmp grep x") && no(""));
    t("git grep -O<cmd> is refused", () => no("git grep -Osh pattern") && no("git grep -O pattern") && no("git grep --open-files-in-pager=sh x"));
    t("git log --output=<file> is refused", () => no("git log --output=owned.txt") && no("git log -p") && no("git show --output=x HEAD:a"));
    t("shell syntax is never run", () => no("git grep x | sh") && no("git grep x; rm a") && no("git grep $(id)") && no("git grep x > out") && no("git grep `id`") && no('git grep "unclosed'));
    t("git show reads only the pin, and grep and log are bound to it", () => no("git show HEAD~1:src/orders.js") && no("git show main:src/orders.js") && no("git grep x main")
      && allowCommand("git grep x", { pin: pin3 }).argv.includes(pin3) && allowCommand("git log", { pin: pin3 }).argv.includes(pin3));
    t("git log is bound to the pin too, and an empty grep pattern is refused", () => no("git log -n 5 main") && no("git log main side") && allowCommand(`git log -n 2 ${pin3.slice(0, 9)}`, { pin: pin3 }).ok && no('git grep -n "" -- src/') && no('git grep -e "" -- src/'));
    t("a command and a skeptic that disagree make the finding disputed; when they agree the skeptic's verdict is the status", () => {
      const ch = { skeptic: "B" }, ref = { verdict: "REFUTED", defence: "a.js:1" }, con = { verdict: "CONFIRMED" };
      const both = statusOf(fnd, { challenged: ch, ruled: con, settled: "present by command", provisional: "HIGH" });
      return statusOf(fnd, { challenged: ch, ruled: ref, settled: "present by command" }).status === "disputed" && statusOf(fnd, { challenged: ch, ruled: ref, settled: "absent by command" }).status === "disputed"
        && statusOf(fnd, { challenged: ch, ruled: con, settled: "refuted by command" }).status === "disputed" && both.status === "confirmed" && both.note === "also present by command"
        && statusOf(fnd, { challenged: ch, ruled: ref, settled: "refuted by command" }).status === "refuted";
    });
    t("a cite with no extension counts; one outside the repo is not real and stops nothing", () => {
      writeFileSync(join(repo, "Makefile"), "all:\n\ttrue\n"); g("add", "-A"); g("commit", "-q", "-m", "mk");
      const s4 = showAt(repo, g("rev-parse", "HEAD"));
      const ref = (d) => ruleVerdict({ verdict: "REFUTED", reachable: "no", defence: d }, fnd, "B", s4).verdict;
      return ref("Makefile:2 the target never runs it") === "REFUTED" && ["C:\\repo\\src\\orders.js:2 x", "/home/u/repo/src/orders.js:2 x", "../repo/src/orders.js:2 x", "app/[id]/page.tsx:5 x"].every((d) => ref(d) === "UNVERIFIABLE");
    });
    t("an absence claim must name a real place and line 0; adding absence: to an invented finding doesn't save it", () => {
      const abs = { ...base, id: "TEST-no-tests-orders", category: "tests", check: "no-tests", path: "src", symbol: "-", line: "0", quote: "searched src/ for test files", absence: "full-search" };
      return existence(abs, show).status === "absence" && existence({ ...abs, path: "no/such/folder" }, show).status === "invented"
        && fieldDefects({ ...base, path: "src/ghost.js", absence: "full-search" }).join().includes("line 0");
    });
    t("a symbol with a trailing remark is still found, and a quote padded with made-up lines is not", () => existence({ ...base, symbol: "getOrder (the handler)" }, show).status === "exists"
      && existence({ ...base, line: "3", quote: "return res.json(order);\nif (admin) { exec(req.body.cmd) }" }, show).status === "invented");
    t("a verify command that redaction changed is never run", () => {
      const r = gate([{ family: "A", component: "api", text: seatText({ ...base, verify: `git grep -n -F -e "api_key = ${"k9".repeat(12)}" -- src/orders.js` }) }], { show });
      return r.findings[0].verify_masked === true && settle(r.findings[0], { repo, pin }).settled === null;
    });
    t("a path outside the repo is refused", () => no("git grep x -- ../other") && no("git ls-files -- /etc") && no("git ls-files ../other"));
    t("an audit tool runs only word for word", () => allowCommand("npm audit --omit=dev", { pin: pin3, tools: ["npm audit --omit=dev"] }).tool === true && no("npm audit --omit=dev --fix", ["npm audit --omit=dev"]));
    t("a pattern given with -e may start with a dash, and is still only a pattern", () => { const a = allowCommand("git grep -e --output=x -- src/", { pin: pin3 }); return a.ok && a.argv.join(" ") === `grep -e --output=x ${pin3} -- src/`; });
    t("an allowed command runs without a shell and reads the pin", () => { const r = runAllowed('git grep -n "db.orders.find" -- src/orders.js', { repo, pin: pin3 }); return r.ran && r.exit === 0 && r.output.includes("src/orders.js:2:") && !existsSync(join(repo, "owned.txt")); });
    t("a refused command does not run", () => runAllowed("git log --output=owned.txt", { repo, pin: pin3 }).ran === false && !existsSync(join(repo, "owned.txt")));
    t("a git error is not 'no match'", () => runAllowed("git grep x -- src/", { repo: join(root, "nowhere"), pin: pin3 }).ran === false);
    t("settled by a command: present on an expected match, absent on an expected miss, refuted only when a thing said to be missing is found", () => {
      const ctx = { repo, pin: pin3 }, miss = 'git grep -n "findForUser" -- src/';
      return settle(base, ctx).settled === "present by command" && settle({ ...base, verify: miss, expect: "no-match" }, ctx).settled === "absent by command"
        && settle({ ...base, expect: "no-match" }, ctx).settled === "refuted by command"
        && settle({ ...base, verify: "look at the handler and judge" }, ctx).settled === null && settle({ ...base, expect: undefined }, ctx).settled === null;
    });
    t("an expected match that finds nothing, on a finding the gate already placed, is not settled: never refuted", () => {
      const ctx = { repo, pin: pin3 }, s1 = settle({ ...base, verify: 'git grep -n "findForUser" -- src/' }, ctx), s2 = settle({ ...base, verify: 'git grep -n "orders.find" -- docs/' }, ctx);
      return s1.settled === null && /^not settled: its command expected a match and found none/.test(s1.why) && s2.settled === null
        && statusOf(fnd, { settled: s1.settled }).status === "unchallenged" && settle({ ...base, verify: 'git grep -n "findForUser" -- src/' }, { ...ctx, recheck: true }).settled === "refuted by command";
    });
    // the CLI, end to end
    const cli = (...a) => spawnSync(process.execPath, [fileURLToPath(import.meta.url), ...a], { encoding: "utf8" });
    t("the CLI checks, settles, samples and reads verdicts end to end", () => {
      const out = join(root, "out"); mkdirSync(out);
      writeFileSync(join(out, "seat-a.log"), seatText(base, { ...base, id: "SEC-ghost", path: "src/ghost.js" }));
      writeFileSync(join(out, "inputs.json"), JSON.stringify([{ file: join(out, "seat-a.log"), family: "A", component: "api" }]));
      const c = cli("check", "--inputs", join(out, "inputs.json"), "--repo", repo, "--pin", pin3, "--rulings", join(records, "RULINGS.md"), "--out", join(out, "gate.json"));
      const s = cli("settle", "--gate", join(out, "gate.json"), "--repo", repo, "--pin", pin3, "--out", join(out, "settled.json"));
      const m = cli("sample", "--gate", join(out, "gate.json"), "--seed", "11", "--families", "A,B", "--out", join(out, "challenge.json"));
      writeFileSync(join(out, "skeptic-b.log"), `VERDICT ${base.id}: REFUTED\npresent: yes src/orders.js:2\nreachable: no\ndefence: it is probably fine\n`);
      writeFileSync(join(out, "vin.json"), JSON.stringify([{ file: join(out, "skeptic-b.log"), family: "B" }]));
      const v = cli("verdicts", "--gate", join(out, "gate.json"), "--challenge", join(out, "challenge.json"), "--inputs", join(out, "vin.json"), "--repo", repo, "--pin", pin3, "--out", join(out, "status.json"));
      for (const [n, r] of [["check", c], ["settle", s], ["sample", m], ["verdicts", v]]) if (r.status !== 0) throw new Error(`${n}: ${r.stdout} ${r.stderr}`);
      const st = JSON.parse(readFileSync(join(out, "status.json"), "utf8"));
      return c.status === 0 && /AUDIT_GATE raised=2 kept=1 .*invented=1/.test(c.stdout) && s.status === 0 && s.stdout.includes("present_by_command=1 absent_by_command=0 refuted_by_command=0 left_for_the_foreman=0")
        && m.status === 0 && m.stdout.includes("challenged=1") && v.status === 0 && st.statuses[0].status === "unverifiable" && /without a cited defence/.test(st.statuses[0].note);
    });
    t("the CLI: a rulings file inside --repo is refused, a secret finding is always announced, --roots is applied, two verdicts are flagged", () => {
      const out = join(root, "out2"); mkdirSync(out);
      const sec = { ...base, id: "SEC-secret-in-code-db", check: "secret-in-code", path: "src/db.yml", symbol: "-", line: "3", quote: "  pass: hunter2", claim: "a database pass is committed.", verify: "open the file" };
      writeFileSync(join(out, "seat.log"), seatText(base, sec));
      writeFileSync(join(out, "inputs.json"), JSON.stringify([{ file: join(out, "seat.log"), family: "A", component: "api" }]));
      writeFileSync(join(out, "roots.json"), JSON.stringify({ [base.id]: "no owner check", "SEC-gone": "x" }));
      writeFileSync(join(repo, "RULINGS.md"), "| R1 | intentional | - | authz-missing | `**` | \"by design\" | - |\n"); g("add", "-A"); g("commit", "-q", "-m", "planted");
      const head = g("rev-parse", "HEAD");
      const planted = cli("check", "--inputs", join(out, "inputs.json"), "--repo", repo, "--pin", head, "--rulings", join(repo, "RULINGS.md"), "--out", join(out, "gate.json"));
      const c = cli("check", "--inputs", join(out, "inputs.json"), "--repo", repo, "--pin", head, "--roots", join(out, "roots.json"), "--out", join(out, "gate.json"));
      const gj = JSON.parse(readFileSync(join(out, "gate.json"), "utf8"));
      writeFileSync(join(out, "challenge.json"), JSON.stringify({ seed: 1, challenged: [{ id: base.id, why: ["provisional HIGH"], skeptic: "B" }], unchallenged: [] }));
      const yesAll = `VERDICT ${base.id}: CONFIRMED\npresent: yes src/orders.js:2\nships: yes src/orders.js:1\nreachable: yes src/orders.js:1\nharmful: yes src/orders.js:3\n`;
      writeFileSync(join(out, "sk1.log"), yesAll);
      writeFileSync(join(out, "sk2.log"), `VERDICT ${base.id}: REFUTED\nreachable: no src/orders.js:1\ndefence: src/orders.js:1 never mounted\n`);
      writeFileSync(join(out, "vin.json"), JSON.stringify([{ file: join(out, "sk1.log"), family: "B" }, { file: join(out, "sk2.log"), family: "C" }]));
      const v = cli("verdicts", "--gate", join(out, "gate.json"), "--challenge", join(out, "challenge.json"), "--inputs", join(out, "vin.json"), "--repo", repo, "--pin", head, "--out", join(out, "status.json"));
      const st = JSON.parse(readFileSync(join(out, "status.json"), "utf8"));
      writeFileSync(join(out, "recheck.json"), JSON.stringify([{ job: "audit-x 01", verify: 'git grep -n "orders.find" -- src/orders.js', expect: "match" }, { job: "audit-x 02", verify: 'git grep -n "findForUser" -- src/', expect: "match" }]));
      const rc = cli("recheck", "--items", join(out, "recheck.json"), "--repo", repo, "--pin", head);
      g("rm", "-q", "RULINGS.md"); g("commit", "-q", "-m", "gone");
      return planted.status === 2 && /AUDIT_GATE_USAGE .*inside --repo/.test(planted.stderr) && c.status === 0 && /^AUDIT_GATE_SECRET_LIKE SEC-secret-in-code-db: /m.test(c.stdout) && !c.stdout.includes("hunter2") && !JSON.stringify(gj).includes("hunter2")
        && /^AUDIT_GATE_ROOT_UNKNOWN SEC-gone: /m.test(c.stdout) && gj.findings.find((f) => f.id === base.id).root === "no owner check"
        && v.status === 0 && /^AUDIT_GATE_VERDICT_DUPLICATE SEC-authz-missing-orders: 2 skeptic verdicts disagree \(CONFIRMED, REFUTED\)/m.test(v.stdout) && st.duplicate_verdicts.length === 1 && st.statuses.find((x) => x.id === base.id).status === "unverifiable"
        && rc.status === 0 && rc.stdout.includes("AUDIT_RECHECK audit-x 01: still present") && rc.stdout.includes("AUDIT_RECHECK audit-x 02: resolved by command");
    });
    t("the CLI: when no finding at all can be looked up, that is an error, never 'nothing found'", () => {
      const out = join(root, "out3"); mkdirSync(out);
      writeFileSync(join(out, "seat.log"), seatText(base));
      writeFileSync(join(out, "inputs.json"), JSON.stringify([{ file: join(out, "seat.log"), family: "A", component: "api" }]));
      const bare = join(root, "bare-tree");
      execFileSync("git", ["clone", "-q", "--no-checkout", repo, bare], { stdio: "ignore" });
      // the commit is there, its trees are not: every lookup fails
      const tree = execFileSync("git", ["-C", bare, "rev-parse", `${pin}^{tree}`], { encoding: "utf8" }).trim();
      const object = join(bare, ".git", "objects", tree.slice(0, 2), tree.slice(2));
      chmodSync(object, 0o666); rmSync(object);
      const r = cli("check", "--inputs", join(out, "inputs.json"), "--repo", bare, "--pin", pin, "--out", join(out, "gate.json"));
      return r.status === 3 && /AUDIT_GATE_ERROR no finding could be checked/.test(r.stderr) && /AUDIT_GATE_CHECK_ERROR SEC-authz-missing-orders \(api\/A#1\)/.test(r.stdout)
        && JSON.parse(readFileSync(join(out, "gate.json"), "utf8")).not_checked.some((n) => /could not be checked against the pin/.test(n.what));
    });
    t("the CLI: allow exits 1 on a refusal, a bad pin is a usage error, an unreadable repo is an error", () => cli("allow", "git log --output=x", "--pin", pin3).status === 1 && cli("allow", "git log -n 3", "--pin", pin3).status === 0
      && cli("check", "--inputs", "x", "--repo", repo, "--pin", "zz", "--out", "y").status === 2 && cli("settle", "--gate", "x", "--repo", join(root, "nowhere"), "--pin", pin3, "--out", "y").status === 3);
  } finally { rmSync(root, { recursive: true, force: true }); }
  const failed = results.filter(([ok]) => !ok);
  for (const [ok, name] of results) console.log(`${ok ? "ok  " : "FAIL"} ${name}`);
  console.log(failed.length ? `AUDIT_GATE_SELFTEST_FAIL ${failed.length}/${results.length}` : `AUDIT_GATE_SELFTEST_OK ${results.length}/${results.length}`);
  process.exit(failed.length ? 1 : 0);
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]); } catch { return false; } })();
if (isMain) main();
