#!/usr/bin/env node
/**
 * audit-due.mjs: is the whole-codebase audit (/f-audit) due?
 *
 *   node audit-due.mjs --records <records root> --repo <target repo> [--threshold <n>] [--main <remote>/<main>] [--no-fetch]
 *   node audit-due.mjs --self-test
 *
 * It counts the build jobs merged since the last audit and prints two lines: the result, and the line
 * templates/NEXT-HEADS.md takes as it is.
 *
 *   AUDIT DUE <n> jobs since <date>            (or "since the start (no audit yet)")
 *   Audit: due (<n> jobs since <date>)
 *
 *   AUDIT NOT DUE <n>/<threshold>
 *   Audit: not due (<n>/<threshold>)
 *
 *   AUDIT OVERDUE <n> jobs                     (a third line, at one and a half times the threshold: 150 at the default)
 *
 * The last audit is read from the run records, <records>/foreman/audits/AUDIT-*.md: only finished ones (they hold
 * the line "phase: 7 done", read through list or bold dressing), and among those the one whose "pinned: <sha> <date>" first line names a commit that is
 * not an ancestor of another's. Never by file name. With no finished audit, the audit is due.
 *
 * A job counts when: its board (<records>/foreman/projects/<slug>/BOARD.json) is not an audit board (no project.audit);
 * it is a merged build job; its merge sha is a commit in the target repo (a sha git doesn't have belongs to
 * another product's board and is left out); that commit is on <remote>/<main> now (others are printed as
 * "skipped: not on main <n>"); and it is not an ancestor of the last audit's pin. Each merge counts once, by its
 * full sha. No dates are needed, so squash merges and merge commits count the same way.
 *
 * Git errors are errors (RULES.md rule 12): it fetches first (unless --no-fetch), and a failed fetch, a shallow
 * clone, an ambiguous short sha, a pin git can't find or any other git failure stops it with the reason. None of
 * them is ever read as "another product" or "not due". A records root with no foreman/projects folder is an error
 * too (a wrong --records would otherwise count nothing). In lane mode run snippets/board_pull.sh first.
 * The error line holds no angle brackets, so it can be pasted after "Audit: not checked: " as it is.
 *
 * --main defaults to origin/main: pass the repo profile's <remote>/<main> when it is another.
 * --threshold defaults to 100 (the repo profile's "Audit every" row; an install not yet upgraded has no row).
 * Exit codes: 0 ok (due or not due) · 2 bad usage · 3 error (git or file failure).
 */
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

class Usage extends Error {}
export const DEFAULT_THRESHOLD = 100;
const SHA = /^[0-9a-f]{7,40}$/i;

function arg(name, fallback, argv) {
  const flag = `--${name}`;
  const at = argv.flatMap((a, i) => (a === flag ? [i] : []));
  if (at.length === 0) return fallback;
  if (at.length > 1) throw new Usage(`${flag} was supplied ${at.length} times`);
  const v = argv[at[0] + 1];
  if (v === undefined || v === "" || v.startsWith("--")) throw new Usage(`${flag} needs a non-empty value`);
  return v;
}

