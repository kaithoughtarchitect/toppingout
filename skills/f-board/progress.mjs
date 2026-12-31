#!/usr/bin/env node
/**
 * progress.mjs: how far along one job is, as "share of steps done", worked out from evidence on disk.
 * The session never estimates this number: it runs this script when a step lands and quotes the line.
 *
 *   node progress.mjs J<N> --root <records repo> [--target <repo>] [--profile <repo profile>] [--json] [--write <dir>]
 *   node progress.mjs --self-test
 *
 * It prints one line for the status block:
 *   where: J122, board 17 · build: task 5 of 8 (+1 repair) · 47% as of 14:02 (verified 4, recorded 2)
 * and under it what comes next, with the skill or the part of the method that does it, and what was passed over:
 *   next: the lens inspection, with /f-inspect · passed over, no paper: the scoping
 * --json prints the whole result instead; the Superintendent bot's guard reads its steps, by their names, before a merge. --write <dir> also writes <dir>/progress.js
 * (`window.TOPPING_PROGRESS = {...}`: head, time, steps), which the local board.html loads by a script tag.
 *
 * How it counts (METHOD.md §7, "The progress bar"):
 * - The job file is found by its J-number in foreman/jobs/, then foreman/completed-jobs/**. Its records are every
 *   file named JOB-<N>-* under work-sessions/ (a job spans day folders).
 * - The step list is built for this job: QUICK has no lens inspection, a repo whose profile says
 *   "PR review bot: none" has no Greptile step, a master builder has no gate 2 review and has base-vs-head instead.
 *   A decision job has no bar.
 * - Five bands (setup 10, plan 15, build 45, checks 20, close 10), each shared equally between its steps.
 *   Done steps are summed; nothing is inferred from position.
 * - Build counts the plan's tasks, frozen the first time gate 1 is seen done (scratch/progress/J<N>.json in the
 *   records repo, git-ignored). A task counts when its commit is in the job file's task row, is a real commit,
 *   differs from every other task's and from the base, sits on the branch's own line inside <base>..<branch>
 *   (`git merge-base --is-ancestor`, after the merge against the merge commit), changes something, and, for a
 *   foreman and builder crew, its work order's review file exists. Other commits on the branch show as repairs.
 * - Two grades. Verified: what the session can't write (git ancestry, the PR and CI as `gh` reports them, a
 *   dispatcher's receipt). Recorded: files the session writes (reviews, the ledger, the job file).
 * - The checks band binds to the head it checked. The ledger, base-vs-head, Greptile and CI are stale (not counted)
 *   when the head has moved since. Gate 2 and the two inspections are stale when the head has moved and no later
 *   review record reads the new head (METHOD.md §8 step 5: nobody signs off their own repair).
 *   A merge that only brings main into the branch is not the job's own commit: those checks stand, CI must be at the head.
 * - Where the profile names a framework check (`/deep`), the ledger counts once it has that check's row.
 * - A failed gate, a red CI, a FAIL ledger row or a closed PR is `failed`; a halt on the board is `stopped`.
 * - `gh` is optional: without it, or offline, the PR and CI steps are `unchecked` (never counted, never a crash).
 *   TOPPING_PROGRESS_NO_GH=1 turns it off. A PR is read only when its branch is the job's branch.
 * - Merged means the merge commit (the host's, else the job file's) is on main and is newer than the base.
 * - Archived (foreman/completed-jobs/), no end-game lock open for it, and the board showing it closed: 100.
 *
 * Exit codes: 0 ok · 1 no job file with that J-number · 2 bad usage · 3 error.
 */
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const SELF = fileURLToPath(import.meta.url);
export const BANDS = [["setup", 10], ["plan", 15], ["build", 45], ["checks", 20], ["close", 10]];
const ENDGAME_STEPS = ["dev-report", "next-ticket-decision", "ground-investigation", "board", "handover"];
/** Each step as something to do, with what does it: the skill to load, or the part of the method to read. */
const DO = {
  "job-file": ["the job file", "METHOD.md §4"], branch: ["the worktree and its branch", "METHOD.md §4"], t0: ["work order 1 and its baseline", "METHOD.md §4"],
  scoping: ["the scoping", "METHOD.md §6"], plan: ["the plan", "METHOD.md §5"], "gate-1": ["the plan check", "/f-plancheck"], tasks: ["the plan's tasks", "METHOD.md §7"],
  "gate-2": ["the gate 2 review", "METHOD.md §8"], "base-vs-head": ["base-vs-head", "METHOD.md §8"], lens: ["the lens inspection", "/f-inspect"],
  independent: ["the independent inspection", "/pack-review, then /adjudicate"], "fix-review": ["the review of the last repairs", "METHOD.md §8"], ledger: ["the acceptance ledger", "METHOD.md §10"],
  pr: ["the pull request", "METHOD.md §10"], greptile: ["the Greptile rounds", "/f-greploop"], ci: ["CI green at the head", "METHOD.md §10"], merged: ["the merge", "METHOD.md §10"],
  archived: ["the sign-off", "/f-signoff"], "endgame-dev-report": ["the dev report", "/f-signoff"], "endgame-next-ticket-decision": ["the next ticket", "/f-signoff"],
  "endgame-ground-investigation": ["the research for the next job", "/f-signoff"], "endgame-board": ["the job's close on the board", "/f-board"], "endgame-handover": ["the handover and the opener", "/f-signoff"],
};
const SHA = /(?<![0-9a-z])[0-9a-f]{7,40}(?![0-9a-z])/gi;
const FRAMEWORK = /^\|\s*Framework check\s*\|(?![\s`*]*(?:none\b|<))(?:[^|\n]*?[\s`(*])?(\/[a-z][\w:-]*)/im;

class Usage extends Error {}
class NotFound extends Error {}

// ---------------------------------------------------------------- small helpers

const read = (p) => readFileSync(p, "utf8");
const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const blank = (v) => !v || /^<[^>]*>/.test(v.trim()) || /^[`*\s]*$/.test(v);
/** A path as a header field gives it: code ticks and a trailing "(note)" dropped, spaces inside the path kept. */
const pathOf = (v) => (blank(v) ? "" : v.replace(/`/g, "").replace(/\s+\(.*$/, "").trim().replace(/^\/([a-z])(?=\/)/i, (m, d) => (process.platform === "win32" ? `${d}:` : m)));   // /c/app, as Git Bash writes it
const firstSha = (v) => ((v || "").match(SHA) || [])[0] || null;
const shas = (text) => (text || "").match(SHA) || [];
/** Does a short or long sha name the same commit as `head`? */
export function same(a, head) {
  if (!a || !head) return false;
  const x = a.toLowerCase(), h = head.toLowerCase();
  return x.length >= 7 && (h.startsWith(x) || x.startsWith(h));
}

/** The value of a `**Label:** value` header field, up to the next ` · **` on the same line. "" when absent. */
export function field(text, label) {
  const m = new RegExp(`\\*\\*${reEsc(label)}:\\*\\*[ \\t]*([^\\n]*)`, "i").exec(text);
  return m ? m[1].split(/\s+·\s+\*\*/)[0].trim() : "";
}

/** A `## heading` section's text, from its heading to the next `## ` heading. "" when absent. */
function section(text, headingRe) {
  const lines = text.split(/\r?\n/);
  const at = lines.findIndex((l) => /^##\s/.test(l) && headingRe.test(l));
  if (at < 0) return "";
  let end = lines.findIndex((l, i) => i > at && /^##\s/.test(l));
  if (end < 0) end = lines.length;
  return lines.slice(at + 1, end).join("\n");
}

/** Every markdown table in `text`, as [{head: [cells], rows: [[cells]]}]. */
function tables(text) {
  const out = [];
  let cur = null;
  for (const raw of text.split(/\r?\n/)) {
    const l = raw.trim();
    if (!l.startsWith("|")) { cur = null; continue; }
    const cells = l.replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
    if (!cur) { cur = { head: cells, rows: [] }; out.push(cur); continue; }
    if (cells.every((c) => /^:?-{2,}:?$/.test(c) || c === "")) continue;
    cur.rows.push(cells);
  }
  return out;
}
const col = (t, re) => t.head.findIndex((h) => re.test(h.replace(/[*`]/g, "")));

/** The one-line result marker a gate or adjudication carries: `result: pass | fail · head: <sha>`.
 *  An unfilled template line (`result: <pass | fail>`) is no result. */
export function resultLine(text) {
  const m = /^[ \t>*-]*result:[ \t*`]*(pass|fail)\b([^\n]*)/im.exec(text || "");
  if (!m) return null;
  const h = /head:[ \t*`]*([0-9a-f]{7,40})(?![0-9a-z])/i.exec(m[2]);
  return { result: m[1].toLowerCase(), head: h ? h[1] : null };
}

function git(repo, ...args) {
  try {
    const out = execFileSync("git", ["-C", repo, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 30000 });
    return { ok: true, out: out.trim(), status: 0 };
  } catch (e) {
    return { ok: false, out: "", said: String(e.stdout || "").trim(), status: typeof e.status === "number" ? e.status : null };
  }
}
/** true / false, or null when git could not answer (a missing commit, no repo). */
function isAncestor(repo, a, b) {
  const r = git(repo, "merge-base", "--is-ancestor", a, b);
  return r.ok ? true : r.status === 1 ? false : null;
}
const revParse = (repo, ref) => { const r = git(repo, "rev-parse", "--verify", "--quiet", `${ref}^{commit}`); return r.ok && r.out ? r.out : null; };

/** The files a merge changed by itself: where it differs from git's own merge of its two parents. A git before 2.38 can't
 *  make that one: there, the files with lines that neither parent has. null when git couldn't answer. */
function byHand(repo, merge, mine, theirs, ask = git) {
  const auto = ask(repo, "merge-tree", "--write-tree", mine, theirs);   // 1: it has conflicts, and the tree still comes first
  if (auto.status === 0 || auto.status === 1) { const d = git(repo, "diff", "--name-only", (auto.out || auto.said).split("\n")[0], merge); return d.ok ? d.out.split("\n").filter(Boolean) : null; }
  const d = git(repo, "diff-tree", "--cc", "--no-commit-id", merge);
  return d.ok ? [...d.out.matchAll(/^diff --cc (.+)$/gm)].map((m) => m[1]) : null;
}

/** `gh` as a function: {ok, out, err}, or null when gh is missing, switched off or could not run. */
function defaultGh(args, cwd) {
  if (process.env.TOPPING_PROGRESS_NO_GH) return null;
  try {
    const out = execFileSync("gh", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 20000 });
    return { ok: true, out, err: "" };
  } catch (e) {
    if (e.code === "ENOENT" || e.status == null) return null;   // not installed, or killed at the timeout
    return { ok: false, out: String(e.stdout || ""), err: String(e.stderr || "") };
  }
}

function walk(dir, depth, out = []) {
  let names;
  try { names = readdirSync(dir, { withFileTypes: true }); } catch { return out; }
  for (const d of names) {
    const p = join(dir, d.name);
    if (d.isDirectory()) { if (depth > 0 && d.name !== ".git" && d.name !== "node_modules") walk(p, depth - 1, out); }
    else out.push(p);
  }
  return out;
}

// ---------------------------------------------------------------- the job file

/** Pure. The header and task rows of a job file. */
export function parseJob(text) {
  const num = /\*\*J-number:\*\*[\s`]*J(\d+)/i.exec(text) || /\*\*Run:\*\*[\s`]*J(\d+)/i.exec(text) || /^#\s*J(\d+)\b/m.exec(text);
  const size = field(text, "Size"), crew = field(text, "Crew"), insp = field(text, "Inspections");
  const board = field(text, "Board").split(/\s/)[0].split("/").pop();   // some write it with its project: demo/05
  const pr = /#(\d+)/.exec(field(text, "PR"));
  const p4 = tables(section(text, /Phase 4/i))[0];
  const tasks = [];
  if (p4) {
    const iw = col(p4, /^work order/i), ic = col(p4, /^commit/i), ir = col(p4, /^review/i), is = col(p4, /^status/i);
    for (const r of p4.rows) {
      if (blank(r[0])) continue;
      const real = r.some((c, i) => i !== 0 && i !== iw && i !== is && !blank(c));
      tasks.push({ id: r[0].replace(/[*`]/g, ""), workOrder: iw >= 0 ? r[iw] || "" : "", commit: ic >= 0 ? firstSha(r[ic]) : null,
        review: ir >= 0 ? r[ir] || "" : "", real });
    }
  }
  const p0 = tables(section(text, /Phase Status/i))[0];
  const phase0 = p0 ? p0.rows.find((r) => /^0\b/.test(r[0])) : null;
  const p6 = tables(section(text, /Phase 6/i))[0];
  const bvhRow = p6 ? p6.rows.find((r) => /^base-vs-head/i.test(r[0])) : null;
  const p7 = section(text, /Phase 7/i);
  const bvh = /red[-_ ]at[-_ ]head[-_ ]only[ \t*`=:]*(\d+)(?:[ \t*`,]*at[ \t*`]*([0-9a-f]{7,40}))?/gi;   // "red-at-head-only 0 at <sha>", also with = or :
  return {
    n: num ? Number(num[1]) : null,
    board: blank(board) ? "" : board.replace(/[^0-9A-Za-z.-]/g, ""),
    project: blank(field(text, "Project")) ? "" : field(text, "Project").split(/\s/)[0],
    kind: /decision/i.test(field(text, "Kind")) ? "decision" : "build",
    size: /^master builder/i.test(size) ? "MASTER BUILDER" : /^quick/i.test(size) ? "QUICK" : /^full/i.test(size) ? "FULL" : "STANDARD",
    master: /^master builder/i.test(size) || /^master builder/i.test(crew),
    // A QUICK job whose final diff touched a risky path runs the lens inspection after all, and its header then says `lens inspection: run` (METHOD.md, "QUICK size").
    lensSkipped: /lens inspection:\s*SKIP/i.test(insp) || (/^quick/i.test(size) && !/lens inspection:\s*run/i.test(insp)),
    quickAt: (/QUICK check:[ \t*`]*no risky path\b[^<·|]*?\bat[ \t`]+([0-9a-f]{7,40})\b/i.exec(insp) || [])[1] || null,   // the code its paths were checked at
    target: pathOf(field(text, "Target repo")), worktree: pathOf(field(text, "Worktree")),
    branch: blank(field(text, "Branch")) ? "" : field(text, "Branch").replace(/`/g, "").split(/\s/)[0],
    base: blank(field(text, "Base")) ? null : firstSha(field(text, "Base")),
    finalHead: blank(field(text, "Final head")) ? null : firstSha(field(text, "Final head")),
    reviewedHead: blank(field(text, "Reviewed head")) ? null : firstSha(field(text, "Reviewed head")),
    merge: blank(field(text, "Merge")) ? null : firstSha(field(text, "Merge")),
    merges: blank(field(text, "Merge")) ? [] : shas(field(text, "Merge")),   // a repair's after the job's own
    pr: pr ? Number(pr[1]) : null,
    plan: blank(field(text, "Plan")) ? "" : field(text, "Plan").replace(/`/g, "").split(/\s+\(/)[0].trim(),
    tasks,
    t0Ticked: !!phase0 && phase0.some((c) => c.includes("✅")),
    bvh: [bvhRow ? bvhRow.join(" | ") : "", p7].flatMap((t) => [...t.matchAll(bvh)]),
  };
}

/** The job file for J<n>: foreman/jobs/ first, then foreman/completed-jobs/**. */
export function findJob(root, n) {
  const places = [[join(root, "foreman", "jobs"), 0, false], [join(root, "foreman", "completed-jobs"), 4, true]];
  for (const [dir, depth, archived] of places) {
    for (const p of walk(dir, depth).filter((f) => f.endsWith(".md")).sort()) {
      let text;
      try { text = read(p); } catch { continue; }
      if (parseJob(text).n === n) return { path: p, archived, text };
    }
  }
  return null;
}

/** Every end-game lock in foreman/: [{file, job, done: {step: bool}}]. A lock that can't be read counts as open. */
function locks(root) {
  const dir = join(root, "foreman");
  let names = [];
  try { names = readdirSync(dir); } catch { return []; }
  return names.filter((f) => /^ENDGAME-PENDING(?:-.+)?\.md$/.test(f)).map((f) => {
    let text = "";
    try { text = read(join(dir, f)); } catch { /* unreadable: open, nothing ticked */ }
    const done = {};
    for (const l of text.split(/\r?\n/)) { const m = /^- \[( |x)\] ([a-z-]+)/.exec(l); if (m) done[m[2]] = m[1] === "x"; }
    return { file: f, job: ((/^job: (.*?)\s*$/m.exec(text) || [])[1] || "").trim(), done };
  });
}
const idNorm = (s) => String(s).toLowerCase().replace(/^0+(?=.)/, "");
/** Is this lock this job's? Its `job:` is the board number (`open --job <NN>`), or the J-number written as J<N>. */
function lockIsFor(lock, job) {
  if (!lock.job) return true;   // an unreadable lock is never read as "not ours"
  if (/^j\d+$/i.test(lock.job)) return Number(lock.job.slice(1)) === job.n;
  return job.board ? idNorm(lock.job) === idNorm(job.board) : idNorm(lock.job) === String(job.n);
}

/** The repo profile's rows this script reads. Missing profile, or several and none for this job's product: Greptile applies
 *  unless each says none, origin/main is tried. */
function readProfile(root, given, job) {
  let files = [];
  if (given) files = [resolve(given)];
  else for (const d of [join(root, "foreman"), root]) {
    try { files.push(...readdirSync(d).filter((f) => /^REPO-PROFILE.*\.md$/i.test(f)).sort().map((f) => join(d, f))); } catch { /* none here */ }
  }
  const texts = files.map((f) => { try { return { f, t: read(f) }; } catch { return null; } }).filter(Boolean);
  const row = (t, name) => { const m = new RegExp(`^\\|\\s*${reEsc(name)}\\s*\\|([^\\n]*)`, "im").exec(t); return m ? m[1] : ""; };
  const hasBot = (x) => !/^[\s`*]*none\b/i.test(row(x.t, "PR review bot"));
  // the skill in the "Framework check" row; null for "none", and for the template's own text
  const framework = (x) => (FRAMEWORK.exec(x.t) || [])[1] || null;
  // the same folder can be written C:\app, c:/app and /c/app; and c:/app is neither c:/app-two nor c:/app/api
  const plain = (s) => s.trim().replace(/\\/g, "/").replace(/^\/([a-z])(?=\/)/i, "$1:").replace(/\/\.(?=\/|$)/g, "").replace(/\/+$/, "").toLowerCase();
  const its = plain(job.target || ""), first = (cell) => plain((/`([^`]+)`/.exec(cell) || /([^,(|]+)/.exec(cell) || ["", ""])[1]);
  // The product's own profile has it in its "Target repo" row. One that only mentions it is a guess: good for the name of
  // main, and never a reason to leave Greptile out.
  const own = its && texts.find((x) => first(row(x.t, "Target repo")) === its);
  const mine = own || (its && texts.find((x) => [...x.t.matchAll(/`([^`\n]+)`/g)].some((m) => plain(m[1]) === its))) || (texts.length === 1 ? texts[0] : null);
  const any = texts.map(framework).find(Boolean) || null;   // as with Greptile: a guess is never a reason to leave the check out
  if (!mine) return { file: null, bot: !texts.length || texts.some(hasBot), framework: any, remote: null, main: null };
  const tr = row(mine.t, "Target repo");
  return {
    file: mine.f,
    bot: own ? hasBot(own) : texts.some(hasBot),
    framework: own ? framework(own) : any,
    remote: (/remote\s+`([^`<]+)`/.exec(tr) || [])[1] || null,
    main: (/main branch\s+`([^`<]+)`/.exec(tr) || [])[1] || null,
  };
}