/** Pure. A run record's text -> {finished, pin, date}. The pin is its first line, "pinned: <sha> <date>". */
export function readRecord(text) {
  const first = String(text || "").split(/\r?\n/)[0] || "";
  const m = /^pinned:\s+([0-9a-f]{7,40})\s+(\d{4}-\d{2}-\d{2})\s*$/i.exec(first);
  // the phase line, read through a list marker, a quote mark, bold or code dressing: "- phase: 7 done", "**phase: 7 done**"
  return { finished: /^[\s>*_`-]*phase:[\s*_`]*7 done[\s*_`.]*$/m.test(text || ""), pin: m ? m[1] : null, date: m ? m[2] : null };
}

/** Pure. The merge shas a board contributes: merged build jobs of a board that is not an audit board. */
export function boardMerges(board) {
  if (!board || typeof board !== "object" || !Array.isArray(board.jobs)) throw new Error("not a board (no jobs list)");
  if ((board.project || {}).audit) return [];
  return board.jobs.filter((j) => j && (j.kind || "build") === "build" && j.state === "merged" && typeof j.merge === "string" && SHA.test(j.merge)).map((j) => j.merge);
}

function gitRunner(repo) {
  const env = { ...process.env, GIT_PAGER: "cat", GIT_TERMINAL_PROMPT: "0" };
  const run = (args, input) => spawnSync("git", ["--no-pager", "-C", repo, ...args], { encoding: "utf8", env, input, maxBuffer: 1 << 29 });
  const ok = (args, input) => {
    const r = run(args, input);
    if (r.error) throw new Error(`git did not start: ${r.error.message}`);
    if (r.status !== 0) throw new Error(`git ${args.slice(0, 2).join(" ")} failed (exit ${r.status}) in ${repo}: ${String(r.stderr).trim().split("\n")[0]}`);
    return r.stdout;
  };
  // 0 -> true, 1 -> false, anything else is an error (never read as "not an ancestor")
  const isAncestor = (a, b) => {
    const r = run(["merge-base", "--is-ancestor", a, b]);
    if (r.error) throw new Error(`git did not start: ${r.error.message}`);
    if (r.status === 0) return true;
    if (r.status === 1) return false;
    throw new Error(`git merge-base --is-ancestor ${a.slice(0, 12)} ${b.slice(0, 12)} failed (exit ${r.status}) in ${repo}: ${String(r.stderr).trim().split("\n")[0]}`);
  };
  /** Every commit reachable from `tip` and from none of `not`, as a set of full shas: one git call, whatever the
   *  number of jobs asked about afterwards. */
  const reachable = (tip, not = []) => new Set(ok(["rev-list", tip, ...not.map((x) => `^${x}`)]).split(/\r?\n/).filter(Boolean));
  /** Every name in one `git cat-file --batch-check`: full sha for a commit, null for an object git doesn't have.
   *  An ambiguous short sha, or a name that is not a commit, is an error. The bare sha is asked for, never
   *  `<sha>^{commit}`: git answers "missing" for an ambiguous sha written that way. */
  const resolveAll = (names) => {
    if (!names.length) return new Map();
    const lines = ok(["cat-file", "--batch-check"], `${names.join("\n")}\n`).split(/\r?\n/).filter(Boolean);
    if (lines.length !== names.length) throw new Error(`git cat-file answered ${lines.length} lines for ${names.length} shas in ${repo}`);
    const out = new Map();
    names.forEach((n, i) => {
      const l = lines[i];
      if (/ missing$/.test(l)) out.set(n, null);
      else if (/ ambiguous$/.test(l)) throw new Error(`the short sha ${n} is ambiguous in ${repo}: record the full sha`);
      else if (/^[0-9a-f]{40,64} commit \d+$/.test(l)) out.set(n, l.split(" ")[0]);
      else throw new Error(`git cat-file could not place ${n} in ${repo}: ${l}`);
    });
    return out;
  };
  return { ok, isAncestor, resolveAll, reachable };
}

/**
 * The count. Returns {due, n, threshold, overdue, since, pin, skipped, otherProducts, boards, unfinished}.
 * Throws on any git or file failure.
 */
export function auditDue({ records, repo, threshold = DEFAULT_THRESHOLD, main = "origin/main", fetch = true }) {
  const git = gitRunner(repo);
  if (git.ok(["rev-parse", "--is-shallow-repository"]).trim() === "true")
    throw new Error(`${repo} is a shallow clone: commits it lacks would read as another product's. Fetch the full history first (git fetch --unshallow)`);
  if (fetch) git.ok(["fetch", "--quiet", main.split("/")[0]]);
  const mainSha = git.ok(["rev-parse", "--verify", `${main}^{commit}`]).trim();

  // the last finished audit: the pin that is not an ancestor of another's
  const dir = join(records, "foreman", "audits");
  const recs = [];
  let unfinished = 0;
  for (const name of existsSync(dir) ? readdirSync(dir).filter((f) => /^AUDIT-.*\.md$/.test(f)).sort() : []) {
    const r = readRecord(readFileSync(join(dir, name), "utf8"));
    if (!r.finished) { unfinished++; continue; }
    if (!r.pin) throw new Error(`foreman/audits/${name} is finished but its first line is not "pinned: ", the full sha, a space and the date (YYYY-MM-DD)`);
    recs.push({ name, ...r });
  }
  const pins = git.resolveAll(recs.map((r) => r.pin));
  for (const r of recs) {
    r.full = pins.get(r.pin);
    if (!r.full) throw new Error(`foreman/audits/${r.name} is pinned at ${r.pin}, which is not a commit in ${repo}`);
  }
  const lastOnes = recs.filter((r) => !recs.some((o) => o.full !== r.full && git.isAncestor(r.full, o.full)));
  if (new Set(lastOnes.map((r) => r.full)).size > 1)
    throw new Error(`the audit pins ${lastOnes.map((r) => `${r.full.slice(0, 12)} (${r.name})`).join(" and ")} are not on one line of history: can't tell which audit was last`);
  const last = lastOnes[lastOnes.length - 1] || null;

  // the merges since
  const projects = join(records, "foreman", "projects");
  if (!existsSync(projects)) throw new Error(`${projects} is missing: --records must be the records root, the folder that holds foreman/projects. Nothing was counted`);
  const shas = [];
  let boards = 0;
  for (const slug of readdirSync(projects).sort()) {
    const file = join(projects, slug, "BOARD.json");
    if (!existsSync(file)) continue;
    let board;
    try { board = JSON.parse(readFileSync(file, "utf8")); } catch (e) { throw new Error(`foreman/projects/${slug}/BOARD.json is not valid JSON: ${e.message}`); }
    try { shas.push(...boardMerges(board)); } catch (e) { throw new Error(`foreman/projects/${slug}/BOARD.json: ${e.message}`); }
    boards++;
  }
  const resolved = git.resolveAll([...new Set(shas)]);
  const full = new Set(), other = new Set();
  for (const [name, sha] of resolved) (sha ? full : other).add(sha || name);
  // two git calls for the whole count, not two per job: what is on main, and what is on main and not behind the pin
  const onMain = git.reachable(mainSha), sincePin = last ? git.reachable(mainSha, [last.full]) : onMain;
  let n = 0, skipped = 0;
  for (const sha of full) {
    if (!onMain.has(sha)) { skipped++; continue; }
    if (sincePin.has(sha)) n++;
  }
  return { due: !last || n >= threshold, n, threshold, overdue: n >= Math.ceil(threshold * 1.5), since: last ? last.date : null, pin: last ? last.full : null,
    skipped, otherProducts: other.size, boards, unfinished };
}

/** Pure. The lines to print for a result. */
export function lines(r) {
  const out = [];
  if (r.skipped) out.push(`skipped: not on main ${r.skipped}`);
  if (r.otherProducts) out.push(`left out: ${r.otherProducts} merge(s) that are not commits in this repo (another product's boards)`);
  if (r.unfinished) out.push(`ignored: ${r.unfinished} unfinished audit record(s) (no "phase: 7 done")`);
  const since = r.since || "the start (no audit yet)";
  if (r.due) out.push(`AUDIT DUE ${r.n} jobs since ${since}`, `Audit: due (${r.n} jobs since ${since})`);
  else out.push(`AUDIT NOT DUE ${r.n}/${r.threshold}`, `Audit: not due (${r.n}/${r.threshold})`);
  if (r.overdue) out.push(`AUDIT OVERDUE ${r.n} jobs`);
  return out;
}

/** Pure. An error as one line that can be pasted after "Audit: not checked: ": no angle brackets (the end game
 *  reads them as an unfilled template slot), no line break, at most 300 characters. */
export function errorLine(message) {
  return String(message).replace(/[<>]/g, "'").replace(/\s+/g, " ").trim().slice(0, 300);
}

function selfTest() {
  const root = mkdtempSync(join(tmpdir(), "audit-due-"));
  const results = [];
  const t = (name, fn) => { let ok; try { ok = fn() !== false; } catch (e) { ok = false; name += ` (${e.message})`; } results.push([ok, name]); };
  const errs = (fn, re) => { try { fn(); return false; } catch (e) { return !(e instanceof Usage) && re.test(e.message); } };
  try {
    const repo = join(root, "repo"), other = join(root, "other"), records = join(root, "records");
    const gitIn = (dir) => (...a) => execFileSync("git", ["-C", dir, ...a], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
    const init = (dir) => { mkdirSync(dir, { recursive: true }); const g = gitIn(dir); g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("config", "commit.gpgsign", "false"); return g; };
    const g = init(repo), go = init(other);
    let k = 0;
    const commit = (gg, dir, msg) => { writeFileSync(join(dir, `f${++k}.txt`), msg); gg("add", "-A"); gg("commit", "-q", "-m", msg); return gg("rev-parse", "HEAD"); };
    const m1 = commit(g, repo, "job 1"), m2 = commit(g, repo, "job 2");
    const pinA = commit(g, repo, "the first audit's pin");
    const m3 = commit(g, repo, "job 3"), m4 = commit(g, repo, "job 4");
    g("checkout", "-q", "-b", "side"); const offMain = commit(g, repo, "a job merged to a branch that never reached main"); g("checkout", "-q", "main");
    const foreign = commit(go, other, "another product's job");
    const board = (slug, jobs, project = {}) => { mkdirSync(join(records, "foreman", "projects", slug), { recursive: true }); writeFileSync(join(records, "foreman", "projects", slug, "BOARD.json"), JSON.stringify({ schema: 1, project: { title: slug, ...project }, jobs })); };
    const job = (id, merge, extra = {}) => ({ id, kind: "build", state: "merged", merge, pr: "#1", run: "J1", ...extra });
    const record = (name, text) => { mkdirSync(join(records, "foreman", "audits"), { recursive: true }); writeFileSync(join(records, "foreman", "audits", name), text); };
    const run = (o = {}) => auditDue({ records, repo, main: "main", fetch: false, ...o });
    const cli = (...a) => spawnSync(process.execPath, [fileURLToPath(import.meta.url), ...a], { encoding: "utf8" });

    board("first", [job("01", m1), job("02", m2.slice(0, 9)), job("03", m3), { id: "04", kind: "build", state: "open" }, { id: "05", kind: "decision", state: "resolved" }]);
    t("no audit yet: due at once, whatever the count", () => { const r = run(); return r.due && r.n === 3 && r.since === null && lines(r).includes("AUDIT DUE 3 jobs since the start (no audit yet)") && lines(r).includes("Audit: due (3 jobs since the start (no audit yet))"); });
    record("AUDIT-2026-10-01.md", `pinned: ${pinA} 2026-10-01\n\nphase: 0 done\nphase: 7 done\n`);
    t("merges before the pin are excluded", () => { const r = run({ threshold: 2 }); return r.n === 1 && !r.due && r.since === "2026-10-01" && lines(r).join("|") === "AUDIT NOT DUE 1/2|Audit: not due (1/2)"; });
    t("at the threshold it is due, with the last audit's date", () => { const r = run({ threshold: 1 }); return r.due && lines(r).includes("AUDIT DUE 1 jobs since 2026-10-01") && lines(r).includes("AUDIT OVERDUE 1 jobs") === false; });
    board("audit-board", [job("a1", m4)], { audit: "foreman/audits/AUDIT-2026-10-01.md" });
    t("jobs on an audit board don't count", () => run().n === 1);
    board("elsewhere", [job("x1", foreign), job("x2", "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef")]);
    t("another product's merges are left out, and said", () => { const r = run(); return r.n === 1 && r.otherProducts === 2 && lines(r).some((l) => l.startsWith("left out: 2 merge(s)")); });
    board("side", [job("s1", offMain)]);
    t("a merge that is not on main is skipped and counted", () => { const r = run(); return r.n === 1 && r.skipped === 1 && lines(r)[0] === "skipped: not on main 1"; });
    board("again", [job("04", m4), job("04b", m4.slice(0, 10)), job("03b", m3.slice(0, 8))]);
    t("short and full shas of one merge count once", () => run().n === 2);
    record("AUDIT-2026-11-01.md", `pinned: ${m4} 2026-11-01\n\nphase: 3 done\n`);
    t("an unfinished record is never the last audit", () => { const r = run(); return r.n === 2 && r.since === "2026-10-01" && r.unfinished === 1; });
    // two runs on one date: the second's file name sorts before the first's, so only ancestry picks the right one
    record("AUDIT-2026-11-01.md", `pinned: ${m3} 2026-11-01\n\nphase: 7 done\n`);
    record("AUDIT-2026-11-01-2.md", `pinned: ${m4} 2026-11-01\n\nphase: 7 done\n`);
    t("the second run of a day is chosen over the first, by ancestry and never by file name", () => {
      const names = readdirSync(join(records, "foreman", "audits")).sort();
      const r = run();
      return names.indexOf("AUDIT-2026-11-01-2.md") < names.indexOf("AUDIT-2026-11-01.md") && r.pin === m4 && r.n === 0 && !r.due;
    });
    t("overdue at one and a half times the threshold", () => { rmSync(join(records, "foreman", "audits"), { recursive: true }); const r = run({ threshold: 2 }); return r.n === 4 && r.overdue && lines(r).includes("AUDIT OVERDUE 4 jobs") && !run({ threshold: 3 }).overdue; });
    // errors stop it
    t("a git error stops it: a repo that isn't one", () => errs(() => auditDue({ records, repo: join(root, "nowhere"), main: "main", fetch: false }), /git/));
    t("a git error stops it: main can't be read", () => errs(() => run({ main: "origin/main" }), /rev-parse/));
    t("a git error stops it: the fetch fails", () => errs(() => auditDue({ records, repo, main: "origin/main" }), /fetch/));
    t("a git error stops it: a pin git doesn't have", () => { record("AUDIT-2026-12-01.md", `pinned: ${foreign} 2026-12-01\n\nphase: 7 done\n`); const ok = errs(() => run(), /not a commit in/); rmSync(join(records, "foreman", "audits", "AUDIT-2026-12-01.md")); return ok; });
    t("a finished record with no pinned line stops it", () => { record("AUDIT-2026-12-02.md", "# audit\n\nphase: 7 done\n"); const ok = errs(() => run(), /first line/); rmSync(join(records, "foreman", "audits", "AUDIT-2026-12-02.md")); return ok; });
    t("pins on two lines of history stop it", () => { const main2 = commit(g, repo, "main moves on"); record("AUDIT-a.md", `pinned: ${offMain} 2026-12-01\n\nphase: 7 done\n`); record("AUDIT-b.md", `pinned: ${main2} 2026-12-01\n\nphase: 7 done\n`); const ok = errs(() => run(), /not on one line/); rmSync(join(records, "foreman", "audits"), { recursive: true }); return ok; });
    t("an ambiguous short sha stops it", () => {
      // 3000 commits in one fast-import: two of them share their first four hex digits (the shortest git accepts)
      const stream = Array.from({ length: 3000 }, (_, i) => `commit refs/heads/bulk\ncommitter t <t@t> ${1700000000 + i} +0000\ndata 2\nc\n${i ? "" : "deleteall\n"}\n`).join("");
      execFileSync("git", ["-C", repo, "fast-import", "--quiet"], { input: stream, stdio: ["pipe", "ignore", "ignore"] });
      const seen = new Set();
      const clash = g("rev-list", "bulk").split(/\r?\n/).map((x) => x.slice(0, 4)).find((p4) => seen.has(p4) || !seen.add(p4));
      return !!clash && errs(() => gitRunner(repo).resolveAll([clash]), /ambiguous/);
    });
    t("a shallow clone stops it", () => {
      const shallow = join(root, "shallow");
      execFileSync("git", ["clone", "-q", "--depth", "1", `file://${repo.replace(/\\/g, "/")}`, shallow], { stdio: "ignore" });
      return errs(() => auditDue({ records, repo: shallow, main: "origin/main", fetch: false }), /shallow clone/);
    });
    t("the count reads main's history in one call and agrees with asking git job by job", () => {
      const g2 = gitRunner(repo), mainNow = g("rev-parse", "main");
      const since = g2.reachable(mainNow, [pinA]), all = g2.reachable(mainNow);
      const each = [m1, m2, pinA, m3, m4, offMain].map((x) => [all.has(x), since.has(x)].join());
      const slow = [m1, m2, pinA, m3, m4, offMain].map((x) => [g2.isAncestor(x, mainNow), g2.isAncestor(x, mainNow) && !g2.isAncestor(x, pinA)].join());
      return each.join("|") === slow.join("|") && each.join("|") === "true,false|true,false|true,false|true,true|true,true|false,false";
    });
    t("a records root with no foreman/projects folder stops it", () => {
      const empty = join(root, "not-records"); mkdirSync(join(empty, "foreman", "audits"), { recursive: true });
      return errs(() => auditDue({ records: empty, repo, main: "main", fetch: false }), /foreman.projects is missing: --records must be the records root/) && cli("--records", empty, "--repo", repo, "--main", "main", "--no-fetch").status === 3;
    });
    t("the phase line is read through list and bold dressing, and nothing else passes for it", () => ["phase: 7 done", "- phase: 7 done", "* phase: 7 done", "**phase: 7 done**", "- **phase:** 7 done", "`phase: 7 done`", "> phase: 7 done.", "  phase:  7 done  "].every((l) => readRecord(`pinned: ${pinA} 2026-10-01\n\n${l}\n`).finished)
      && ["phase: 7 done later", "phase: 17 done", "not phase: 7 done", "phase: 7 not done", "phase: 6 done"].every((l) => !readRecord(`pinned: ${pinA} 2026-10-01\n\n${l}\n`).finished));
    t("an error line holds no angle brackets and no line break, so it can be pasted after 'Audit: not checked: '", () => {
      record("AUDIT-2026-12-03.md", "# audit\n\nphase: 7 done\n");
      const r = cli("--records", records, "--repo", repo, "--main", "main", "--no-fetch");
      rmSync(join(records, "foreman", "audits", "AUDIT-2026-12-03.md"));
      const line = r.stderr.trim();
      return r.status === 3 && /^AUDIT_DUE_ERROR foreman\/audits\/AUDIT-2026-12-03\.md is finished but its first line is not/.test(line) && !/[<>\n]/.test(line) && errorLine("fatal: bad <thing>\n  at <x>") === "fatal: bad 'thing' at 'x'";
    });
    t("a board that is not valid JSON stops it", () => { mkdirSync(join(records, "foreman", "projects", "broken")); writeFileSync(join(records, "foreman", "projects", "broken", "BOARD.json"), "{"); const ok = errs(() => run(), /not valid JSON/); rmSync(join(records, "foreman", "projects", "broken"), { recursive: true }); return ok; });
    t("the CLI prints the result and the NEXT-HEADS line, and the threshold defaults to 100", () => { const r = cli("--records", records, "--repo", repo, "--main", "main", "--no-fetch"); return r.status === 0 && /^AUDIT DUE \d+ jobs since the start \(no audit yet\)$/m.test(r.stdout) && /^Audit: due \(\d+ jobs since the start \(no audit yet\)\)$/m.test(r.stdout) && DEFAULT_THRESHOLD === 100; });
    t("the CLI: an error exits 3, bad usage exits 2", () => cli("--records", records, "--repo", join(root, "nowhere"), "--no-fetch").status === 3 && cli("--records", records).status === 2 && cli("--records", records, "--repo", repo, "--threshold", "0").status === 2);
  } finally { rmSync(root, { recursive: true, force: true }); }
  const failed = results.filter(([ok]) => !ok);
  for (const [ok, name] of results) console.log(`${ok ? "ok  " : "FAIL"} ${name}`);
  console.log(failed.length ? `AUDIT_DUE_SELFTEST_FAIL ${failed.length}/${results.length}` : `AUDIT_DUE_SELFTEST_OK ${results.length}/${results.length}`);
  process.exit(failed.length ? 1 : 0);
}

function main() {
  const argv = process.argv.slice(2);
  if (argv.includes("--self-test")) return selfTest();
  try {
    const records = arg("records", undefined, argv), repo = arg("repo", undefined, argv);
    if (!records || !repo) throw new Usage("usage: audit-due.mjs --records <records root> --repo <target repo> [--threshold <n>] [--main <remote>/<main>] [--no-fetch] | --self-test");
    const th = arg("threshold", String(DEFAULT_THRESHOLD), argv);
    if (!/^[1-9]\d*$/.test(th)) throw new Usage(`--threshold must be a positive whole number of merged jobs, got '${th}'`);
    const r = auditDue({ records: resolve(records), repo: resolve(repo), threshold: Number(th), main: arg("main", "origin/main", argv), fetch: !argv.includes("--no-fetch") });
    for (const l of lines(r)) console.log(l);
  } catch (e) {
    if (e instanceof Usage) { console.error(`AUDIT_DUE_USAGE ${e.message}`); process.exit(2); }
    console.error(`AUDIT_DUE_ERROR ${errorLine(e.message)}`);
    process.exit(3);
  }
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]); } catch { return false; } })();
if (isMain) main();