/** The board's record of this job: {state, halted} from foreman/projects/<slug>/BOARD.json, or null. */
function boardJob(root, job) {
  const dir = join(root, "foreman", "projects");
  let slugs = [];
  try { slugs = readdirSync(dir); } catch { return null; }
  if (job.project && slugs.includes(job.project)) slugs = [job.project, ...slugs.filter((s) => s !== job.project)];
  for (const s of slugs) {
    let b;
    try { b = JSON.parse(read(join(dir, s, "BOARD.json"))); } catch { continue; }
    const hit = (b.jobs || []).find((j) => j && j.run === `J${job.n}`);
    if (!hit) continue;
    const halt = (hit.notes || []).filter((x) => typeof x === "string" && x.startsWith(`HALTED in J${job.n}:`)).pop();
    return { state: hit.state, halted: halt && hit.state !== "in-progress" && hit.state !== "merged" ? halt.slice(`HALTED in J${job.n}:`.length).trim() : null };
  }
  return null;
}

// ---------------------------------------------------------------- the job's records

function records(root, job) {
  const prefix = new RegExp(`^JOB-0*${job.n}-(.*)$`, "i");
  const all = walk(join(root, "work-sessions"), 6);
  const arts = [];
  for (const p of all) {
    const m = prefix.exec(basename(p));
    if (m) { try { arts.push({ path: p, rest: m[1], mtime: statSync(p).mtimeMs }); } catch { /* a dangling link: not a record */ } }
  }
  const days = [...new Set(arts.map((a) => dirname(a.path)))];
  // an older, unprefixed name (PLAN.md, GATE2-REVIEW.md) in one of this job's day folders, whose heading names this job
  const legacy = (re) => days.flatMap((d) => { try { return readdirSync(d).filter((f) => re.test(f) && !/^JOB-\d/i.test(f)).map((f) => join(d, f)); } catch { return []; } })
    .filter((p) => { try { return new RegExp(`\\bJ0*${job.n}\\b`).test(read(p).slice(0, 400)); } catch { return false; } })
    .map((p) => ({ path: p, rest: basename(p), mtime: statSync(p).mtimeMs }));
  const latest = (list) => list.sort((a, b) => b.mtime - a.mtime)[0] || null;
  return {
    arts, days,
    all: (re) => arts.filter((a) => re.test(a.rest)),
    one: (re, legacyRe) => latest(arts.filter((a) => re.test(a.rest))) || (legacyRe ? latest(legacy(legacyRe)) : null),
    legacy,
  };
}

/** A fix review's number: FIX-REVIEW-<k>. */
const fixNo = (a) => Number((/^FIX-REVIEW-0*(\d+)/i.exec(a.rest) || [])[1] || 0);

/** Which round an adjudication file records: lens, independent, or greptile with its round number. */
function adjudicationKind(a, text) {
  const name = a.rest.toUpperCase();
  const g = /GREPTILE-?(\d+)?/.exec(name);
  if (g) return { kind: "greptile", round: Number(g[1] || 1) };
  if (/LENS/.test(name)) return { kind: "lens" };
  if (/XREVIEW|INDEPENDENT/.test(name)) return { kind: "independent" };
  const heading = (text.split(/\r?\n/).find((l) => l.startsWith("#")) || "");
  if (heading.includes("|")) return { kind: null };   // the template's unfilled heading names all three
  const gr = /Greptile round\s*(\d+)/i.exec(heading);
  if (gr) return { kind: "greptile", round: Number(gr[1]) };
  if (/lens inspection/i.test(heading)) return { kind: "lens" };
  if (/independent inspection/i.test(heading)) return { kind: "independent" };
  return { kind: null };
}

const VERDICT = "PASS|FAIL|UNTESTED|INCONCLUSIVE|PENDING|PARTIAL", BARE = new RegExp(`^(?:${VERDICT}|not touched|owed)$`, "i");
const SLASH = new RegExp(`\\s*/\\s*(?=(?:${VERDICT}|not touched|owed)\\b)`, "i"), OTHER = new RegExp(`\\s*(?:[.,;+&]|\\band\\b|\\bbut\\b)\\s*(?=(?:${VERDICT})\\b)`);
/** The verdicts in a Result cell: "PASS (3/3) / FAIL (0/4)" has two. None while it is blank or still the template's own choice:
 *  any mix of bare words where the row has to be filled (its last one can have a note), exactly this one in a page check. */
function verdicts(cell, must) {
  const all = cell.replace(/[*`]/g, "").trim().split(SLASH).filter(Boolean);
  const words = all.map((x, k) => (k + 1 === all.length ? x.replace(/\s*\(.*$/, "") : x).toLowerCase());
  const choice = must ? new Set(words).size > 1 && words.every((x) => BARE.test(x)) : all.join("/").toLowerCase() === "pass/fail/owed";
  return choice ? [] : all.flatMap((x) => x.split(OTHER));
}

/** The acceptance ledger's state: {head, failed, open, pending, framework} from its "Final reviewed head" line and Result cells;
 *  framework: whether it has that check's row, among the requirements or the checks, with a result: PASS, or "not touched"
 *  and why. A page called "Framework settings" is no such row. */
function readLedger(text) {
  const head = firstSha((/Final reviewed head:[^\n]*/i.exec(text) || /Final reviewed head\b[^\n]*/i.exec(text) || [""])[0].split(/\bon\b/)[0]);
  let failed = 0, open = 0, pending = 0, framework = false;
  for (const t of tables(text)) {
    const ir = col(t, /^result$/i);
    if (ir < 0) continue;
    // a blank row halts the PR in the requirements and non-functional tables; the page check table may not apply
    const must = /^(id|check)$/i.test(t.head[0].replace(/[*`]/g, ""));
    for (const r of t.rows) {
      if (r.every((c) => !c)) continue;
      const got = verdicts(r[ir] || "", must);
      if (must && /^framework( check)?( \(.*\))?$/i.test(r[0].replace(/[*`]/g, "").trim())) {
        const why = r.slice(1).join(" ").replace(/not touched/i, "");   // beside the word, or in the next cell
        framework ||= got.length > 0 && got.every((x) => (/^not touched\b/i.test(x) ? /\w{3}/.test(why) : new RegExp(`^(${VERDICT})\\b`, "i").test(x)));
      }
      const has = (re) => got.some((x) => re.test(x));   // the worst of them counts
      if (!got.length) { if (must) open++; }
      else if (has(/^FAIL\b/i)) failed++;
      else if (has(/^(UNTESTED|INCONCLUSIVE|PARTIAL)\b/i)) open++;
      else if (has(/^PENDING\b/i)) pending++;   // it holds the merge, not the PR (METHOD.md §8), so the step is done and says how many
    }
  }
  return { head, failed, open, pending, framework };
}

// ---------------------------------------------------------------- compute

const step = (band, id, label, state, grade, why) => ({ id, band, label, state, grade: state === "done" ? grade : null, why: why || "" });

/**
 * The progress of job J<n>. `gh` and `now` can be passed in (the self-test does).
 * Returns the result object; throws NotFound when no job file carries that J-number.
 */
export function compute({ root, n, target, profile: profilePath, gh = defaultGh, now = new Date() }) {
  const found = findJob(root, n);
  if (!found) throw new NotFound(`no job file for J${n} in ${join(root, "foreman", "jobs")} or ${join(root, "foreman", "completed-jobs")}`);
  const job = parseJob(found.text);
  const time = now.toISOString();
  const hhmm = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const who = `J${n}${job.board ? `, board ${job.board}` : ""}`;
  const base0 = { job: `J${n}`, board: job.board || null, kind: job.kind, size: job.size, crew: job.master ? "master builder" : "foreman and builder",
    time, as_of: hhmm, job_file: found.path, archived: found.archived };
  if (job.kind === "decision")
    return { ...base0, bar: false, percent: null, steps: [], where: `where: ${who} · decision job: no progress bar` };

  const prof = readProfile(root, profilePath, job);
  const rec = records(root, job);
  const steps = [];

  // --- git: the repo, the base, the head ---
  // the first of: --target, the job's worktree, its target repo, the records repo, that is a git repo holding the
  // base sha. With none holding it, the git steps are unchecked (a records repo is not the product's).
  const repos = [target && resolve(target), job.worktree, job.target, root].filter((p) => p && existsSync(p) && git(p, "rev-parse", "--git-dir").ok);
  const repo = (job.base ? repos.find((p) => revParse(p, job.base)) : repos[0]) || null;
  const base = repo && job.base ? revParse(repo, job.base) : null;
  const mainRefs = [prof.remote && prof.main && `${prof.remote}/${prof.main}`, prof.main, "origin/main", "origin/master", "main", "master"].filter(Boolean);
  const onMain = (sha) => repo && mainRefs.some((r) => revParse(repo, r) && isAncestor(repo, sha, r) === true);

  // the PR, as gh reports it (one call); null = unchecked
  let pr = null, prWhy = repo ? "gh not available" : "no git repo here to ask gh about";
  if (repo && (job.pr || job.branch)) {
    const r = gh(["pr", "view", String(job.pr || job.branch), "--json", "number,state,headRefName,headRefOid,mergeCommit,statusCheckRollup,url"], repo);
    if (r && r.ok) {
      try { pr = JSON.parse(r.out); } catch { prWhy = "gh answered with something unreadable"; }
      // a PR number is only GitHub's counter: the PR must be this job's branch, or it is somebody else's
      if (pr && job.branch && pr.headRefName !== job.branch) { prWhy = `PR #${pr.number} is not the branch ${job.branch}`; pr = null; }
    }
    else if (r && /no pull requests? found|could not resolve to a pullrequest/i.test(r.err)) pr = { none: true };
    else if (r) prWhy = `gh failed: ${r.err.trim().split("\n")[0].slice(0, 120)}`;
  }
  const prOid = pr && !pr.none ? pr.headRefOid || null : null;

  // The merge commit: the job file's, or the host's (gh), counted only once git finds it on main. A repair that was merged after it
  // has one too (METHOD.md §10 step 3), so the newest is where the job stands. Any other commit in that line is no merge of this job.
  const mClaim = (pr && pr.state === "MERGED" && pr.mergeCommit && pr.mergeCommit.oid) || job.merge;
  const there = (c) => { const m = c && repo && base ? revParse(repo, c) : null; return m && isAncestor(repo, m, base) === false && onMain(m) ? m : null; };   // never the base, or a commit before it
  const first = there(job.merge) || there(mClaim);
  const landed = first ? [first, ...new Set([...job.merges, mClaim].map(there).filter((m) => m && m !== first && isAncestor(repo, first, m) === true))] : [];
  const merged = landed.length ? landed.reduce((a, b) => (isAncestor(repo, a, b) === true ? b : a)) : null;

  // The job's own newest commit: the head, or, when the head is a merge that only brought main in (METHOD.md §10 step 1),
  // the commit under it on the branch's own line. A check taken there still stands; CI alone must be at the head.
  // Another branch merged in, or code changed by hand in the merge, is the job's own change (a changelog isn't).
  // Main is the one the profile names, at its remote: when that can't be found here, nothing is told. A local main counts only
  // in a repo that has no remote.
  const mains = prof.main ? [prof.main] : ["main", "master"], alone = repo && !git(repo, "remote").out;
  const trunk = repo && [...mains.map((b) => `${prof.remote || "origin"}/${b}`), ...(alone ? mains : [])].find((r) => revParse(repo, r));
  const under = (sha, isMain = (c) => !!trunk && isAncestor(repo, c, trunk) === true) => {
    const [, mine, theirs, more] = git(repo, "rev-list", "--parents", "-n", "1", sha).out.split(" ");
    if (!theirs || more || !isMain(theirs)) return null;
    const files = byHand(repo, sha, mine, theirs);
    return files && files.every((f) => /(^|\/)CHANGELOG\.md$/i.test(f)) ? mine : null;
  };
  const workOf = (sha) => { for (let up = sha; up; up = under(up)) sha = up; return sha; };

  let tip = repo && job.branch ? revParse(repo, `refs/heads/${job.branch}`) : null, tipFrom = "the branch";
  if (repo && job.branch && !tip) {
    const remotes = git(repo, "for-each-ref", "--format=%(refname)", "refs/remotes").out.split("\n").filter((r) => r.replace(/^refs\/remotes\/[^/]+\//, "") === job.branch);
    if (remotes[0]) { tip = revParse(repo, remotes[0]); tipFrom = "the remote branch"; }
  }
  // A repair that the job itself still needs after its merge is its own work, on a branch its file names: while that file is open,
  // work there that is neither in the merge nor on main is what gets checked and merged next. After a squash merge the branch that
  // was merged looks the same, but a repair's was cut from main since then.
  const second = merged ? revParse(repo, `${merged}^2`) : null;
  const newest = (sha) => { while (isAncestor(repo, sha, merged) === false && !onMain(sha)) { const up = under(sha, onMain); if (!up) return sha; sha = up; } return null; };
  const fresh = merged && tip && !found.archived ? newest(tip) : null, repair = !!fresh && (!!second || isAncestor(repo, merged, fresh) === true);
  let head = null, headFrom = "";
  if (second && !repair) { head = second; headFrom = "the merge commit's second parent"; }
  else if (tip) { head = tip; headFrom = tipFrom; }
  if (repo && !head) {
    for (const s of [job.finalHead, job.reviewedHead]) { if (s && revParse(repo, s)) { head = revParse(repo, s); headFrom = "the job file's final head"; break; } }
  }
  const workHead = workOf(head);
  const atHead = (sha) => same(sha, head) || same(sha, workHead);
  const headTime = head ? Number(git(repo, "show", "-s", "--format=%ct", workHead).out) || null : null;
  // its own commits: the branch's own line since the base, and with a repair after the merge, what each of the branches brought
  const ranges = !head || !base ? [] : !repair && landed.length < 2 ? [[`${base}..${head}`]]
    : [...landed.filter((m) => revParse(repo, `${m}^2`)).map((m) => [`${m}^1..${m}^2`]), [head, "--not", ...landed, ...mainRefs.filter((r) => revParse(repo, r))]];
  const lineOf = (...only) => ranges.flatMap((r) => git(repo, "rev-list", "--first-parent", ...only, ...r).out.split("\n").filter(Boolean));
  const own = lineOf();

  // --- setup ---
  steps.push(step("setup", "job-file", "job file written", job.base ? "done" : "todo", "recorded", job.base ? "" : "no base sha in the header"));
  {
    let s = "todo", why = "";
    if (!repo) { s = "unchecked"; why = job.base ? "no git repo here holds the job's base sha (pass --target)" : "no git repo found for the job"; }
    else if (!base) why = "no base sha in the header";
    else if (merged) s = "done";   // it was cut, built and merged: a deleted branch is expected
    else if (!head) why = "the branch is not here";
    else if (isAncestor(repo, base, head) === true) s = "done";
    else why = "the base is not an ancestor of the branch";
    steps.push(step("setup", "branch", "worktree and branch cut from the base", s, "verified", why));
  }
  {
    const wo1 = rec.one(/^WORK-ORDER-0*1-REPORT\b/i);
    steps.push(step("setup", "t0", "setup and t0 baseline", wo1 || job.t0Ticked ? "done" : "todo", "recorded", wo1 || job.t0Ticked ? "" : "no work order 1 report, and Phase 0 is not ticked"));
  }

  // --- plan ---
  const scoping = rec.one(/^SCOPING\b/i, /^SCOPING.*\.md$/i);
  steps.push(step("plan", "scoping", "scoping written", scoping ? "done" : "todo", "recorded", scoping ? "" : `no JOB-${n}-SCOPING.md`));
  let plan = rec.one(/^PLAN\b/i, /^PLAN\.md$/i);
  if (!plan && job.plan) {
    const p = isAbsolute(job.plan) ? job.plan : join(root, job.plan);
    if (existsSync(p) && statSync(p).isFile()) plan = { path: p, rest: basename(p), mtime: statSync(p).mtimeMs };
  }
  steps.push(step("plan", "plan", "plan written", plan ? "done" : "todo", "recorded", plan ? "" : `no JOB-${n}-PLAN.md`));
  let planText = "";
  if (plan) { try { planText = read(plan.path); } catch { /* unreadable: no gate line */ } }
  {
    // the gate line may wrap: it runs to the next blank line
    const gate = /^[ \t]*\*{0,2}gate: (?:plancheck|plan-read)\*{0,2}[^\n]*(?:\r?\n(?![ \t]*(?:\r?\n|[|#]))[^\n]*)*/m.exec(planText);
    const findings = section(planText, /Plan check findings/i);
    const res = resultLine(findings);
    const ft = tables(findings).find((t) => col(t, /^fate/i) >= 0);
    const blanks = ft ? ft.rows.filter((r) => !blank(r[1]) && (blank(r[col(ft, /^fate/i)]) || r[col(ft, /^fate/i)].includes(" / "))).length : 0;
    let s = "todo", why = "", grade = "recorded";
    if (!plan) why = `no JOB-${n}-PLAN.md`;
    else if (!gate) why = "no gate: plancheck line in the plan";
    else if (res && res.result === "fail") { s = "failed"; why = "gate 1 failed: a second read is owed"; }
    else if (blanks) why = `${blanks} plan check finding(s) with no fate`;
    else if (!res && /^[ \t>*-]*result:[ \t*`]*</im.test(findings)) why = "the plan check's result line isn't filled in (result: pass or fail)";
    else {
      s = "done";
      const scratch = (gate[0].split("·").pop() || "").replace(/[`*\s]/g, "");
      if (scratch && existsSync(join(root, scratch, "dispatch.json"))) { try { JSON.parse(read(join(root, scratch, "dispatch.json"))); grade = "verified"; } catch { /* stays recorded */ } }
    }
    steps.push(step("plan", "gate-1", "gate 1: the plan check", s, grade, why));
  }
  const gate1 = steps[steps.length - 1].state === "done";

  // --- build: the plan's tasks, frozen at gate 1 ---
  const freezeFile = join(root, "scratch", "progress", `J${n}.json`);
  let frozen = null;
  try { const f = JSON.parse(read(freezeFile)); if (Array.isArray(f.tasks) && f.tasks.length) frozen = f; } catch { /* not frozen yet */ }
  if (!frozen && gate1) {
    let ids = job.tasks.filter((t) => t.real).map((t) => t.id);
    if (!ids.length) {
      const pt = tables(section(planText, /Tasks/i)).find((t) => col(t, /^task$/i) === 0);
      if (pt) ids = pt.rows.filter((r) => !blank(r[0]) && r.some((c, i) => i > 0 && !blank(c) && !/^D-…$/.test(c))).map((r) => r[0].replace(/[*`]/g, ""));
    }
    if (ids.length) {
      frozen = { job: `J${n}`, frozen_at: time, tasks: [...new Set(ids)] };
      try { mkdirSync(dirname(freezeFile), { recursive: true }); writeFileSync(freezeFile, JSON.stringify(frozen, null, 1) + "\n"); }
      catch (e) { console.error(`progress: could not keep the task list (${e.message}); counting the rows as they are now`); }
    }
  }
  const tasksOut = { done: 0, total: frozen ? frozen.tasks.length : 0, frozen_at: frozen ? frozen.frozen_at : null, added: 0 };
  let repairs = 0;
  if (!frozen) {
    steps.push(step("build", "tasks", "build: the plan's tasks", "todo", null, gate1 ? "no task rows in the job file or the plan yet" : "tasks are counted once gate 1 is done"));
  } else {
    const rows = new Map(job.tasks.map((t) => [t.id, t]));
    tasksOut.added = job.tasks.filter((t) => t.real && !frozen.tasks.includes(t.id)).length;
    const claimed = new Map();   // full sha -> the task that claimed it first
    for (const id of frozen.tasks) {
      const t = rows.get(id);
      let s = "todo", why = "", grade = "verified";
      if (!t || !t.commit) why = "no commit in its task row";
      else if (!repo || !base || !head) { s = "unchecked"; why = !repo ? "no git repo found for the job" : "the base or the branch is not here"; }
      else {
        const full = revParse(repo, t.commit);
        if (!full) why = `commit ${t.commit.slice(0, 7)} is not in the repo`;
        else if (full === base) why = "its commit is the base sha";
        else if (claimed.has(full)) why = `its commit is ${claimed.get(full)}'s`;
        else if (isAncestor(repo, full, head) !== true || isAncestor(repo, full, base) !== false) why = `commit ${full.slice(0, 7)} is outside base..branch`;
        else if (!own.includes(full)) why = `commit ${full.slice(0, 7)} came in from another branch`;
        else if (git(repo, "rev-parse", `${full}^{tree}`).out === git(repo, "rev-parse", `${full}^^{tree}`).out) why = `commit ${full.slice(0, 7)} changes nothing`;
        else {
          claimed.set(full, id);
          if (job.master) s = "done";
          else {
            const m = /^\s*0*(\d+b?)\b/i.exec(t.workOrder);
            const named = /JOB-\d+-[\w.-]+/i.exec(t.review);
            const review = (m && rec.one(new RegExp(`^WORK-ORDER-0*${m[1]}-REVIEW\\b`, "i"))) || (named && rec.arts.find((a) => basename(a.path).toLowerCase().startsWith(named[0].toLowerCase().replace(/\.md$/, ""))));
            if (review) s = "done"; else why = "its work order has no review file";
          }
        }
      }
      if (s === "done") tasksOut.done++;
      steps.push(step("build", `task-${id}`, `task ${id}`, s, grade, why));
    }
    if (repo && base && head) {
      const plain = lineOf("--no-merges");
      repairs = plain.filter((c) => !claimed.has(c) && git(repo, "rev-parse", `${c}^{tree}`).out !== git(repo, "rev-parse", `${c}^^{tree}`).out).length;
    }
  }

  // --- checks: bound to the head they checked ---
  const text = (a) => { try { return read(a.path); } catch { return ""; } };
  /** Was this record written about the current head? Its `head:` when it has one; else whether a sha it names is
   *  the head; a record that names no sha at all is judged by its file time against the head commit's.
   *  With no head to compare (no git), it stands. */
  const freshAt = (a, t = text(a)) => {
    if (!head) return true;
    const r = resultLine(t);
    if (r && r.head) return atHead(r.head);
    const named = shas(t);
    if (named.length) return named.some(atHead);
    return headTime != null && a.mtime / 1000 >= headTime;
  };
  const adjs = rec.all(/ADJUDICATION/i).concat(rec.legacy(/ADJUDICATION.*\.md$/i))
    .map((a) => { const t = text(a); return { a, t, ...adjudicationKind(a, t), res: resultLine(t) }; });
  const gate2 = rec.one(/^GATE-?2(-REVIEW)?\b/i, /^GATE-?2.*\.md$/i);
  // a later review that reads the current head: it carries the range for the reviews before it
  // (a work order review has no result line; every other one counts only once it says pass)
  const fixes = rec.all(/^FIX-REVIEW/i).sort((a, b) => fixNo(b) - fixNo(a) || b.mtime - a.mtime);
  const reviewRecords = [gate2, ...adjs.map((x) => x.a), ...fixes, ...rec.all(/^WORK-ORDER-\w+-REVIEW\b/i)].filter(Boolean);
  const covering = reviewRecords.find((a) => { const t = text(a), r = resultLine(t); return (r ? r.result === "pass" : /^WORK-ORDER/i.test(a.rest)) && freshAt(a, t); });
  const reviewStep = (id, label, a, missing, grade = "recorded") => {
    if (!a) return step("checks", id, label, "todo", null, missing);
    const t = text(a), r = resultLine(t);
    if (!r) return step("checks", id, label, "todo", null, `${basename(a.path)} has no result line yet (result: pass or fail)`);
    if (r.result === "fail") return step("checks", id, label, "failed", null, `${basename(a.path)} says fail`);
    if (freshAt(a, t) || covering) return step("checks", id, label, "done", grade, "");
    return step("checks", id, label, "stale", null, `the head moved after ${basename(a.path)} and no later review reads it`);
  };
  const bound = (id, label, at, grade, why) => (!head || atHead(at)
    ? step("checks", id, label, "done", grade, "")
    : step("checks", id, label, "stale", null, why || `checked at ${String(at).slice(0, 7)}, the head is now ${head.slice(0, 7)}`));

  if (job.master) {
    const run = job.bvh.filter((m) => m[2] && atHead(m[2])).at(-1) || job.bvh.at(-1);   // each run is written below the one before it
    if (!run) steps.push(step("checks", "base-vs-head", "base-vs-head", "todo", null, "no red-at-head-only count in the job file"));
    else if (Number(run[1]) > 0) steps.push(step("checks", "base-vs-head", "base-vs-head", "failed", null, `red at head only: ${run[1]}`));
    else if (!run[2]) steps.push(step("checks", "base-vs-head", "base-vs-head", "todo", null, "its result names no head sha"));
    else steps.push(bound("base-vs-head", "base-vs-head", run[2], "recorded"));
  } else {
    steps.push(reviewStep("gate-2", "gate 2 review", gate2, `no JOB-${n}-GATE2-REVIEW.md`));
  }
  if (!job.lensSkipped) {
    const lens = adjs.filter((x) => x.kind === "lens").sort((a, b) => b.a.mtime - a.a.mtime)[0];
    const record = rec.one(/^LENS-INSPECTION\b/i);
    steps.push(reviewStep("lens", "lens inspection adjudicated", lens ? lens.a : record && resultLine(text(record)) ? record : null,
      record ? "the lens inspection's findings are not adjudicated yet" : `no JOB-${n}-LENS-INSPECTION.md`));
  }
  {
    const ind = adjs.filter((x) => x.kind === "independent").sort((a, b) => b.a.mtime - a.a.mtime)[0];
    let grade = "recorded";
    const wt = (job.worktree || "").replace(/[\\/]+$/, "").replace(/\\/g, "/").toLowerCase();
    if (ind && wt && !blank(wt)) {
      for (const f of walk(join(root, "scratch"), 5).filter((p) => basename(p) === "cross-review-dispatch.json")) {
        try { const r = JSON.parse(read(f)); if (r.ok === true && String(r.cwd || "").replace(/[\\/]+$/, "").replace(/\\/g, "/").toLowerCase() === wt) { grade = "verified"; break; } } catch { /* not a receipt */ }
      }
    }
    steps.push(reviewStep("independent", "independent inspection adjudicated", ind ? ind.a : null, `no JOB-${n}-XREVIEW-ADJUDICATION.md`, grade));
  }
  if (fixes.length) steps.push(reviewStep("fix-review", "last repairs reviewed", fixes[0]));   // nobody signs off their own repair (METHOD.md §8)
  {
    const led = rec.one(/^ACCEPTANCE-LEDGER\b/i);
    if (!led) steps.push(step("checks", "ledger", "acceptance ledger", "todo", null, `no JOB-${n}-ACCEPTANCE-LEDGER.md`));
    else {
      const L = readLedger(text(led));
      if (L.failed) steps.push(step("checks", "ledger", "acceptance ledger", "failed", null, `${L.failed} FAIL row(s) in the ledger`));
      else if (L.open) steps.push(step("checks", "ledger", "acceptance ledger", "todo", null, `${L.open} row(s) blank, UNTESTED, INCONCLUSIVE or PARTIAL`));
      else if (prof.framework && !L.framework) steps.push(step("checks", "ledger", "acceptance ledger", "todo", null, `no Framework row in the ledger: the repo profile's framework check is ${prof.framework}, run on the final diff`));
      else if (!L.head) steps.push(step("checks", "ledger", "acceptance ledger", "todo", null, "the ledger names no final reviewed head"));
      else steps.push({ ...bound("ledger", "acceptance ledger", L.head, "recorded"), ...(L.pending ? { pending: L.pending } : {}) });
    }
  }
  if (!pr) steps.push(step("checks", "pr", "PR opened", "unchecked", null, prWhy));
  else if (pr.none) steps.push(step("checks", "pr", "PR opened", "todo", null, "no PR for the branch"));
  else if (pr.state === "CLOSED") steps.push(step("checks", "pr", "PR opened", "failed", null, `PR #${pr.number} was closed without merging`));
  else steps.push(step("checks", "pr", "PR opened", "done", "verified", ""));
  if (prof.bot) {
    const rounds = adjs.filter((x) => x.kind === "greptile").sort((a, b) => b.round - a.round || b.a.mtime - a.a.mtime);
    const last = rounds[0];
    if (!last) steps.push(step("checks", "greptile", "Greptile rounds", "todo", null, "no Greptile round adjudicated"));
    else if (!last.res) steps.push(step("checks", "greptile", "Greptile rounds", "todo", null, `round ${last.round} has no result line: the loop has not exited`));
    else if (last.res.result === "fail") steps.push(step("checks", "greptile", "Greptile rounds", "failed", null, `round ${last.round} says fail`));
    else if (!last.res.head) steps.push(step("checks", "greptile", "Greptile rounds", "todo", null, `round ${last.round}'s result names no head sha`));
    else {
      let grade = "recorded";
      if (pr && !pr.none && pr.number && same(last.res.head, head || last.res.head)) {
        const r = gh(["api", `repos/{owner}/{repo}/pulls/${pr.number}/reviews`], repo);
        try {
          if (r && r.ok && JSON.parse(r.out).some((v) => v && v.user && /^greptile-apps/i.test(String(v.user.login || "")) && same(v.commit_id, last.res.head))) grade = "verified";
        } catch { /* stays recorded */ }
      }
      steps.push(bound("greptile", "Greptile rounds", last.res.head, grade));
    }
  }
  if (!pr) steps.push(step("checks", "ci", "CI green at the head", "unchecked", null, prWhy));
  else if (pr.none) steps.push(step("checks", "ci", "CI green at the head", "todo", null, "no PR, so no CI run to read"));
  else {
    const runs = Array.isArray(pr.statusCheckRollup) ? pr.statusCheckRollup : [];
    const ended = (c) => String(c.conclusion || c.state || "");
    const names = (list) => list.map((c) => c.name || c.context || "a check").slice(0, 3).join(", ");
    const bad = runs.filter((c) => /^(FAILURE|TIMED_OUT|STARTUP_FAILURE|ERROR)$/i.test(ended(c)));
    // Cancelled, or waiting for someone's approval: nothing failed yet, so not red. The foreman reads why first (RULES.md, "What goes red is repaired").
    const triage = runs.filter((c) => /^(CANCELLED|ACTION_REQUIRED)$/i.test(ended(c)));
    const waiting = runs.filter((c) => (c.status && c.status !== "COMPLETED") || /^(PENDING|EXPECTED)$/i.test(String(c.state || "")));
    if (head && prOid && !same(prOid, head)) steps.push(step("checks", "ci", "CI green at the head", "stale", null, `CI ran at ${prOid.slice(0, 7)}, the head is now ${head.slice(0, 7)}`));
    else if (bad.length) steps.push(step("checks", "ci", "CI green at the head", "failed", null, `CI red: ${names(bad)}`));
    else if (triage.length) steps.push(step("checks", "ci", "CI green at the head", "todo", null, `CI triage: ${names(triage)} cancelled or waiting for an approval, not red`));
    else if (!runs.length) steps.push(step("checks", "ci", "CI green at the head", "todo", null, "no checks reported on the PR"));
    else if (waiting.length) steps.push(step("checks", "ci", "CI green at the head", "todo", null, `${waiting.length} check(s) still running`));
    else steps.push(step("checks", "ci", "CI green at the head", "done", "verified", ""));
  }

  // --- close ---
  if (repair) steps.push(step("close", "merged", "merged", "todo", null, `the repair on ${job.branch} is not merged yet`));
  else if (merged) steps.push(step("close", "merged", "merged", "done", "verified", ""));
  else if (!repo && mClaim) steps.push(step("close", "merged", "merged", "unchecked", null, "no git repo to check the merge commit in"));
  else steps.push(step("close", "merged", "merged", "todo", null, mClaim ? `merge ${mClaim.slice(0, 7)} is not on main here (fetch first)` : "no merge commit yet"));
  steps.push(step("close", "archived", "signed off and archived", found.archived ? "done" : "todo", "recorded", found.archived ? "" : "the job file is still in foreman/jobs/"));
  const lock = locks(root).find((l) => lockIsFor(l, job)) || null;
  const bj = boardJob(root, job);
  // Signoff archives the job file before the end game opens its lock: archived with no lock reads as cleared only once the board shows the close.
  const boardClosed = !bj || bj.state === "merged" || bj.state === "resolved";
  for (const s of ENDGAME_STEPS) {
    const done = found.archived && (lock ? lock.done[s] === true : boardClosed);
    steps.push(step("close", `endgame-${s}`, `end game: ${s}`, done ? "done" : "todo", "recorded", done ? "" : found.archived ? "not ticked in the end-game lock" : "the end game has not opened"));
  }
  const closed = found.archived && !lock && boardClosed;

  // --- the sum ---
  const bands = BANDS.map(([name, weight]) => {
    const mine = steps.filter((s) => s.band === name);
    return { name, weight, done: mine.filter((s) => s.state === "done").length, of: mine.length };
  });
  const share = bands.reduce((sum, b) => sum + (b.of ? (b.weight * b.done) / b.of : 0), 0);
  const percent = closed ? 100 : Math.min(99, Math.floor(share + 1e-9));   // 100 is the close, nothing less
  const count = (f) => steps.filter(f).length;
  const counts = { verified: count((s) => s.grade === "verified"), recorded: count((s) => s.grade === "recorded"), stale: count((s) => s.state === "stale"),
    failed: count((s) => s.state === "failed"), unchecked: count((s) => s.state === "unchecked"), todo: count((s) => s.state === "todo") };
  const stopped = !closed && bj && bj.halted ? bj.halted : null;
  // What is owed, in the method's order: the first of it comes next. The checks are owed however late it is. A step of the
  // start is only named as passed over once later ones have their paper, and a task once the built work was checked: before
  // that, one without its commit isn't built yet. (A pull request can be open from the first day, so it proves nothing.)
  // What can't be looked up from here (no gh, no repo) isn't taken as done: the step after it says it first.
  const at = (id) => steps.find((s) => s.id === id) || {}, unseen = (id) => at(id).state === "unchecked", ledger = at("ledger");
  const last = steps.map((s) => s.state === "done" && !/^(pr|ci)$/.test(s.id)).lastIndexOf(true);
  const looked = steps.some((s) => s.band === "checks" && !/^(pr|ci)$/.test(s.id) && !/^(todo|unchecked)$/.test(s.state));   // a check that fell behind, or failed, was made all the same
  const over = (s) => s.state === "todo" && s.id !== "gate-1" && (/^(setup|plan)$/.test(s.band) ? steps.indexOf(s) < last : s.band === "build" && looked);
  const owed = closed ? [] : steps.filter((s) => s.state !== "done" && s.state !== "unchecked"), overs = owed.filter(over);
  const told = (s) => {
    const [what, by] = DO[s.id] || [s.label, DO.tasks[1]];
    const before = s.id === "greptile" && unseen("pr") ? "the pull request, if it isn't open yet, then " : s.id !== "merged" ? ""
      : [(unseen("pr") || unseen("ci")) && "the pull request with CI green at its head, then ", ledger.pending && `the ${ledger.pending} PENDING row${ledger.pending === 1 ? "" : "s"} of the acceptance ledger, then `].filter(Boolean).join("");
    return { id: s.id, what: before + what, by, state: s.state, why: s.why };
  };
  const next = owed.filter((s) => !overs.includes(s)).map(told), tasksOver = overs.map((s) => (/^task-(.+)/.exec(s.id) || [])[1]).filter(Boolean);
  const passed = [...overs.filter((s) => !/^task-/.test(s.id)).map((s) => told(s).what), ...(tasksOver.length ? [`task${tasksOver.length > 1 ? "s" : ""} ${tasksOver.join(" ")}`] : [])];

  const firstFailed = steps.find((s) => s.state === "failed");
  const build = !frozen ? "build: tasks counted at gate 1"
    : `build: task ${tasksOut.done} of ${tasksOut.total}${repairs ? ` (+${repairs} repair${repairs === 1 ? "" : "s"})` : ""}${tasksOut.added ? ` (+${tasksOut.added} added after gate 1, not counted)` : ""}`;
  const grades = [`verified ${counts.verified}`, `recorded ${counts.recorded}`, counts.stale && `stale ${counts.stale}`,
    counts.failed && `failed ${counts.failed}: ${firstFailed.why}`, counts.unchecked && `unchecked ${counts.unchecked}`].filter(Boolean).join(", ");
  const where = closed
    ? `where: ${who} · closed · 100% as of ${hhmm} (archived, end game cleared)`
    : `where: ${who} · ${build}${stopped ? ` · stopped: ${stopped}` : ""} · ${percent}% as of ${hhmm} (${grades})`;

  return { ...base0, bar: true, label: "share of steps done", percent, state: closed ? "closed" : stopped ? "stopped" : "running", stopped,
    head, head_from: headFrom || null, base, repo, profile: prof.file, review_bot: prof.bot,
    quick_check: job.size !== "QUICK" || !job.lensSkipped ? null : !job.quickAt ? "todo" : atHead(job.quickAt) ? "done" : "stale",
    framework_check: prof.framework, repair: repair ? job.branch : null, next, passed, tasks: tasksOut, repairs, counts, bands, steps, where };
}

/** The line under the progress line: what comes next by the job's papers, and what does it. */
const nextLine = ({ next: [first], passed, stopped }) => (stopped ? `next: what settles the halt on the board (${stopped})`
  : `next: ${first.what}, with ${first.by}${first.state === "todo" ? "" : ` (${first.state}: ${first.why})`}${passed.length ? ` · passed over, no paper: ${passed.join(", ")}` : ""}`);

/** progress.js for the board: one global, loaded by a script tag (a file:// page can't fetch JSON). */
export function progressJs(result) {
  const { job_file, repo, profile, ...shown } = result;   // machine paths stay out of the page
  return `window.TOPPING_PROGRESS = ${JSON.stringify(shown, null, 1).replace(/</g, "\\u003c")};\n`;
}

function writeProgress(dir, result) {
  mkdirSync(dir, { recursive: true });
  const out = join(dir, "progress.js"), tmp = `${out}.${process.pid}.tmp`;
  writeFileSync(tmp, progressJs(result));
  renameSync(tmp, out);
  return out;
}

// ---------------------------------------------------------------- self-test

function selfTest() {
  const tmp = mkdtempSync(join(tmpdir(), "progress-"));
  const results = [];
  const t = (name, fn) => { let ok; try { ok = fn() !== false; } catch (e) { ok = false; name += ` (${e.message})`; } results.push([ok, name]); };
  const env = { ...process.env, GIT_AUTHOR_NAME: "t", GIT_AUTHOR_EMAIL: "t@example.invalid", GIT_COMMITTER_NAME: "t", GIT_COMMITTER_EMAIL: "t@example.invalid" };
  let clock = 1700000000;
  const g = (repo, ...a) => execFileSync("git", ["-C", repo, "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", ...a],
    { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], env: { ...env, GIT_AUTHOR_DATE: `${clock} +0000`, GIT_COMMITTER_DATE: `${clock} +0000` } }).trim();
  const commit = (repo, file, body, msg) => { clock += 60; writeFileSync(join(repo, file), body); g(repo, "add", file); g(repo, "commit", "-q", "-m", msg); return g(repo, "rev-parse", "HEAD"); };
  const NOW = new Date(2026, 11, 5, 14, 2, 0), NOGH = () => null;
  let seq = 0;
  const shapes = new Map();

  /** A records repo and a product repo with a job part way or all the way through. `o` switches evidence off. */
  function fixture(o = {}) {
    const n = o.n || 7, dir = join(tmp, `f ${++seq}`), root = join(dir, "records"), repo = join(dir, "product");
    const day1 = join(root, "work-sessions", "December-2026", "Work-2026-12-04"), day2 = join(root, "work-sessions", "December-2026", "Work-2026-12-05");
    for (const d of [join(root, "foreman", "jobs"), join(root, "foreman", "completed-jobs", "2026-12"), day1, day2]) mkdirSync(d, { recursive: true });
    // the product repo is built once per shape and copied: git is the slow part of this test
    const shape = `${o.twoTasks ? "two" : "three"}${o.repair ? "-repair" : ""}`;
    if (!shapes.has(shape)) {
      const made = join(tmp, `shape-${shape}`);
      mkdirSync(made);
      execFileSync("git", ["init", "-q", "-b", "main", made], { stdio: "ignore" });
      const s = { dir: made, baseSha: commit(made, "a.txt", "a\n", "base") };
      g(made, "checkout", "-q", "-b", `j${n}-work`);
      s.c1 = commit(made, "t1.txt", "1\n", "task one");
      s.c2 = commit(made, "t2.txt", "2\n", "task two");
      s.c3 = o.twoTasks ? null : commit(made, "t3.txt", "3\n", "task three");
      s.repair = o.repair ? commit(made, "fix.txt", "f\n", "repair") : null;
      s.headSha = g(made, "rev-parse", "HEAD");
      shapes.set(shape, s);
    }
    const { baseSha, c1, c2, c3, repair, headSha } = shapes.get(shape);
    cpSync(shapes.get(shape).dir, repo, { recursive: true });
    const master = !!o.master, quick = !!o.quick;
    const rows = master
      ? [`| T1 | first | red | ${c1} | ✅ |`, `| T2 | second | red | ${c2} | ✅ |`, c3 ? `| T3 | third | red | ${c3} | ✅ |` : `| T3 | third | red | | ⬜ |`]
      : [`| T1 | first | 2 (plan in force + T1) | ${c1} | JOB-${n}-WORK-ORDER-2-REVIEW.md | ✅ |`, `| T2 | second | 3 | ${c2} | JOB-${n}-WORK-ORDER-3-REVIEW.md | ✅ |`,
        c3 ? `| T3 | third | 4 | ${c3} | JOB-${n}-WORK-ORDER-4-REVIEW.md | ✅ |` : `| T3 | third | 4 | | | ⬜ |`];
    const jobText = (x = {}) => [
      `# J${n} (board 17): a job`, "",
      "**Project:** demo",
      `**J-number:** J${n} (this job's ID for life) · **Board:** 17 (its place on the project's board) · **Kind:** ${o.decision ? "decision" : "build"}`,
      `**Size:** ${master ? "MASTER BUILDER (chosen by the owner at \"go\")" : quick ? "QUICK (agreed by the owner at \"go\")" : "STANDARD"}`,
      `**Crew:** ${master ? "master builder" : "foreman and builder"} · **the owner's crew word:** "go"`,
      `**Inspections:** lens inspection: ${quick && !o.quickRan ? "SKIP (QUICK)" : "run"}${o.quickRan ? " (QUICK check: `.github/workflows/ci.yml`)" : ""} · independent inspection: run`,
      `**Target repo:** ${repo} · **Worktree:** ${repo} · **Branch:** j${n}-work`,
      `**Base:** ${x.base || baseSha} (\`git rev-parse origin/main\` at the cut) · **Final head:** ${headSha} · **Started:** 2026-12-04 09:00`, "",
      "## Phase Status", "", "| Phase | Topping Out artifact | Status | Done |", "| --- | --- | --- | --- |", `| 0: Setup and t0 | setup | ${o.noT0 ? "⬜" : "✅"} | |`, "",
      "## Phase 3: Plan and gate 1", "", `**Plan:** work-sessions/December-2026/Work-2026-12-04/JOB-${n}-PLAN.md (the foreman's) · **Gate 1:** read`, "",
      "## Phase 4: Tasks (the plan in force)", "",
      master ? "| Task | Outcome (one, independently verifiable) | Tests written first | Commit | Status |" : "| Task | Outcome (one, independently verifiable) | Work order | Commit | Review | Status |",
      master ? "| --- | --- | --- | --- | --- |" : "| --- | --- | --- | --- | --- | --- |",
      ...(x.rows || rows), "",
      "## Phase 6: Gate 2 and inspections", "", "| Round | File | Findings | Accepted | Fixed in (commit) |", "| --- | --- | --- | --- | --- |",
      `| Base-vs-head | run | red-at-head-only ${o.bvhRed ? 2 : 0} at \`${x.bvhAt || headSha}\` | | |`, "",
      "## Phase 7: Verification", "", "**Final head:** pending", "",
      "## PR and merge", "", `**PR:** ${x.pr || "#41"} · **Reviewed head:** ${headSha} · **Merge:** ${x.merge || "<sha>"}`, "",
    ].join("\n");
    const jobPath = join(root, "foreman", "jobs", `JOB_2026-12-04_demo-${n}.md`);
    writeFileSync(jobPath, jobText());
    writeFileSync(join(root, "foreman", "REPO-PROFILE-demo.md"), `# Repo profile\n\n| Field | Value |\n|---|---|\n| Target repo | \`${repo}\`, remote \`origin\` (usually \`origin\`), main branch \`main\` |\n| PR review bot | ${o.noBot ? "`none`: the owner's reason, quoted" : "`Greptile` (a requirement)"} |\n`);
    const w = (dayDir, name, body) => { const p = join(dayDir, name); writeFileSync(p, body); return p; };
    const mark = (res = "pass", at = headSha) => `**result:** ${res} · **head:** \`${at}\`\n`;
    const files = {
      wo1: w(day1, `JOB-${n}-WORK-ORDER-1-REPORT.md`, "t0\n"),
      scoping: w(day1, `JOB-${n}-SCOPING.md`, `# J${n} scoping\n`),
      plan: w(day1, `JOB-${n}-PLAN.md`, `# J${n} plan: KEY, goal\n\n## 3 · Tasks\n\n| Task | Owns (files) | Decisions it carries | Tests that must FAIL first | Existing tests to run before its commit |\n|---|---|---|---|---|\n| T1 | t1.txt | D-1 | a | b |\n| T2 | t2.txt | D-1 | a | b |\n| T3 | t3.txt | D-1 | a | b |\n\n## Plan check findings\n\n**gate: plancheck**, 2026-12-04 · seats two · cross-vendor to the Player ·\n1 unique findings · scratch/plancheck-j${n}/\n\n| # | Finding (with its evidence) | Fate | Why |\n|---|---|---|---|\n| F1 | a claim, file:1 | applied | changed |\n\nresult: pass\n`),
      r2: w(day1, `JOB-${n}-WORK-ORDER-2-REVIEW.md`, `# J${n}: review of work order 2 (\`${c1}\`)\n`),
      r3: w(day1, `JOB-${n}-WORK-ORDER-3-REVIEW.md`, `# J${n}: review of work order 3 (\`${c2}\`)\n`),
      r4: w(day2, `JOB-${n}-WORK-ORDER-4-REVIEW.md`, `# J${n}: review of work order 4 (\`${c3 || c2}\`)\n`),
      gate2: w(day2, `JOB-${n}-GATE2-REVIEW.md`, `# J${n}: gate 2 review (the whole build) by the foreman\n\n${mark()}`),
      lensRecord: w(day2, `JOB-${n}-LENS-INSPECTION.md`, `# J${n}: the lens inspection\n`),
      lens: w(day2, `JOB-${n}-LENS-ADJUDICATION.md`, `# J${n}: the lens inspection (f-inspect): adjudication\n\n${mark()}`),
      indep: w(day2, `JOB-${n}-XREVIEW-ADJUDICATION.md`, `# J${n}: the independent inspection (xreview): adjudication\n\n${mark()}`),
      ledger: w(day2, `JOB-${n}-ACCEPTANCE-LEDGER.md`, `# J${n}: acceptance ledger (pre-merge)\n\n**By:** the foreman. **Final reviewed head:** \`${headSha}\` on \`j${n}-work\`. **Base:** \`${baseSha}\`.\n\n| ID | Risk | Requirement / VP (verbatim) | Result | Achieved mode | Evidence at the final head |\n|---|---|---|---|---|---|\n| R1 | P1 | it works | PASS | executed test | t |\n| VP1 | P1 | it holds | PENDING | CI | run |\n`),
      greptile: w(day2, `JOB-${n}-GREPTILE-1-ADJUDICATION.md`, `# J${n}: Greptile round 1 (f-greploop, on the open PR): adjudication\n\nScore ${o.greptileScore || "5/5"}.\n\n${mark()}`),
    };
    if (master) for (const k of ["wo1", "r2", "r3", "r4", "gate2"]) rmSync(files[k]);
    if (quick && !o.quickRan) { rmSync(files.lens); rmSync(files.lensRecord); }
    const ghFake = (state) => (args) => {
      if (args[0] === "api") return { ok: true, out: JSON.stringify(state.greptile ? [{ user: { login: "greptile-apps[bot]" }, commit_id: state.greptile }] : []), err: "" };
      if (state.none) return { ok: false, out: "", err: "no pull requests found for branch" };
      return { ok: true, err: "", out: JSON.stringify({ number: 41, state: state.pr || "OPEN", headRefName: state.branch || `j${n}-work`, headRefOid: state.oid || g(repo, "rev-parse", `j${n}-work`), mergeCommit: state.merge ? { oid: state.merge } : null,
        statusCheckRollup: state.checks || [{ name: "checks", status: "COMPLETED", conclusion: "SUCCESS" }], url: "u" }) };
    };
    const run = (x = {}) => compute({ root, n, gh: x.gh === undefined ? ghFake(x.state || {}) : x.gh, now: NOW });
    return { n, root, repo, day1, day2, baseSha, c1, c2, c3, repair, headSha, jobPath, jobText, files, mark, w, run, ghFake };
  }
  const st = (r, id) => (r.steps.find((s) => s.id === id) || {}).state;
  const ids = (r) => r.steps.map((s) => s.id).join(",");
  const STANDARD = "job-file,branch,t0,scoping,plan,gate-1,task-T1,task-T2,task-T3,gate-2,lens,independent,ledger,pr,greptile,ci,merged,archived,endgame-dev-report,endgame-next-ticket-decision,endgame-ground-investigation,endgame-board,endgame-handover";

  try {
    // the step lists, built per job
    const full = fixture();
    const r0 = full.run();
    t("a STANDARD job's step list", () => ids(r0) === STANDARD);
    t("every step before the merge is done with its evidence", () => r0.steps.filter((s) => s.band !== "close").every((s) => s.state === "done"));
    t("setup 10 + plan 15 + build 45 + checks 20 = 90 before the merge", () => r0.percent === 90 && r0.label === "share of steps done");
    t("grades: git and gh are verified, files are recorded", () => r0.steps.find((s) => s.id === "task-T1").grade === "verified" && r0.steps.find((s) => s.id === "ci").grade === "verified"
      && r0.steps.find((s) => s.id === "gate-2").grade === "recorded" && r0.counts.verified === 6 && r0.counts.recorded === 10);
    t("the line is the plan's shape", () => r0.where === "where: J7, board 17 · build: task 3 of 3 · 90% as of 14:02 (verified 6, recorded 10)");
    t("QUICK has no lens inspection step", () => { const r = fixture({ quick: true }).run(); return !ids(r).includes("lens") && ids(r).includes("gate-2") && r.percent === 90; });
    t("a QUICK job whose final diff ran the lens inspection after all counts it", () => { const r = fixture({ quick: true, quickRan: true }).run(); return ids(r).includes("lens") && st(r, "lens") === "done"; });
    t("PR review bot none: no Greptile step", () => { const r = fixture({ noBot: true }).run(); return !ids(r).includes("greptile") && r.review_bot === false && r.percent === 90; });
    t("a master builder has base-vs-head and no gate 2 review", () => { const r = fixture({ master: true }).run(); return !ids(r).includes("gate-2") && st(r, "base-vs-head") === "done" && r.percent === 90 && r.crew === "master builder"; });
    t("a master builder's task needs no work order review", () => { const f = fixture({ master: true }); return st(f.run(), "task-T2") === "done"; });
    t("a count is read however it is written: = or :, underscores, spaces", () => { const f = fixture({ master: true }), p = f.jobPath, was = read(p);
      return ["red-at-head-only = 0 at", "red_at_head_only: 0, at", "**red at head only:** 0 at"].every((w) => { writeFileSync(p, was.replace("red-at-head-only 0 at", w)); return st(f.run(), "base-vs-head") === "done"; })
        && ["red-at-head-only = 3 at", "red_at_head_only: 3 at"].every((w) => { writeFileSync(p, was.replace("red-at-head-only 0 at", w)); return st(f.run(), "base-vs-head") === "failed"; }); });
    t("a PENDING row leaves the ledger's step done and is counted beside it; a PARTIAL row keeps it open", () => { const f = fixture(), led = read(f.files.ledger), pending = () => f.run().steps.find((s) => s.id === "ledger").pending;
      const one = st(f.run(), "ledger") === "done" && pending() === 1; writeFileSync(f.files.ledger, led.replace("| PENDING |", "| PASS |")); const none = pending() === undefined;
      writeFileSync(f.files.ledger, led.replace("| PASS |", "| PARTIAL |")); return one && none && st(f.run(), "ledger") === "todo"; });
    t("a ledger names its head with or without a colon, and the line with one comes first", () => { const f = fixture(), led = read(f.files.ledger), h = "**Final reviewed head:**";
      writeFileSync(f.files.ledger, led.replace(h, "**Final reviewed head**")); const a = st(f.run(), "ledger");
      writeFileSync(f.files.ledger, `The final reviewed head comes after ${f.baseSha}.\n\n${led}`); return a === "done" && st(f.run(), "ledger") === "done"; });
    t("a master builder's base-vs-head with red tests is failed", () => st(fixture({ master: true, bvhRed: true }).run(), "base-vs-head") === "failed");
    t("a decision job has no bar", () => { const r = fixture({ decision: true }).run(); return r.bar === false && r.percent === null && r.where === "where: J7, board 17 · decision job: no progress bar"; });

    // each step without its evidence
    const without = (key, id, want = "todo") => t(`without its evidence, ${id} is ${want}`, () => { const f = fixture(); rmSync(f.files[key]); const r = f.run(); return st(r, id) === want && r.percent < 90; });
    without("scoping", "scoping"); without("plan", "plan"); without("gate2", "gate-2"); without("lens", "lens"); without("indep", "independent");
    without("ledger", "ledger"); without("greptile", "greptile"); without("r3", "task-T2");
    // ---- what comes next ----
    t("what comes next is the first step that isn't done, with the skill that does it", () => { const f = fixture(), next = () => { const n = f.run().next[0]; return `${n.what} | ${n.by}`; }, all = [["gate2", "the gate 2 review | METHOD.md §8"], ["lens", "the lens inspection | /f-inspect"], ["indep", "the independent inspection | /pack-review, then /adjudicate"], ["ledger", "the acceptance ledger | METHOD.md §10"], ["greptile", "the Greptile rounds | /f-greploop"]];
      return all.reverse().map(([file, want]) => { rmSync(f.files[file]); return next() === want; }).every(Boolean); });
    t("a step of the start that was passed over is named, and holds nothing up; the plan check is owed however late", () => { const f = fixture(), say = () => { const r = f.run(); return `${r.next[0].id} | ${r.passed}`; }, none = say(); rmSync(f.files.scoping); const a = say(); writeFileSync(f.files.plan, read(f.files.plan).replace(/gate: plancheck/, "gate:")); const b = say(); rmSync(f.files.plan); const c = say();
      return none === "merged | " && a === "merged | the scoping" && b === "gate-1 | the scoping" && c === "gate-1 | the scoping,the plan"; });
    t("tasks without their review are named together, once the built work was checked", () => { const f = fixture(); rmSync(f.files.r3); const one = f.run().passed; rmSync(f.files.r4); return `${one}` === "task T2" && `${f.run().passed}` === "tasks T2 T3"; });
    t("before that, a task without its commit isn't built yet, whatever comes after it", () => { const f = fixture(), row = `| T1 | first | WORK-ORDER-2 | `, own = f.jobText(); if (!own.includes(`| ${f.c1} |`)) throw new Error("the fixture's T1 has no commit"); writeFileSync(f.jobPath, own.replace(`| ${f.c1} |`, "| |"));
      const late = f.run(); for (const p of ["gate2", "lens", "indep", "ledger", "greptile"]) rmSync(f.files[p], { force: true }); writeFileSync(f.jobPath, own.replace(`| ${f.c1} |`, "| |").replace(/\| Base-vs-head \|.*/, "")); const now = f.run();
      writeFileSync(f.files.gate2, f.mark("fail")); const red = f.run();
      return late.next[0].id === "merged" && `${late.passed}` === "task T1" && now.next[0].id === "task-T1" && now.passed.length === 0 && red.next[0].id === "gate-2" && red.next[0].state === "failed" && `${red.passed}` === "task T1"; });
    t("at the start each step waits its turn, and none was passed over", () => { const f = fixture({ noT0: true }); for (const p of Object.values(f.files)) rmSync(p, { force: true }); const r = f.run(); return r.next[0].what === "work order 1 and its baseline" && r.passed.length === 0; });
    t("the merge is never next on its own while the pull request or CI can't be seen from here, or the ledger has PENDING rows", () => { const f = fixture(), what = (x) => f.run(x).next[0], led = read(f.files.ledger), ROW = "the 1 PENDING row of the acceptance ledger, then ", PR = "the pull request with CI green at its head, then ";
      const seen = what().what, unseen = what({ gh: NOGH }).what, none = what({ state: { none: true } }).id; writeFileSync(f.files.ledger, led.replace("PENDING", "PASS")); const ready = what().what, blind = what({ gh: NOGH }).what; rmSync(f.files.greptile); const bot = what({ gh: NOGH }).what;
      return seen === `${ROW}the merge` && unseen === `${PR}${ROW}the merge` && none === "pr" && ready === "the merge" && blind === `${PR}the merge` && bot === "the pull request, if it isn't open yet, then the Greptile rounds"; });
    // ---- the framework check ----
    t("a framework check the profile names has to be a row of the ledger", () => { const f = fixture(), led = read(f.files.ledger), at = join(f.root, "foreman", "REPO-PROFILE-demo.md"), own = read(at), row = (v) => writeFileSync(at, `${own}| Framework check | ${v} |\n`), why = () => f.run().steps.find((s) => s.id === "ledger");
      const none = ["`none`", "none, `/deep` was tried", "`<a skill: /deep with the add-on, or none>`", ""].every((v) => { row(v); return why().state === "done" && f.run().framework_check === null; });
      row("`/deep` (see the notes): run with the ground investigation"); const owed = why(), put = (v) => writeFileSync(f.files.ledger, `${led}\n| Check | Result | Evidence |\n|---|---|---|\n| Speed | not touched | |\n${v}`);
      put("| **Framework** | PASS | wiki/models.md |\n"); const pass = why().state; put("| Framework | not touched: no agent code | |\n"); const not = why().state; put("| Framework | | |\n"); const blankRow = why().state; put("| Framework | FAIL | a deleted key |\n"); const fail = why().state;
      const no = ["| Framework | TODO | |\n", "| Framework | not touched | |\n", "| Framework settings | PASS | shown |\n", "\n| Screen and what was done | Result | Evidence |\n|---|---|---|\n| Framework | PASS | a.png |\n"].every((v) => { put(v); return why().state === "todo"; }), also = ["| Framework check (`/deep`) | PASS | a |\n", "| `Framework` | not touched | no agent code |\n"].every((v) => { put(v); return why().state === "done"; });
      return none && no && also && owed.state === "todo" && owed.why.includes("/deep") && pass === "done" && not === "done" && blankRow === "todo" && fail === "failed"; });
    t("without a work order 1 report or a Phase 0 tick, t0 is todo", () => { const f = fixture({ noT0: true }); rmSync(f.files.wo1); return st(f.run(), "t0") === "todo"; });
    t("a Phase 0 tick alone is t0's evidence (a master builder has no work order 1)", () => { const f = fixture(); rmSync(f.files.wo1); return st(f.run(), "t0") === "done"; });
    t("without a base sha the job file step is todo", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText().replace(/\*\*Base:\*\* [0-9a-f]+/, "**Base:** <full sha>")); const r = f.run(); return st(r, "job-file") === "todo" && st(r, "branch") === "todo"; });
    t("without a gate line gate 1 is todo, and the plan's tasks are not counted", () => { const f = fixture(); writeFileSync(f.files.plan, read(f.files.plan).replace(/^\*\*gate: plancheck.*$/m, "")); const r = f.run(); return st(r, "gate-1") === "todo" && st(r, "tasks") === "todo" && r.where.includes("build: tasks counted at gate 1"); });
    t("a finding with no fate keeps gate 1 open", () => { const f = fixture(); writeFileSync(f.files.plan, read(f.files.plan).replace("| applied | changed |", "| | |").replace(/^result: pass$/m, "")); return st(f.run(), "gate-1") === "todo"; });
    t("gate 1 without the result line counts when every finding has its fate", () => { const f = fixture(); writeFileSync(f.files.plan, read(f.files.plan).replace(/^result: pass$/m, "")); return st(f.run(), "gate-1") === "done"; });
    t("a failed gate 1 is failed, never progress", () => { const f = fixture(); writeFileSync(f.files.plan, read(f.files.plan).replace(/^result: pass$/m, "result: fail")); return st(f.run(), "gate-1") === "failed"; });
    t("a plan check receipt makes gate 1 verified", () => { const f = fixture(); mkdirSync(join(f.root, "scratch", "plancheck-j7"), { recursive: true }); writeFileSync(join(f.root, "scratch", "plancheck-j7", "dispatch.json"), "{}"); return f.run().steps.find((s) => s.id === "gate-1").grade === "verified"; });
    t("a cross-review receipt for this worktree makes the independent inspection verified", () => { const f = fixture(); mkdirSync(join(f.root, "scratch", "xr"), { recursive: true }); writeFileSync(join(f.root, "scratch", "xr", "cross-review-dispatch.json"), JSON.stringify({ ok: true, cwd: f.repo })); return f.run().steps.find((s) => s.id === "independent").grade === "verified"; });
    t("an unfilled template result line is no result", () => resultLine("**result:** <pass | fail> · **head:** `<full sha>`") === null && resultLine("result: pass · head: `abc1234`").head === "abc1234");
    t("a gate 2 review that says fail is failed", () => { const f = fixture(); writeFileSync(f.files.gate2, `# J7: gate 2 review\n\n${f.mark("fail")}`); const r = f.run(); return st(r, "gate-2") === "failed" && r.where.includes("failed 1: JOB-7-GATE2-REVIEW.md says fail"); });
    t("a gate 2 review with no result line is not counted", () => { const f = fixture(); writeFileSync(f.files.gate2, "# J7: gate 2 review\n"); return st(f.run(), "gate-2") === "todo"; });
    t("a ledger with a FAIL row is failed; an UNTESTED row keeps it open", () => { const f = fixture(); const led = read(f.files.ledger); writeFileSync(f.files.ledger, led.replace("| PASS |", "| FAIL |")); const a = st(f.run(), "ledger"); writeFileSync(f.files.ledger, led.replace("| PASS |", "| UNTESTED |")); return a === "failed" && st(f.run(), "ledger") === "todo"; });

    // commits: the base, a repeat, outside the range, empty, merged in
    const taskRows = (f, c) => [`| T1 | first | 2 | ${f.c1} | JOB-7-WORK-ORDER-2-REVIEW.md | ✅ |`, `| T2 | second | 3 | ${c} | JOB-7-WORK-ORDER-3-REVIEW.md | ✅ |`, `| T3 | third | 4 | ${f.c3} | JOB-7-WORK-ORDER-4-REVIEW.md | ✅ |`];
    t("the base sha is not a task's commit", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, f.baseSha) })); const r = f.run(); return st(r, "task-T2") === "todo" && r.steps.find((s) => s.id === "task-T2").why === "its commit is the base sha" && r.tasks.done === 2 && r.percent === 75; });
    t("the same sha twice counts once", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, f.c1) })); const r = f.run(); return st(r, "task-T1") === "done" && st(r, "task-T2") === "todo" && r.steps.find((s) => s.id === "task-T2").why.includes("T1's"); });
    t("a sha outside base..branch is not counted", () => { const f = fixture(); g(f.repo, "checkout", "-q", "-b", "elsewhere", f.baseSha); const other = commit(f.repo, "o.txt", "o\n", "other"); g(f.repo, "checkout", "-q", "j7-work");
      writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, other) })); const r = f.run(); return st(r, "task-T2") === "todo" && r.steps.find((s) => s.id === "task-T2").why.includes("outside base..branch"); });
    t("a sha that is in no repo is not counted", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, "0123456789abcdef0123456789abcdef01234567") })); return st(f.run(), "task-T2") === "todo"; });
    t("a commit merged in from main is not the job's own", () => { const f = fixture(); g(f.repo, "checkout", "-q", "main"); const m = commit(f.repo, "m.txt", "m\n", "main moved"); g(f.repo, "checkout", "-q", "j7-work"); clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main");
      writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, m) })); const r = f.run({ gh: NOGH }); return st(r, "task-T2") === "todo" && r.steps.find((s) => s.id === "task-T2").why.includes("another branch") && r.repairs === 1; });
    t("an empty commit is not a task", () => { const f = fixture(); clock += 60; g(f.repo, "commit", "-q", "--allow-empty", "-m", "empty"); const e = g(f.repo, "rev-parse", "HEAD"); writeFileSync(f.jobPath, f.jobText({ rows: taskRows(f, e) })); const r = f.run({ gh: NOGH }); return st(r, "task-T2") === "todo" && r.repairs === 1; });
    t("a task with no commit yet is todo: two of three tasks is 30 of the build's 45", () => { const r = fixture({ twoTasks: true }).run(); return r.tasks.done === 2 && r.tasks.total === 3 && r.bands.find((b) => b.name === "build").done === 2 && r.percent === 75 && r.where.includes("task 2 of 3"); });

    // repairs, and the task list frozen at gate 1
    t("a commit no task claims shows as a repair, never in the denominator", () => { const f = fixture({ repair: true }); const r = f.run({ gh: NOGH }); return r.repairs === 1 && r.tasks.total === 3 && r.where.includes("build: task 3 of 3 (+1 repair)"); });
    t("a task row added after gate 1 does not move the denominator", () => { const f = fixture(); f.run(); const rows = [...taskRows(f, f.c2), "| T4 | later | 5 | | | ⬜ |"]; writeFileSync(f.jobPath, f.jobText({ rows })); const r = f.run();
      return r.tasks.total === 3 && r.tasks.added === 1 && r.percent === 90 && existsSync(join(f.root, "scratch", "progress", "J7.json")) && r.where.includes("+1 added after gate 1, not counted"); });
    t("before the builder copies the plan in, the tasks come from the plan's own table", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText({ rows: ["| T1 | | 2 (plan in force + T1) | | | ⬜ |"] })); const r = f.run(); return r.tasks.total === 3 && r.tasks.done === 0 && r.percent === 45; });

    // stale: the head moved after a check
    t("a new commit makes every head-bound check stale, and stale is not counted", () => { const f = fixture(); commit(f.repo, "late.txt", "l\n", "late fix"); const r = f.run({ state: { oid: f.headSha } });
      return ["gate-2", "lens", "independent", "ledger", "greptile", "ci"].every((id) => st(r, id) === "stale") && st(r, "pr") === "done" && r.counts.stale === 6 && r.percent < 75 && r.where.includes("stale 6"); });
    t("re-running the checks at the new head clears stale", () => { const f = fixture(); const h = commit(f.repo, "late.txt", "l\n", "late fix");
      for (const k of ["gate2", "lens", "indep", "greptile"]) writeFileSync(f.files[k], read(f.files[k]).replace(f.headSha, h)); writeFileSync(f.files.ledger, read(f.files.ledger).replace(f.headSha, h));
      const r = f.run({ state: { oid: h } }); return r.counts.stale === 0 && st(r, "ci") === "done"; });
    t("a later review of the new head carries gate 2 and the inspections; the ledger and CI stay stale", () => { const f = fixture(); const h = commit(f.repo, "late.txt", "l\n", "late fix");
      f.w(f.day2, "JOB-7-FIX-REVIEW-1.md", `# J7: fix review 1\n\n${f.mark("pass", h)}`); const r = f.run({ state: { oid: f.headSha } });
      return st(r, "gate-2") === "done" && st(r, "lens") === "done" && st(r, "independent") === "done" && st(r, "ledger") === "stale" && st(r, "greptile") === "stale" && st(r, "ci") === "stale"; });
    t("a record with no head line is judged by the sha it names, then by its time against the head commit's", () => { const f = fixture(); writeFileSync(f.files.gate2, "# J7: gate 2 review\n\nresult: pass\n");
      const old = new Date(1600000000 * 1000); utimesSync(f.files.gate2, old, old); for (const k of ["lens", "indep", "greptile", "r2", "r3", "r4"]) rmSync(f.files[k]);
      const a = st(f.run(), "gate-2"); const late = new Date((clock + 1000) * 1000); utimesSync(f.files.gate2, late, late); return a === "stale" && st(f.run(), "gate-2") === "done"; });
    t("bringing main into the branch is not the job's own commit: the checks stand, and only CI must be at the new head", () => { const f = fixture(); g(f.repo, "checkout", "-q", "main"); commit(f.repo, "m.txt", "m\n", "main moved"); g(f.repo, "checkout", "-q", "j7-work");
      clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main"); const r = f.run({ state: { oid: f.headSha } });
      return ["gate-2", "lens", "independent", "ledger", "greptile"].every((id) => st(r, id) === "done") && st(r, "ci") === "stale" && st(f.run(), "ci") === "done" && r.repairs === 0; });
    t("a fix review is a step once there is one: failed or without a result it is open, and carries nothing", () => { const f = fixture(); const h = commit(f.repo, "late.txt", "l\n", "late fix"), at = "JOB-7-FIX-REVIEW-1.md", before = ids(f.run()).includes("fix-review");
      f.w(f.day2, at, `# J7: fix review 1\n\nRange ${f.headSha}..${h}\n`); const a = f.run(); f.w(f.day2, at, `# J7: fix review 1\n\n${f.mark("fail", h)}`); const b = f.run(); f.w(f.day2, at, `# J7: fix review 1\n\n${f.mark("pass", h)}`); const c = f.run();
      return !before && st(a, "fix-review") === "todo" && st(a, "lens") === "stale" && st(b, "fix-review") === "failed" && st(b, "independent") === "stale" && st(c, "fix-review") === "done" && st(c, "lens") === "done"; });
    t("the last fix review counts, not an earlier one", () => { const f = fixture(); f.w(f.day2, "JOB-7-FIX-REVIEW-2.md", `# J7: fix review 2\n\n${f.mark("fail")}`); f.w(f.day2, "JOB-7-FIX-REVIEW-10.md", `# J7: fix review 10\n\n${f.mark()}`); return st(f.run(), "fix-review") === "done"; });
    t("a plan check whose result line is still the template's keeps gate 1 open", () => { const f = fixture(); writeFileSync(f.files.plan, read(f.files.plan).replace(/^result: pass$/m, "**result:** <pass | fail>")); const s = f.run().steps.find((x) => x.id === "gate-1"); return s.state === "todo" && /result line/.test(s.why); });
    const ledger = read(fixture().files.ledger), judged = (text) => { const L = readLedger(text); return L.failed ? "failed" : L.open ? "todo" : "done"; };
    t("a verdict with a slash in it counts; only the template's own choice is an unfilled one", () => { const put = (v) => ledger.replace("| PASS |", `| ${v} |`), is = (v) => judged(put(v));
      return ["FAIL (0/4)", "FAIL: 2 / 5 in src/auth.ts", "PASS (3/3) / FAIL (0/4)", "PASS on Windows / PASS on Mac / FAIL on Linux", "PASS on Windows/FAIL on Linux", "PASS (3/3), FAIL (0/4)", "PASS on Windows but FAIL on Linux"].every((v) => is(v) === "failed") && ["PASS (3/3) / UNTESTED (no Mac)", "PASS on Windows; UNTESTED on Mac", "PASS / FAIL", "PASS/FAIL"].every((v) => is(v) === "todo") && ["PARTIAL (2/3)", "UNTESTED (see a/b.ts)", "PASS / FAIL / UNTESTED / INCONCLUSIVE / PENDING (CI on the PR)"].every((v) => is(v) === "todo") && ["PASS (3/3)", "PASS (3 / 3)", "PASS on Windows / PASS on Linux", "PASS (it was a FAIL at base)", "PASS, nothing pending"].every((v) => is(v) === "done") && is("PASS (3/3) / PENDING (CI)") === "done" && readLedger(put("PASS (3/3) / PENDING (CI)")).pending === readLedger(ledger).pending + 1; });
    t("a page check with a FAIL in it counts too; its unfilled row doesn't", () => { const is = (v) => judged(`${ledger}\n| Page and what was driven | Result |\n|---|---|\n| /login | ${v} |\n`); return ["PASS on a phone / FAIL (0/4)", "PASS / FAIL (0/4)", "FAIL/PASS", "PASS / FAIL"].every((v) => is(v) === "failed") && is("PASS / FAIL / owed") === "done" && is("PASS") === "done"; });
    t("without a plan gate 1 says which file is missing, not that a line in it is", () => { const f = fixture(); rmSync(f.files.plan); const s = f.run().steps.find((x) => x.id === "gate-1"); return s.state === "todo" && s.why === "no JOB-7-PLAN.md"; });
    const CHECKED = ["gate-2", "lens", "independent", "ledger", "greptile"], all = (r, s) => CHECKED.every((id) => st(r, id) === s);
    const moved = (f, file = "m.txt", body = "m\n") => { g(f.repo, "checkout", "-q", "main"); commit(f.repo, file, body, "main moved"); g(f.repo, "checkout", "-q", "j7-work"); clock += 60; };
    t("another branch merged in is not main brought in: what was checked before it is stale", () => { const f = fixture(); g(f.repo, "checkout", "-q", "-b", "other", f.baseSha); commit(f.repo, "o.txt", "o\n", "nobody read this"); g(f.repo, "checkout", "-q", "j7-work"); clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "other"); return all(f.run(), "stale"); });
    t("code changed by hand inside the merge that brings main in is the job's own change", () => { const f = fixture(); moved(f); g(f.repo, "merge", "-q", "--no-ff", "--no-commit", "main"); writeFileSync(join(f.repo, "t1.txt"), "by hand\n"); g(f.repo, "commit", "-qam", "merge main"); return all(f.run(), "stale"); });
    t("a fork's own main is not the main the profile names", () => { const f = fixture(), up = g(f.repo, "rev-parse", "main"); moved(f); g(f.repo, "update-ref", "refs/remotes/origin/main", "main"); g(f.repo, "update-ref", "refs/remotes/upstream/main", up); g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "origin/main"); const at = join(f.root, "foreman", "REPO-PROFILE-demo.md"), was = read(at), a = all(f.run(), "done"); writeFileSync(at, was.replace("remote `origin`", "remote `upstream`")); const b = all(f.run(), "stale"); g(f.repo, "update-ref", "-d", "refs/remotes/upstream/main"); g(f.repo, "remote", "add", "upstream", "https://example.invalid/up.git"); const c = all(f.run(), "stale"); g(f.repo, "remote", "rename", "upstream", "other"); return a && b && c && all(f.run(), "stale"); });
    t("a git before 2.38 sees a change by hand in a merge too", () => { const old = () => ({ ok: false, out: "", said: "", status: 129 }), tip = (f) => g(f.repo, "rev-list", "--parents", "-n", "1", "HEAD").split(" "), f = fixture(), h = fixture(); moved(f); g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main"); moved(h); g(h.repo, "merge", "-q", "--no-ff", "--no-commit", "main"); writeFileSync(join(h.repo, "t1.txt"), "by hand\n"); g(h.repo, "commit", "-qam", "merge main");
      return byHand(f.repo, ...tip(f), old).length === 0 && byHand(f.repo, ...tip(f)).length === 0 && byHand(h.repo, ...tip(h), old).join() === "t1.txt" && byHand(h.repo, ...tip(h)).join() === "t1.txt"; });
    t("so is a conflict in the code, settled by hand", () => { const f = fixture(); moved(f, "t1.txt", "main's own\n"); try { g(f.repo, "merge", "-q", "--no-ff", "main"); return false; } catch { /* the conflict */ } writeFileSync(join(f.repo, "t1.txt"), "1\nmain's own\n"); g(f.repo, "commit", "-qam", "merge main"); return all(f.run(), "stale"); });
    t("a changelog settled by hand in that merge is not", () => { const f = fixture(), h = commit(f.repo, "CHANGELOG.md", "ours\n", "changelog"); for (const k of ["gate2", "lens", "indep", "greptile", "ledger"]) writeFileSync(f.files[k], read(f.files[k]).replace(f.headSha, h));
      moved(f, "CHANGELOG.md", "theirs\n"); try { g(f.repo, "merge", "-q", "--no-ff", "main"); return false; } catch { /* the conflict */ } writeFileSync(join(f.repo, "CHANGELOG.md"), "ours\ntheirs\n"); g(f.repo, "commit", "-qam", "merge main"); return all(f.run(), "done"); });
    t("of several base-vs-head lines the last one at the current head counts", () => { const f = fixture({ master: true }), h = commit(f.repo, "late.txt", "l\n", "late fix"), at = (n, sha) => `red-at-head-only ${n} at \`${sha}\``, is = (...l) => { writeFileSync(f.jobPath, f.jobText().replace("**Final head:** pending", l.join("\n"))); return st(f.run(), "base-vs-head"); };
      return is(at(0, f.headSha)) === "stale" && is(at(2, h), at(0, h), at(0, f.headSha)) === "done" && is(at(0, f.headSha), at(2, h)) === "failed" && (f.jobText = ((was) => (x = {}) => was({ ...x, bvhAt: h }))(f.jobText), is(at(0, f.headSha))) === "done"; });
    t("a missing paper is named with the job's own number", () => { const f = fixture(); rmSync(f.files.ledger); rmSync(f.files.indep); const why = (id) => f.run().steps.find((s) => s.id === id).why; return why("ledger") === "no JOB-7-ACCEPTANCE-LEDGER.md" && why("independent") === "no JOB-7-XREVIEW-ADJUDICATION.md"; });
    t("the profile is the one of the job's own product, however its path is written", () => { const f = fixture(), dir = join(f.root, "foreman"), own = read(join(dir, "REPO-PROFILE-demo.md")), not = (path) => own.replaceAll(f.repo, path).replace(/\| PR review bot \|[^|]*\|/, "| PR review bot | `none` |"), other = not(`${f.repo}-two`); ["-two", join("x", "api").slice(1), " old", ".git"].forEach((tail, k) => writeFileSync(join(dir, `REPO-PROFILE-a${k}.md`), not(f.repo + tail)));
      const got = () => readProfile(f.root, null, parseJob(read(f.jobPath))), asks = () => got().bot, ways = [f.repo, f.repo.replace(/\\/g, "/")]; if (process.platform === "win32") ways.push(`/${f.repo[0].toLowerCase()}${f.repo.slice(2).replace(/\\/g, "/")}`, f.repo.toLowerCase());
      return ways.every((w) => { writeFileSync(join(dir, "REPO-PROFILE-demo.md"), own.replaceAll(f.repo, w)); return ways.every((j) => { writeFileSync(f.jobPath, f.jobText().replaceAll(f.repo, j)); return asks() && basename(got().file) === "REPO-PROFILE-demo.md"; }); }) && (writeFileSync(join(dir, "REPO-PROFILE-demo.md"), own.replaceAll(f.repo, `${f.repo}-three`)), asks() && got().file === null) && (writeFileSync(join(dir, "REPO-PROFILE-demo.md"), other), !asks()); });
    t("a profile that only mentions the job's product never takes Greptile away", () => { const f = fixture(), at = (name, target, bot, more = "") => writeFileSync(join(f.root, "foreman", name), `| Field | Value |\n|---|---|\n| Target repo | \`${target}\`, remote \`origin\`, main branch \`main\` |\n| PR review bot | \`${bot}\` |\n${more}`), bot = () => readProfile(f.root, null, parseJob(read(f.jobPath))).bot; rmSync(join(f.root, "foreman", "REPO-PROFILE-demo.md"));
      at("REPO-PROFILE-api.md", `${f.repo}-api`, "none", `| Threat model | records repo \`${f.repo}\` is private, target repo \`${f.repo}-api\` is public |\n`); const one = bot(); at("REPO-PROFILE-web.md", f.repo, "Greptile"); const two = bot(); at("REPO-PROFILE-web.md", `${f.repo}-web`, "Greptile"); return one === false && two === true && bot() === true; });
    t("a small job's check for risky paths is read with the code it was made at", () => { const f = fixture({ quick: true }), is = (x) => { writeFileSync(f.jobPath, f.jobText().replace("SKIP (QUICK)", x)); return f.run().quick_check; };
      return [`<no risky path at <final head sha>, filled after gate 2>`, `not checked at ${f.headSha}`, `risky path .github/workflows/ci.yml at ${f.headSha}`].every((x) => is(`SKIP (QUICK), QUICK check: ${x}`) === "todo") && is(`SKIP (QUICK), QUICK check: no risky path at \`${f.c1}\``) === "stale" && is(`SKIP (QUICK), QUICK check: no risky path at ${f.headSha}`) === "done" && r0.quick_check === null; });
    t("a path as Git Bash writes it finds the product's repo", () => { if (process.platform !== "win32") return true; const f = fixture(), bash = `/${f.repo[0].toLowerCase()}${f.repo.slice(2).replace(/\\/g, "/")}`; writeFileSync(f.jobPath, f.jobText().replaceAll(f.repo, bash)); return f.run().head === f.headSha; });
    t("a master builder's base-vs-head at an older head is stale", () => { const f = fixture({ master: true }); commit(f.repo, "late.txt", "l\n", "late fix"); return st(f.run(), "base-vs-head") === "stale"; });

    // gh: the PR, CI, Greptile
    t("a red CI is failed, with its reason on the line", () => { const r = fixture().run({ state: { checks: [{ name: "unit", status: "COMPLETED", conclusion: "FAILURE" }] } }); return st(r, "ci") === "failed" && r.where.includes("failed 1: CI red: unit") && r.percent < 90; });
    t("a cancelled check is triage (todo), not failed, with its reason on the line", () => { const r = fixture().run({ state: { checks: [{ name: "unit", status: "COMPLETED", conclusion: "CANCELLED" }] } }); return st(r, "ci") === "todo" && r.counts.failed === 0 && r.steps.find((s) => s.id === "ci").why.startsWith("CI triage: unit cancelled"); });
    t("a check waiting for an approval is triage too", () => st(fixture().run({ state: { checks: [{ name: "deploy", status: "COMPLETED", conclusion: "ACTION_REQUIRED" }] } }), "ci") === "todo");
    t("a red check beside a cancelled one is still failed", () => st(fixture().run({ state: { checks: [{ name: "a", status: "COMPLETED", conclusion: "CANCELLED" }, { name: "b", status: "COMPLETED", conclusion: "FAILURE" }] } }), "ci") === "failed");
    t("a CI run still going is todo, not done", () =>st(fixture().run({ state: { checks: [{ name: "unit", status: "IN_PROGRESS", conclusion: "" }] } }), "ci") === "todo");
    t("a PR with no checks reported is not a green CI", () => st(fixture().run({ state: { checks: [] } }), "ci") === "todo");
    t("no gh: the PR and CI steps are unchecked, never counted, never a crash", () => { const r = fixture().run({ gh: () => null }); return st(r, "pr") === "unchecked" && st(r, "ci") === "unchecked" && r.counts.unchecked === 2 && r.percent === 84 && r.where.includes("unchecked 2"); });
    t("gh failing (offline) is unchecked too", () => { const r = fixture().run({ gh: () => ({ ok: false, out: "", err: "error connecting to api.github.com" }) }); return st(r, "pr") === "unchecked" && st(r, "ci") === "unchecked"; });
    t("gh saying there is no PR is a todo, not unchecked", () => { const r = fixture().run({ state: { none: true } }); return st(r, "pr") === "todo" && st(r, "ci") === "todo"; });
    t("a PR closed without merging is failed", () => st(fixture().run({ state: { pr: "CLOSED" } }), "pr") === "failed");
    t("Greptile's exit under 5/5 (routed findings, or the owner's word) is the step done", () => { const r = fixture({ greptileScore: "4/5, every open finding routed" }).run(); return st(r, "greptile") === "done" && r.steps.find((s) => s.id === "greptile").grade === "recorded"; });
    t("a Greptile round with no result line means the loop has not exited", () => { const f = fixture(); writeFileSync(f.files.greptile, "# J7: Greptile round 1 (f-greploop, on the open PR): adjudication\n\nScore 3/5.\n"); return st(f.run(), "greptile") === "todo"; });
    t("the latest Greptile round decides", () => { const f = fixture(); f.w(f.day2, "JOB-7-GREPTILE-2-ADJUDICATION.md", "# J7: Greptile round 2 (f-greploop, on the open PR): adjudication\n"); return st(f.run(), "greptile") === "todo"; });
    t("a Greptile review of this head on the PR makes the step verified", () => { const f = fixture(); return f.run({ state: { greptile: f.headSha } }).steps.find((s) => s.id === "greptile").grade === "verified"; });

    // older names, and day folders
    t("a job's records are found across day folders", () => dirname(full.files.r3) !== dirname(full.files.r4) && st(r0, "task-T2") === "done" && st(r0, "task-T3") === "done");
    t("another job's records in the same day folder are not this job's", () => { const f = fixture(); rmSync(f.files.gate2); f.w(f.day2, "JOB-70-GATE2-REVIEW.md", `# J70: gate 2 review\n\n${f.mark()}`); f.w(f.day2, "JOB-8-GATE2-REVIEW.md", `# J8: gate 2 review\n\n${f.mark()}`); return st(f.run(), "gate-2") === "todo"; });
    t("older names are still read: PLAN.md, SCOPING.md, GATE2-REVIEW.md, ADJUDICATION-*.md with this job in the heading", () => { const f = fixture();
      const mv = (k, name) => { const body = read(f.files[k]); rmSync(f.files[k]); f.w(dirname(f.files[k]), name, body); };
      mv("plan", "PLAN.md"); mv("scoping", "SCOPING.md"); mv("gate2", "GATE2-REVIEW.md"); mv("lens", "ADJUDICATION-LENS.md"); mv("indep", "ADJUDICATION-2.md");
      writeFileSync(f.jobPath, f.jobText().replace("JOB-7-PLAN.md", "PLAN.md")); const r = f.run(); return r.percent === 90; });
    t("a zero-padded J-number in a file name is this job's", () => { const f = fixture(); const body = read(f.files.gate2); rmSync(f.files.gate2); f.w(f.day2, "JOB-07-GATE2-REVIEW.md", body); return st(f.run(), "gate-2") === "done"; });

    // the merge, the archive and the end game
    const mergeIt = (f, squash) => { g(f.repo, "checkout", "-q", "main"); clock += 60; if (squash) { g(f.repo, "merge", "-q", "--squash", "j7-work"); g(f.repo, "commit", "-q", "-m", "J7 squashed"); } else g(f.repo, "merge", "-q", "--no-ff", "-m", "J7", "j7-work"); return g(f.repo, "rev-parse", "HEAD"); };
    const archive = (f, text) => { rmSync(f.jobPath); f.jobPath = join(f.root, "foreman", "completed-jobs", "2026-12", basename(f.jobPath)); writeFileSync(f.jobPath, text); };
    const lockText = (job, done) => ["# End game pending", `job: ${job}`, "", ...ENDGAME_STEPS.map((s) => `- [${done.includes(s) ? "x" : " "}] ${s}${done.includes(s) ? " · f.md" : ""}`)].join("\n") + "\n";
    t("merged: the job file's merge commit, once git finds it on main", () => { const f = fixture(); const m = mergeIt(f); const before = st(f.run({ gh: NOGH }), "merged"); writeFileSync(f.jobPath, f.jobText({ merge: m })); const r = f.run({ gh: NOGH }); return before === "todo" && st(r, "merged") === "done" && r.steps.find((s) => s.id === "merged").grade === "verified"; });
    t("a merge sha that is not on main is not a merge", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText({ merge: f.headSha })); return st(f.run({ gh: NOGH }), "merged") === "todo"; });
    t("after the merge, with the branch deleted, tasks are checked against the merge commit", () => { const f = fixture(); const m = mergeIt(f); g(f.repo, "branch", "-q", "-D", "j7-work"); writeFileSync(f.jobPath, f.jobText({ merge: m }));
      const r = f.run({ state: { pr: "MERGED", merge: m, oid: f.headSha } }); return r.tasks.done === 3 && r.head === f.headSha && st(r, "branch") === "done" && st(r, "merged") === "done" && r.percent === 91; });
    t("after a squash merge the job's own commits still count while the branch is here", () => { const f = fixture(); const m = mergeIt(f, true); writeFileSync(f.jobPath, f.jobText({ merge: m })); const r = f.run({ gh: NOGH }); return st(r, "merged") === "done" && r.tasks.done === 3; });
    // a repair of the job itself, after its merge: on a branch of its own from main, named in the job file
    const mend = (f, m, from = m) => { g(f.repo, "checkout", "-q", "-b", "j7-mend", from); clock += 60; const h = commit(f.repo, "t1.txt", "mended\n", "the repair"); const text = f.jobText; f.jobText = (x = {}) => text(x).replace("j7-work", "j7-mend"); writeFileSync(f.jobPath, f.jobText({ merge: m })); return h; };
    t("a repair after the merge, on the branch the job file names, is the job's work until it is merged too", () => { const f = fixture(), m = mergeIt(f), h = mend(f, m), r = f.run({ gh: NOGH }), why = (x, id) => x.steps.find((s) => s.id === id).why;
      if (!(r.head === h && r.repair === "j7-mend" && st(r, "merged") === "todo" && why(r, "merged") === "the repair on j7-mend is not merged yet" && r.tasks.done === 3 && r.repairs === 1 && all(r, "stale"))) return false;
      writeFileSync(join(dirname(f.files.lens), "JOB-7-FIX-REVIEW.md"), f.mark("pass", h)); const read1 = f.run({ gh: NOGH }); if (!(st(read1, "lens") === "done" && st(read1, "gate-2") === "done" && st(read1, "ledger") === "stale")) return false;
      g(f.repo, "checkout", "-q", "main"); g(f.repo, "merge", "-q", "--no-ff", "-m", "J7 repair", "j7-mend"); const m2 = g(f.repo, "rev-parse", "HEAD"), still = f.run({ gh: NOGH }); writeFileSync(f.jobPath, f.jobText({ merge: `${m}, the repair \`${m2}\`` })); g(f.repo, "branch", "-q", "-D", "j7-mend"); const now = f.run({ gh: NOGH });
      return still.repair === null && now.repair === null && now.head === h && st(now, "merged") === "done" && now.tasks.done === 3 && now.repairs === 1; });
    t("another commit named beside the merge is no second one", () => { const f = fixture(); g(f.repo, "checkout", "-q", "main"); g(f.repo, "checkout", "-q", "-b", "other"); commit(f.repo, "o.txt", "o\n", "another job"); g(f.repo, "checkout", "-q", "main"); g(f.repo, "merge", "-q", "--no-ff", "-m", "J6", "other"); const before = g(f.repo, "rev-parse", "HEAD"), m = mergeIt(f), is = (line) => { writeFileSync(f.jobPath, f.jobText({ merge: line })); const r = f.run({ gh: NOGH }); return st(r, "merged") === "done" && r.head === f.headSha && r.tasks.done === 3 && r.repairs === 0; };
      return is(m) && is(`${m} (main before it: ${before}, reviewed head ${f.headSha})`); });
    t("a branch that stayed behind, moved on with main, or only took main in is no repair, and a closed job has none", () => { const f = fixture(), m = mergeIt(f), at = (ref) => { g(f.repo, "update-ref", "refs/heads/j7-work", ref); const r = f.run({ gh: NOGH }); return r.repair === null && r.head === f.headSha && st(r, "merged") === "done"; }; writeFileSync(f.jobPath, f.jobText({ merge: m }));
      commit(f.repo, "m.txt", "m\n", "main moved"); const kept = at(f.headSha) && at(m) && at("main"); g(f.repo, "checkout", "-q", "-B", "j7-work", f.headSha); clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main"); const took = at("HEAD"); const own = commit(f.repo, "stray.txt", "s\n", "stray"), open = f.run({ gh: NOGH }).repair;
      archive(f, f.jobText({ merge: m })); const r = f.run({ gh: NOGH }); return kept && took && open === "j7-work" && r.repair === null && r.head === f.headSha && own !== f.headSha; });
    t("after a squash merge a repair's branch comes from main since then, and the one that was merged doesn't", () => { const f = fixture(), m = mergeIt(f, true); writeFileSync(f.jobPath, f.jobText({ merge: m })); const none = () => { const r = f.run({ gh: NOGH }); return r.repair === null && st(r, "merged") === "done"; }, old = none(); commit(f.repo, "m.txt", "m\n", "main moved"); g(f.repo, "checkout", "-q", "j7-work"); clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main"); const took = none();
      const h = mend(f, m), r = f.run({ gh: NOGH }); return old && took && r.repair === "j7-mend" && r.head === h && st(r, "merged") === "todo"; });
    t("a repair that was merged as one commit leaves the job's tasks as they were", () => { const f = fixture(), m = mergeIt(f), h = mend(f, m); g(f.repo, "checkout", "-q", "main"); commit(f.repo, "m.txt", "m\n", "another job's"); g(f.repo, "merge", "-q", "--squash", "j7-mend"); g(f.repo, "commit", "-q", "-m", "J7 repair"); writeFileSync(f.jobPath, f.jobText({ merge: `${m}, ${g(f.repo, "rev-parse", "HEAD")}` })); const r = f.run({ gh: NOGH }); return st(r, "merged") === "done" && r.repair === null && r.head === h && r.tasks.done === 3 && r.repairs === 1; });
    t("another branch whose name ends the same is not the job's, and what main has only here is main's", () => { const f = fixture(), m = mergeIt(f), is = () => { const r = f.run({ gh: NOGH }); return r.repair === null && r.head === f.headSha && st(r, "merged") === "done"; }; writeFileSync(f.jobPath, f.jobText({ merge: m })); g(f.repo, "remote", "add", "origin", f.repo); g(f.repo, "update-ref", "refs/remotes/origin/main", m);
      commit(f.repo, "r.txt", "r\n", "records, not pushed yet"); g(f.repo, "checkout", "-q", "j7-work"); clock += 60; g(f.repo, "merge", "-q", "--no-ff", "-m", "merge main", "main"); const took = is(); g(f.repo, "checkout", "-q", "-b", "x", f.baseSha); const other = commit(f.repo, "x.txt", "x\n", "somebody else's"); g(f.repo, "branch", "-q", "-D", "j7-work"); g(f.repo, "update-ref", "refs/remotes/origin/feat/j7-work", other); const named = is(); g(f.repo, "update-ref", "refs/remotes/origin/j7-work", other); return took && named && f.run({ gh: NOGH }).repair === "j7-work"; });
    t("archived with the end game open: each tick is a step", () => { const f = fixture(); const m = mergeIt(f); archive(f, f.jobText({ merge: m })); writeFileSync(join(f.root, "foreman", "ENDGAME-PENDING.md"), lockText("17", ["dev-report", "next-ticket-decision"]));
      const r = f.run(); return st(r, "archived") === "done" && st(r, "endgame-dev-report") === "done" && st(r, "endgame-board") === "todo" && r.percent === 95 && r.state === "running"; });
    t("after the merge come the sign-off, the end game step by step, and then nothing", () => { const f = fixture(), m = mergeIt(f), next = () => { const [n] = f.run().next; return n ? `${n.what} | ${n.by}` : null; }, lock = (...done) => writeFileSync(join(f.root, "foreman", "ENDGAME-PENDING.md"), lockText("17", done));
      writeFileSync(f.jobPath, f.jobText({ merge: m })); const a = next(); archive(f, f.jobText({ merge: m })); lock(); const b = next(); lock("dev-report", "next-ticket-decision", "ground-investigation"); const c = next(); rmSync(join(f.root, "foreman", "ENDGAME-PENDING.md"));
      return a === "the sign-off | /f-signoff" && b === "the dev report | /f-signoff" && c === "the job's close on the board | /f-board" && next() === null && (rmSync(f.files.lens), next() === null); });   // an old gap in a closed job is no next step
    t("archived and the end-game lock cleared: 100", () => { const f = fixture(); const m = mergeIt(f); g(f.repo, "branch", "-q", "-D", "j7-work"); archive(f, f.jobText({ merge: m })); const r = f.run({ gh: NOGH });
      return r.percent === 100 && r.state === "closed" && r.where === "where: J7, board 17 · closed · 100% as of 14:02 (archived, end game cleared)"; });
    t("a lane's lock for this job keeps it under 100; another job's lock does not", () => { const f = fixture(); const m = mergeIt(f); archive(f, f.jobText({ merge: m })); writeFileSync(join(f.root, "foreman", "ENDGAME-PENDING-A.md"), lockText("17", [])); const a = f.run().percent;
      writeFileSync(join(f.root, "foreman", "ENDGAME-PENDING-A.md"), lockText("18", [])); return a < 100 && f.run().percent === 100; });
    t("archived before the end game opens, board not yet closed: under 100", () => { const f = fixture(); const m = mergeIt(f); archive(f, f.jobText({ merge: m }));
      const bp = join(f.root, "foreman", "projects", "demo"); mkdirSync(bp, { recursive: true }); writeFileSync(join(bp, "BOARD.json"), JSON.stringify({ jobs: [{ id: "17", run: "J7", state: "in-progress" }] }));
      const a = f.run({ gh: NOGH }); writeFileSync(join(bp, "BOARD.json"), JSON.stringify({ jobs: [{ id: "17", run: "J7", state: "merged" }] }));
      const b = f.run({ gh: NOGH }); return a.percent < 100 && a.state === "running" && st(a, "endgame-board") === "todo" && b.percent === 100; });
    t("not archived is never 100, even with every step before it done", () => { const f = fixture(); const m = mergeIt(f); writeFileSync(f.jobPath, f.jobText({ merge: m })); const r = f.run(); return r.percent === 91 && r.state === "running"; });
    t("the job file is found in completed-jobs by its J-number, and another J-number is not it", () => { const f = fixture(); archive(f, f.jobText()); return findJob(f.root, 7).archived === true && findJob(f.root, 8) === null; });

    t("every end-game step ticked but the lock not cleared is 99, not 100", () => { const f = fixture(); const m = mergeIt(f); archive(f, f.jobText({ merge: m })); writeFileSync(join(f.root, "foreman", "ENDGAME-PENDING.md"), lockText("17", ENDGAME_STEPS));
      const r = f.run(); return r.steps.every((s) => s.state === "done") && r.percent === 99 && r.state === "running"; });
    t("the base sha, or a commit before it, is never the merge", () => { const f = fixture(); mergeIt(f); writeFileSync(f.jobPath, f.jobText({ merge: f.baseSha })); return st(f.run({ gh: NOGH }), "merged") === "todo"; });
    t("a PR that is not this job's branch is not read: unchecked", () => { const r = fixture().run({ state: { branch: "someone-elses" } }); return st(r, "pr") === "unchecked" && st(r, "ci") === "unchecked" && r.steps.find((s) => s.id === "pr").why.includes("is not the branch j7-work"); });
    t("a records repo that is a git repo without the base sha is not the product's: unchecked", () => { const f = fixture(); execFileSync("git", ["init", "-q", f.root], { stdio: "ignore" });
      writeFileSync(f.jobPath, f.jobText().replace(/\*\*Target repo:\*\*[^\n]*/, "**Target repo:** /nowhere · **Worktree:** /nowhere · **Branch:** j7-work")); const r = f.run();
      return r.repo === null && st(r, "branch") === "unchecked" && st(r, "task-T1") === "unchecked" && st(r, "pr") === "unchecked" && st(r, "merged") === "todo"; });
    t("--target names the product repo when the job file's paths are not on this machine", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText().replace(/\*\*Target repo:\*\*[^\n]*/, "**Target repo:** /nowhere · **Worktree:** /nowhere · **Branch:** j7-work"));
      const r = compute({ root: f.root, n: 7, target: f.repo, gh: NOGH, now: NOW }); return st(r, "branch") === "done" && r.tasks.done === 3; });
    t("a blank non-functional row keeps the ledger open; an unfilled page check table does not", () => { const f = fixture(); const led = read(f.files.ledger);
      writeFileSync(f.files.ledger, led + "\n| Screen and what was done | Result | Achieved mode | Evidence |\n|---|---|---|---|\n| `<page>` | PASS / FAIL / owed | live check | x |\n"); const a = st(f.run(), "ledger");
      writeFileSync(f.files.ledger, led + "\n| Check | Result | Evidence or why not touched |\n|---|---|---|\n| Speed | | |\n"); return a === "done" && st(f.run(), "ledger") === "todo"; });

    // a halt on the board
    t("a halt recorded on the board shows as stopped, with its reason", () => { const f = fixture(); mkdirSync(join(f.root, "foreman", "projects", "demo"), { recursive: true });
      writeFileSync(join(f.root, "foreman", "projects", "demo", "BOARD.json"), JSON.stringify({ jobs: [{ id: "17", run: "J7", state: "open", notes: ["HALTED in J7: repair budget spent"] }] }));
      const r = f.run(); return r.state === "stopped" && r.where.includes("· stopped: repair budget spent ·"); });

    // the command line, progress.js, the status block
    const cli = (...a) => { try { return { code: 0, out: execFileSync(process.execPath, [SELF, ...a], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, TOPPING_PROGRESS_NO_GH: "1" } }) }; } catch (e) { return { code: e.status, out: String(e.stdout || "") + String(e.stderr || "") }; } };
    const cf = fixture();
    t("the command prints the line for the status block, and under it what comes next with what does it", () => { const r = cli("J7", "--root", cf.root); return r.code === 0 && /^where: J7, board 17 · build: task 3 of 3 · 84% as of \d\d:\d\d \(verified 4, recorded 10, unchecked 2\)\nnext: the pull request with CI green at its head, then the 1 PENDING row of the acceptance ledger, then the merge, with METHOD\.md §10\n$/.test(r.out); });
    t("a job that is halted on its board has no next step but what settles that", () => { const f = fixture(), at = join(f.root, "foreman", "projects", "demo"); mkdirSync(at, { recursive: true }); writeFileSync(join(at, "BOARD.json"), JSON.stringify({ jobs: [{ id: "17", run: "J7", state: "open", notes: ["HALTED in J7: repair budget spent"] }] }));
      return cli("J7", "--root", f.root).out.endsWith("\nnext: what settles the halt on the board (repair budget spent)\n"); });
    t("a job file's number is read with ticks or as Run, and a board's with its project before it", () => { const a = parseJob("# Job 45a\n\n**J-number:** `J72` · **Board:** `demo/45a`"), b = parseJob("**Run:** `J8` · **Board:** 05 (its place)"); return a.n === 72 && a.board === "45a" && b.n === 8 && b.board === "05"; });
    t("with several products, the check of the job's own counts, and where that can't be told, any of them", () => { const f = fixture(), at = (name) => join(f.root, "foreman", name), row = (target, v) => `| Field | Value |\n|---|---|\n| Target repo | \`${target}\` |\n| Framework check | ${v} |\n`, reads = () => f.run().framework_check;
      writeFileSync(at("REPO-PROFILE-demo.md"), row(f.repo, "`/own`")); writeFileSync(at("REPO-PROFILE-a.md"), row("/srv/other", "`/other`")); const own = reads(); writeFileSync(at("REPO-PROFILE-demo.md"), row(`${f.repo.replace(/\\/g, "/")}/.`, "`/own`")); const dot = reads(); writeFileSync(at("REPO-PROFILE-demo.md"), row(f.repo, "none")); const no = reads(); writeFileSync(at("REPO-PROFILE-demo.md"), row("/srv/third", "none")); const any = reads();
      return own === "/own" && dot === "/own" && no === null && any === "/other"; });
    t("a paper that fell behind is what comes next, with the reason", () => { const f = fixture(); writeFileSync(f.files.lens, read(f.files.lens).replace("pass", "fail")); return / \(verified \d+, recorded \d+, failed 1: [^\n]*\)\nnext: the lens inspection, with \/f-inspect \(failed: JOB-7-LENS-ADJUDICATION\.md says fail\)\n$/.test(cli("J7", "--root", f.root).out); });
    t("--json prints the whole result", () => { const r = cli("J7", "--root", cf.root, "--json"); const j = JSON.parse(r.out); return j.percent === 84 && j.steps.length === 23 && j.head === cf.headSha; });
    t("--write writes progress.js with the head, the time and the steps, and it loads as a plain script", () => { const out = join(cf.root, "foreman", "projects", "demo"); const r = cli("J7", "--root", cf.root, "--write", out);
      const src = read(join(out, "progress.js")); const window = {}; vm.runInNewContext(src, { window });
      const p = window.TOPPING_PROGRESS; return r.code === 0 && src.startsWith("window.TOPPING_PROGRESS = ") && p.job === "J7" && p.head === cf.headSha && !Number.isNaN(Date.parse(p.time)) && p.steps.length === 23 && p.percent === 84 && !("job_file" in p) && !/fetch|XMLHttpRequest/.test(src); });
    t("progress.js carries every field the board page reads (render_board.py, PROGRESS_JS)", () => { const p = JSON.parse(progressJs(r0).replace(/^window\.TOPPING_PROGRESS = /, "").replace(/;\n$/, ""));
      return ["job", "bar", "percent", "label", "time", "as_of", "tasks", "repairs", "counts", "bands", "steps", "stopped"].every((k) => k in p)
        && p.steps.every((s) => ["id", "band", "label", "state", "why"].every((k) => k in s)) && p.bands.every((b) => ["name", "weight", "of"].every((k) => k in b)); });
    t("a J-number with no job file exits 1", () => cli("J99", "--root", cf.root).code === 1);
    t("bad usage exits 2", () => cli("seven", "--root", cf.root).code === 2 && cli("J7", "--root").code === 2 && cli().code === 2);
    t("a records repo with no git repo for the job: unchecked, not a crash", () => { const f = fixture(); writeFileSync(f.jobPath, f.jobText().replace(/\*\*Target repo:\*\*[^\n]*/, "**Target repo:** /nowhere · **Worktree:** /nowhere · **Branch:** j7-work"));
      const r = compute({ root: join(f.root, "work-sessions", ".."), n: 7, gh: () => null, now: NOW }); return st(r, "branch") === "unchecked" && st(r, "task-T1") === "unchecked" && r.percent > 0; });
    const tpl = [join(dirname(SELF), "..", "..", "templates", "J-STATUS.md"), join(dirname(SELF), "..", "..", "..", "foreman", "method", "templates", "J-STATUS.md")].find((p) => existsSync(p));
    if (tpl) t("the status block is still its heading plus five lines", () => { const block = /```\n(f-status\n[\s\S]*?)```/.exec(read(tpl))[1].trimEnd().split("\n"); return block.length === 6 && block.slice(1).map((l) => l.split(":")[0]).join() === "where,done,state,owed,next"; });
    t("the bands add up to 100", () => BANDS.reduce((s, b) => s + b[1], 0) === 100);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
  const failed = results.filter(([ok]) => !ok);
  for (const [ok, name] of results) if (!ok) console.log(`FAIL  ${name}`);
  console.log(`progress self-test: ${results.length - failed.length}/${results.length} passed`);
  process.exit(failed.length ? 1 : 0);
}

// ---------------------------------------------------------------- command line

function arg(name, argv) {
  const flag = `--${name}`;
  const at = argv.flatMap((a, i) => (a === flag ? [i] : []));
  if (at.length === 0) return undefined;
  if (at.length > 1) throw new Usage(`${flag} was supplied ${at.length} times`);
  const v = argv[at[0] + 1];
  if (v === undefined || v === "" || v.startsWith("--")) throw new Usage(`${flag} needs a non-empty value`);
  return v;
}

function main(argv) {
  if (argv.includes("--self-test")) return selfTest();
  try {
    const m = /^J?(\d+)$/i.exec(argv[0] || "");
    if (!m || !/^j/i.test(argv[0])) throw new Usage("usage: progress.mjs J<N> --root <records repo> [--target <repo>] [--profile <file>] [--json] [--write <dir>]");
    const root = resolve(arg("root", argv) || ".");
    if (!existsSync(join(root, "foreman"))) throw new Usage(`${root} has no foreman/ folder: pass the records repo with --root`);
    const result = compute({ root, n: Number(m[1]), target: arg("target", argv), profile: arg("profile", argv) });
    const dir = arg("write", argv);
    if (dir) writeProgress(resolve(dir), result);
    console.log(argv.includes("--json") ? JSON.stringify(result, null, 1) : [result.where, ...(result.next?.length ? [nextLine(result)] : [])].join("\n"));
  } catch (e) {
    if (e instanceof Usage) { console.error(`progress: ${e.message}`); process.exit(2); }
    if (e instanceof NotFound) { console.error(`progress: ${e.message}`); process.exit(1); }
    console.error(`progress: ${e && e.stack ? e.stack : e}`);
    process.exit(3);
  }
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(process.argv[1]) === realpathSync(SELF); } catch { return false; } })();
if (isMain) main(process.argv.slice(2));
