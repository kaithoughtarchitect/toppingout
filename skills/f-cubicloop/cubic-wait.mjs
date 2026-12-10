#!/usr/bin/env node
/**
 * cubic-wait.mjs: wait for cubic's review of one PR head, then report what it left open.
 *
 *   node cubic-wait.mjs --pr <n> --head <sha> [--repo <owner/name>] [--since <ISO time>] [--timeout 600] [--interval 60]
 *   node cubic-wait.mjs --pr <n> --head <sha> [--repo <owner/name>] [--since <ISO time>] --status
 *   node cubic-wait.mjs --self-test
 *
 * Done means cubic's review check on the head is completed: the check run named "cubic · AI code reviewer"
 * from the GitHub app `cubic-dev-ai`. Any other check, cubic's own included, is ignored. A review object is
 * not the signal: a re-review that finds nothing new may post no review at all, and the check still completes.
 * `--since` counts only a review check that started (or, with no start time, completed) at or after that
 * time: pass the time of the round's request comment, so an earlier review of the same head is not read as
 * the answer to it. `--status` reads once and exits; it never waits.
 *
 * Once the check has completed, the report is read from three places:
 *   1. the check run: its conclusion, its times, and the issue count in its summary
 *      ("Found 1 issue across 6 files.");
 *   2. cubic's pull-request review of this head, when there is one: the confidence score (N/5) and its link.
 *      The score is optional in cubic and is removed when every issue is addressed, so `null` is normal;
 *   3. the PR's review threads that cubic opened. Each unresolved one is listed with its priority (P0 to P3,
 *      read from the start of cubic's comment; `null` when it carries none), whether someone other than
 *      cubic has replied on it (`replied`: true, false, or null when the thread is too long to tell), and
 *      whether cubic wrote again after that reply (`answered`). `answers` lists every cubic thread, resolved
 *      or not, where cubic wrote again after a reply.
 *
 * A thread is `blocking` when its priority is P0, P1, P2 or missing. P3 is reported and never blocks.
 * This script can't see the adjudication: a blocking thread whose finding has a recorded disposition
 * no longer blocks the loop's exit (skills/f-cubicloop/SKILL.md, "When a round is clean").
 *
 * Exit codes:
 *   0  reviewed: prints one JSON line
 *      {"done":true,"conclusion":"success","issues":N,"files":N|null,"score":N|null,"review_url":...,
 *       "check_url":...,"check_started_at":...,"check_completed_at":...,"blocking":N,
 *       "threads":[{"priority","blocking","path","line","isOutdated","url","comment_id","created_at",
 *                   "replied","answered"}],
 *       "answers":[{"comment_id","url","isResolved","reply_at","answer_url","answer_at"}]}
 *   2  timed out: no completed cubic review check on this head yet (a halt for the owner, never a guessed result)
 *   3  error: a gh failure, an unreadable or partly read response, a review check that completed with a
 *      conclusion other than success or with no completion time, or a summary whose issue count can't be
 *      trusted (none, more than one, or one that says the review was skipped or points at a previous review).
 *      A failed or empty read is an ERROR, never "nothing yet".
 *   4  --status only: a cubic review check on this head is queued or running
 *   5  --status only: no cubic review check on this head (after --since, when given)
 *   64 bad invocation (an unknown flag, a flag with no value, a value that is not what the flag takes)
 *
 * Read-only: `gh api` GET endpoints and one GraphQL query (review threads; REST doesn't say whether a
 * thread is resolved). Node 18+ and an authenticated `gh`. No other dependency.
 */
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const APP = "cubic-dev-ai";
// The review check's name, as cubic writes it: "cubic · AI code reviewer". The dot and the spacing are read loosely.
const REVIEW_CHECK = /^cubic\s*[·.\-]\s*AI code reviewer$/i;
// REST names the bot "cubic-dev-ai[bot]"; GraphQL names the same author "cubic-dev-ai".
const BOT = /^cubic-dev-ai(\[bot\])?$/i;
// cubic's own formats, both in one real review body: a hidden marker and the visible line.
const SCORE = /cubic:review-summary:confidence-score:\s*([1-5])\s*\/\s*5|Confidence score:\s*\**\s*([1-5])\s*\/\s*5/i;
const FOUND = /\bFound\s+(\d+)\s+(?:new\s+)?issues?\b(?:\s+across\s+(\d+)\s+files?)?/gi;
const FOUND_NONE = /\bNo\s+(?:new\s+)?issues\s+found\b|\bFound\s+no\s+(?:new\s+)?issues\b/gi;
// A leading label, whatever wraps it: "P2:", "**P3**:", "P3 -", "[P1]", "### P0:", "> P2:", "<b>P3:</b>".
const PRIORITY = /^[\s>#*_`~\[(]*P([0-3])(?![0-9A-Za-z])(?:[\s*_`~]*[:\-\u2013\u2014.\])]|\s*$)/i;
const first = (m) => (m ? m[1] || m[2] : undefined);
const isBot = (login) => BOT.test(String(login || ""));

/** Does a short or long sha name the same commit as the head? */
export function sameCommit(a, head) {
  if (!a || !head) return false;
  const x = String(a).toLowerCase(), h = String(head).toLowerCase();
  return x.length >= 7 && h.length >= 7 && (h.startsWith(x) || x.startsWith(h));
}

/** The issue count in a check run's summary: {issues, files}, or {error} when no single count can be trusted. */
export function parseSummary(summary) {
  const s = String(summary || "");
  if (!s.trim()) return { error: "it has no summary" };
  if (/\bskipp?ed\b|\bskipping\b/i.test(s)) return { error: "its summary says something was skipped" };
  if (/\bprevious\s+review\b/i.test(s)) return { error: "its summary points at a previous review" };
  const counts = [...s.matchAll(FOUND)], none = [...s.matchAll(FOUND_NONE)];
  if (counts.length + none.length === 0) return { error: "its summary gives no issue count" };
  if (counts.length + none.length > 1) return { error: "its summary gives more than one issue count" };
  if (none.length) return { issues: 0, files: null };
  return { issues: Number(counts[0][1]), files: counts[0][2] === undefined ? null : Number(counts[0][2]) };
}

/** The priority label that opens cubic's comment, after its hidden markers: "P0".."P3", or null. Only the first counts. */
export function priorityOf(body) {
  const line = String(body || "").replace(/<!--[\s\S]*?-->/g, "").split(/\r?\n/).map((l) => l.replace(/<[^>]*>/g, "").trim()).find(Boolean) || "";
  const m = PRIORITY.exec(line);
  return m ? `P${m[1]}` : null;
}

/** Every item from the pages of a list endpoint (`gh api --paginate --slurp`); throws when a page is not a list. */
export function flattenPages(pages, what = "response") {
  if (!Array.isArray(pages) || !pages.length) throw new Error(`unreadable ${what}: no pages`);
  for (const p of pages) if (!Array.isArray(p)) throw new Error(`unreadable ${what}: a page is not a list${p && p.message ? ` (${String(p.message).slice(0, 100)})` : ""}`);
  return pages.flat();
}

/** Every check run from the pages `gh api --paginate --slurp` returned; throws on a partial or odd read. */
export function flattenCheckRuns(pages) {
  if (!Array.isArray(pages) || !pages.length) throw new Error("unreadable check runs response: no pages");
  const runs = [];
  for (const p of pages) {
    if (!p || !Array.isArray(p.check_runs)) throw new Error("unreadable check runs response: a page has no check_runs list");
    runs.push(...p.check_runs);
  }
  const total = pages[0].total_count;
  if (typeof total !== "number") throw new Error("unreadable check runs response: no total_count");
  if (runs.length < total) throw new Error(`partial read: ${runs.length} of ${total} check runs`);
  return runs;
}

/** Every review thread, page by page. `fetchPage(after)` returns one GraphQL response; throws on an odd one. */
export function collectThreads(fetchPage) {
  const out = [];
  let after = null;
  for (let page = 0; page < 200; page++) {
    const res = fetchPage(after);
    // any `errors` beside the data means the data may be partial: an error, whatever shape it has
    if (res && res.errors !== undefined && res.errors !== null && !(Array.isArray(res.errors) && !res.errors.length)) {
      const e = Array.isArray(res.errors) ? res.errors[0] : res.errors;
      throw new Error(`GraphQL: ${String((e && e.message) || (typeof e === "string" ? e : "error")).slice(0, 200)}`);
    }
    const pull = res && res.data && res.data.repository && res.data.repository.pullRequest;
    if (!pull) throw new Error("unreadable review threads response: no such pull request");
    const rt = pull.reviewThreads;
    if (!rt || !Array.isArray(rt.nodes) || !rt.pageInfo || typeof rt.pageInfo.hasNextPage !== "boolean") throw new Error("unreadable review threads response");
    out.push(...rt.nodes);
    if (!rt.pageInfo.hasNextPage) return out;
    if (!rt.pageInfo.endCursor || rt.pageInfo.endCursor === after) throw new Error("review threads: a next page with no new cursor");
    after = rt.pageInfo.endCursor;
  }
  throw new Error("review threads: more than 200 pages");
}

/**
 * Pure. Where cubic's review check on `head` stands: {state:"none"} | {state:"running"} |
 * {state:"done", check, count} | {error}. `since` (ISO time or ms) leaves out checks from before it.
 */
export function checkState(checkRuns, head, since) {
  if (!Array.isArray(checkRuns)) return { error: "unreadable response: no list of check runs" };
  const from = since === undefined || since === null ? null : typeof since === "number" ? since : Date.parse(since);
  if (from !== null && Number.isNaN(from)) return { error: "unreadable --since time" };
  // Only cubic's review check, on this head. Another app's check, another cubic check, or one on an older head never counts.
  let mine = checkRuns.filter((c) => c && c.app && c.app.slug === APP && REVIEW_CHECK.test(String(c.name || "").trim()) && sameCommit(c.head_sha, head));
  if (from !== null) mine = mine.filter((c) => {
    const at = c.started_at || c.completed_at;
    if (!at) return true;   // no time on it yet: a check on its way, never one to skip
    const t = Date.parse(at);
    return Number.isNaN(t) || t >= from;
  });
  if (!mine.length) return { state: "none" };
  if (mine.some((c) => c.status !== "completed")) return { state: "running" };   // queued or in progress: a review is on its way
  if (mine.some((c) => !c.completed_at)) return { error: "cubic's review check on this head is completed but has no completion time" };
  const stamp = (c) => `${c.completed_at} ${String(c.id || "").padStart(20, "0")}`;
  const check = [...mine].sort((a, b) => stamp(a).localeCompare(stamp(b))).at(-1);
  const summary = (check.output && check.output.summary) || "";
  if (check.conclusion !== "success") return { error: `cubic's review check on this head ended ${check.conclusion || "with no conclusion"}: ${String(summary || "no summary").slice(0, 200)}` };
  const count = parseSummary(summary);
  if (count.error) return { error: `cubic's review check completed but ${count.error}: ${JSON.stringify(String(summary).slice(0, 200))}` };
  return { state: "done", check, count };
}

/** One cubic thread's replies: has someone other than cubic replied, and did cubic write again after that? */
function replies(t) {
  const src = t.replies && Array.isArray(t.replies.nodes) ? t.replies : t.comments;
  const later = src.nodes.slice(1);
  const at = later.findIndex((c) => !c || !c.author || !isBot(c.author.login));
  const whole = typeof src.totalCount === "number" && src.totalCount <= src.nodes.length;
  if (at < 0) return { replied: whole ? false : null, answered: whole ? false : null, reply: null, answer: null };
  const answer = later.slice(at + 1).find((c) => c && c.author && isBot(c.author.login)) || null;
  return { replied: true, answered: answer ? true : whole ? false : null, reply: later[at], answer };
}

/**
 * Pure. Given what GitHub returned, has cubic finished with `head`, and what did it leave open?
 * Returns {done:false, state} | {done:true, conclusion, issues, files, score, review_url, check_url,
 * check_started_at, check_completed_at, blocking, threads, answers} | {error}.
 */
export function judge({ checkRuns, reviews, threads }, head, since) {
  if (!Array.isArray(checkRuns) || !Array.isArray(reviews) || !Array.isArray(threads)) return { error: "unreadable response: expected three lists" };
  const st = checkState(checkRuns, head, since);
  if (st.error) return st;
  if (st.state !== "done") return { done: false, state: st.state };
  const { check, count } = st;

  // The score comes only from a review that names THIS head. No review, or no score in it, is null, not an error.
  const stampR = (r) => `${r.submitted_at || ""} ${String(r.id || "").padStart(20, "0")}`;
  const review = reviews.filter((r) => r && r.user && isBot(r.user.login) && sameCommit(r.commit_id, head))
    .sort((a, b) => stampR(a).localeCompare(stampR(b))).at(-1);
  const scored = review ? first(SCORE.exec(review.body || "")) : undefined;

  const open = [], answers = [];
  for (const t of threads) {
    if (!t || typeof t.isResolved !== "boolean" || !t.comments || !Array.isArray(t.comments.nodes)) return { error: "unreadable response: a review thread without isResolved or comments" };
    const top = t.comments.nodes[0];
    if (!top || !top.author || !isBot(top.author.login)) continue;   // a person's thread, or another app's
    const r = replies(t);
    const id = top.databaseId === undefined ? null : top.databaseId;
    if (r.answer) answers.push({ comment_id: id, url: top.url || null, isResolved: t.isResolved, reply_at: (r.reply && r.reply.createdAt) || null, answer_url: r.answer.url || null, answer_at: r.answer.createdAt || null });
    if (t.isResolved) continue;
    const priority = priorityOf(top.body);
    open.push({ priority, blocking: priority !== "P3", path: t.path || null, line: t.line === undefined ? null : t.line, isOutdated: !!t.isOutdated,
      url: top.url || null, comment_id: id, created_at: top.createdAt || null, replied: r.replied, answered: r.answered });
  }
  return { done: true, conclusion: check.conclusion, issues: count.issues, files: count.files, score: scored === undefined ? null : Number(scored),
    review_url: review ? review.html_url || null : null, check_url: check.html_url || null, check_started_at: check.started_at || null, check_completed_at: check.completed_at,
    blocking: open.filter((t) => t.blocking).length, threads: open, answers };
}

/** The command line: {selfTest} | {pr, head, repo, since, timeout, interval, status} | {usage: why}. */
export function parseArgs(argv) {
  const takes = ["pr", "head", "repo", "since", "timeout", "interval"], o = { status: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--self-test") return { selfTest: true };
    if (a === "--status") { o.status = true; continue; }
    const name = a.startsWith("--") ? a.slice(2) : "";
    if (!takes.includes(name)) return { usage: `unknown argument ${a}` };
    const v = argv[i + 1];
    if (v === undefined || v.startsWith("--")) return { usage: `--${name} needs a value` };
    if (o[name] !== undefined) return { usage: `--${name} given twice` };
    o[name] = v; i++;
  }
  if (!/^\d+$/.test(o.pr || "")) return { usage: "--pr <number> is required" };
  if (!/^[0-9a-f]{7,40}$/i.test(o.head || "")) return { usage: "--head <sha> is required (7 to 40 hex characters)" };
  if (o.repo !== undefined && !/^[^/\s]+\/[^/\s]+$/.test(o.repo)) return { usage: "--repo takes <owner/name>" };
  if (o.since !== undefined && (!/^\d{4}-\d\d-\d\dT/.test(o.since) || Number.isNaN(Date.parse(o.since)))) return { usage: "--since takes an ISO time, such as 2026-12-10T13:52:00Z" };
  for (const k of ["timeout", "interval"]) {
    if (o[k] === undefined) { o[k] = k === "timeout" ? 600 : 60; continue; }
    if (!/^\d+(\.\d+)?$/.test(o[k]) || !(Number(o[k]) > 0)) return { usage: `--${k} takes a number of seconds above 0` };
    o[k] = Number(o[k]);
  }
  return o;
}

// ---------------------------------------------------------------- reads (gh)

// a long PR's threads and reviews run to megabytes: never let the default 1 MB buffer cut a read short
const run = (args) => execFileSync("gh", args, { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 60000, maxBuffer: 64 * 1024 * 1024 });

function ghPages(path) {
  const pages = JSON.parse(run(["api", "--paginate", "--slurp", path]));
  if (!Array.isArray(pages)) throw new Error(`unexpected response shape for ${path}`);
  return pages;
}

// `comments` is cubic's own comment, with its body; `replies` is the thread's first 100 comments without bodies.
const THREADS_QUERY = "query($owner:String!,$name:String!,$pr:Int!,$after:String){repository(owner:$owner,name:$name){pullRequest(number:$pr){reviewThreads(first:100,after:$after){pageInfo{hasNextPage endCursor} nodes{isResolved isOutdated path line comments(first:1){nodes{author{login} body url databaseId createdAt}} replies:comments(first:100){totalCount nodes{author{login} url createdAt}}}}}}}";

function ghThreads(repo, pr) {
  const [owner, name] = repo.split("/");
  return collectThreads((after) => {
    const args = ["api", "graphql", "-f", `query=${THREADS_QUERY}`, "-f", `owner=${owner}`, "-f", `name=${name}`, "-F", `pr=${pr}`];
    if (after) args.push("-f", `after=${after}`);
    return JSON.parse(run(args));
  });
}

function repoName(given) {
  if (given) return given;
  return run(["repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).trim();
}

// ---------------------------------------------------------------- self-test

function selfTest() {
  const H = "529bc48e1f0a9d3c2b7a6e5d4c3b2a1908f7e6d5";
  const OLD = "1111111aaaa22223333444455556666777788889";
  const NAME = "cubic · AI code reviewer";
  const restBot = { login: "cubic-dev-ai[bot]", type: "Bot" };

  // One real cubic review, in the shape GitHub returned it (REST check runs and reviews, GraphQL review threads).
  // Kept as they were: the fields this script reads, the check's name, status, times and summary, cubic's hidden
  // markers, its priority label and its text addressed to AI agents. Replaced with neutral values: the repository,
  // the commit, every id and link, the file path and the finding's own words. Left out: every other field of the
  // payloads (the user and app objects' other keys, API links, the diff hunk and file context, the image button).
  // Added: `url`, `databaseId` and `replies` on the thread, which this script's query asks for and the saved one did not.
  const REAL = {
    checkRuns: [
      { id: 1003, name: NAME, head_sha: H, status: "completed", conclusion: "success", started_at: "2026-12-10T13:52:19Z", completed_at: "2026-12-10T13:54:07Z",
        output: { title: "AI review completed", summary: "AI review completed with 1 review. Found 1 issue across 6 files.", text: null, annotations_count: 0 },
        app: { id: 1082092, slug: "cubic-dev-ai" }, html_url: "https://github.com/o/r/runs/1003", details_url: "https://www.cubic.dev/pr/o/r/pull/7" },
      { id: 1002, name: "unit", head_sha: H, status: "completed", conclusion: "success", started_at: "2026-12-10T13:52:19Z", completed_at: "2026-12-10T14:08:31Z",
        output: { title: null, summary: null, text: null, annotations_count: 1 }, app: { id: 15368, slug: "github-actions" }, html_url: "https://github.com/o/r/actions/runs/1/job/1002" },
      { id: 1001, name: "checks", head_sha: H, status: "in_progress", conclusion: null, started_at: "2026-12-10T13:52:19Z", completed_at: null,
        output: { title: null, summary: null, text: null, annotations_count: 0 }, app: { id: 15368, slug: "github-actions" }, html_url: "https://github.com/o/r/actions/runs/1/job/1001" },
    ],
    reviews: [
      { id: 2001, user: restBot, state: "COMMENTED", commit_id: H, submitted_at: "2026-12-10T13:54:03Z", html_url: "https://github.com/o/r/pull/7#pullrequestreview-2001",
        body: "<!-- cubic:review-summary:start -->\n<!-- cubic:review-summary:confidence-score:4/5 -->\n**1 issue found** across 6 files\n\nConfidence score: **4/5**\n- In `tests/test_report.py`, the assertion can pass on an empty report because it only checks one row.\n<!-- cubic:review-summary:end -->\n\n<details>\n<summary>Prompt for AI agents (unresolved issues)</summary>\n\n```text\n\nCheck if these issues are valid. When an issue isn't valid or won't be fixed in this PR, reply in its thread with the reason and then resolve the thread.\n\n<file name=\"tests/test_report.py\">\n\n<violation number=\"1\" location=\"tests/test_report.py:163\">\nP2: This assertion only proves that one row exists.</violation>\n</file>\n```\n\n</details>\n\n<sub>Reply to a comment to ask cubic a question or push back. It learns from your replies.<br />Click **Fix with cubic** on a comment, or reply `@cubic-dev-ai fix this`, and cubic writes the fix.</sub>\n\n<!-- cubic:review-post:delivery-1:" + H + ":run-1 -->" },
    ],
    threads: [
      { isResolved: false, isOutdated: false, path: "tests/test_report.py", line: 163, comments: { nodes: [{ author: { login: "cubic-dev-ai" }, createdAt: "2026-12-10T13:54:03Z",
        url: "https://github.com/o/r/pull/7#discussion_r3001", databaseId: 3001,
        body: "<!-- cubic:v=violation-1 -->\n<!-- cubic:review-run=run-1 -->\n<!-- metadata:{\"confidence\":9} -->\nP2: This assertion only proves that one row exists; an otherwise empty report still passes. Check every row the test claims to protect.\n\n<details>\n<summary>Prompt for AI agents</summary>\n\n```text\nCheck if this issue is valid. When an issue isn't valid or won't be fixed in this PR, reply in its thread with the reason and then resolve the thread. At tests/test_report.py, line 163:\n\n<comment>This assertion only proves that one row exists.</comment>\n```\n\n</details>\n\n<a href=\"https://www.cubic.dev/action/fix/violation/violation-1\"><img alt=\"Fix with cubic\" src=\"https://cubic.dev/buttons/fix-with-cubic-dark.svg\"></a>" }] },
        replies: { totalCount: 1, nodes: [{ author: { login: "cubic-dev-ai" }, url: "https://github.com/o/r/pull/7#discussion_r3001", createdAt: "2026-12-10T13:54:03Z" }] } },
    ],
  };

  const check = (o = {}) => ({ id: 10, name: NAME, head_sha: H, status: "completed", conclusion: "success", started_at: "2026-12-10T09:58:00Z", completed_at: "2026-12-10T10:00:00Z",
    output: { summary: "AI review completed with 1 review. Found 0 issues across 3 files." }, app: { slug: "cubic-dev-ai" }, html_url: "k", ...o });
  const review = (o = {}) => ({ id: 20, user: restBot, commit_id: H, submitted_at: "2026-12-10T10:00:00Z", html_url: "r", body: "<!-- cubic:review-summary:confidence-score:5/5 -->\nConfidence score: **5/5**", ...o });
  const C = "cubic-dev-ai";
  const cm = (who, n) => ({ author: who === null ? null : { login: who }, url: `u${n}`, createdAt: `2026-12-10T10:0${n}:00Z` });
  // a thread: cubic's (or `who`'s) first comment with `body`, then one later comment per name in `after`
  const thread = (body, o = {}, who = C, after = [], total) => ({ isResolved: false, isOutdated: false, path: "src/a.js", line: 4,
    comments: { nodes: [{ author: who === null ? null : { login: who }, body, url: "t", databaseId: 30, createdAt: "2026-12-10T10:00:00Z" }] },
    replies: { totalCount: total === undefined ? after.length + 1 : total, nodes: [cm(who, 0), ...after.map((w, i) => cm(w, i + 1))] }, ...o });
  const page = (nodes, next) => ({ data: { repository: { pullRequest: { reviewThreads: { pageInfo: { hasNextPage: !!next, endCursor: next || null }, nodes } } } } });
  const throws = (fn, re) => { try { fn(); return false; } catch (e) { return re.test(e.message); } };
  const one = (threads, extra = {}) => ({ checkRuns: [check()], reviews: [], threads, ...extra });

  const cases = [
    // the real review
    ["the review from a real PR is read: done, 1 issue in 6 files, 4/5, one open P2 thread that blocks", REAL,
      (r) => r.done && r.conclusion === "success" && r.issues === 1 && r.files === 6 && r.score === 4 && r.review_url.endsWith("pullrequestreview-2001") && r.check_url.endsWith("/runs/1003")
        && r.check_started_at === "2026-12-10T13:52:19Z" && r.check_completed_at === "2026-12-10T13:54:07Z"
        && r.blocking === 1 && r.threads.length === 1 && r.threads[0].priority === "P2" && r.threads[0].blocking === true && r.threads[0].path === "tests/test_report.py"
        && r.threads[0].line === 163 && r.threads[0].isOutdated === false && r.threads[0].comment_id === 3001 && r.threads[0].created_at === "2026-12-10T13:54:03Z"
        && r.threads[0].replied === false && r.threads[0].answered === false && r.answers.length === 0],
    ["another app's check still running doesn't hold cubic's result back", { ...REAL, checkRuns: REAL.checkRuns.slice(0, 1).concat({ ...REAL.checkRuns[2] }) }, (r) => r.done === true],

    // when it is done
    ["a clean re-review is done with no review on the head: 0 issues, no score, nothing open", { checkRuns: [check()], reviews: [], threads: [] },
      (r) => r.done && r.issues === 0 && r.files === 3 && r.score === null && r.review_url === null && r.blocking === 0 && r.threads.length === 0],
    ["nothing yet is not done", { checkRuns: [], reviews: [], threads: [] }, (r) => r.done === false && r.state === "none"],
    ["cubic's check still in progress is not done", { checkRuns: [check({ status: "in_progress", conclusion: null, completed_at: null })], reviews: [review()], threads: [] }, (r) => r.done === false && r.state === "running"],
    ["cubic's check queued is not done", { checkRuns: [check({ status: "queued", conclusion: null, completed_at: null })], reviews: [], threads: [] }, (r) => r.done === false && r.state === "running"],
    ["a second cubic review check still running on the head holds the first one's result back", { checkRuns: [check(), check({ id: 11, status: "in_progress", conclusion: null, completed_at: null })], reviews: [], threads: [] }, (r) => r.done === false && r.state === "running"],
    ["of two completed cubic review checks on the head, the later one is read", { checkRuns: [check({ id: 11, completed_at: "2026-12-10T11:00:00Z", output: { summary: "Found 2 issues across 3 files." } }), check()], reviews: [], threads: [] }, (r) => r.done && r.issues === 2],
    ["a check on an older head never counts", { checkRuns: [check({ head_sha: OLD })], reviews: [review({ commit_id: OLD })], threads: [] }, (r) => r.done === false && r.state === "none"],
    ["another app's check never counts, even under cubic's name", { checkRuns: [check({ app: { slug: "github-actions" } })], reviews: [], threads: [] }, (r) => r.done === false && r.state === "none"],
    ["a check with no app never counts", { checkRuns: [check({ app: null })], reviews: [], threads: [] }, (r) => r.done === false],
    ["a cubic review of the head with no check run is not done: the check is the signal", { checkRuns: [], reviews: [review()], threads: [] }, (r) => r.done === false],
    ["a short head still matches the check's full sha", { checkRuns: [check()], reviews: [], threads: [], head: H.slice(0, 7) }, (r) => r.done === true],

    // only the review check, by name
    ["another cubic check that completed is not the review: not done", { checkRuns: [check({ name: "cubic · Auto-fix" })], reviews: [], threads: [] }, (r) => r.done === false && r.state === "none"],
    ["another cubic check still running doesn't hold the review's result back", { checkRuns: [check(), check({ id: 11, name: "cubic · Auto-fix", status: "in_progress", conclusion: null, completed_at: null })], reviews: [], threads: [] }, (r) => r.done === true],
    ["another cubic check that failed is not an error", { checkRuns: [check(), check({ id: 11, name: "cubic · Auto-fix", conclusion: "failure", completed_at: "2026-12-10T12:00:00Z", output: { summary: "nothing to fix" } })], reviews: [], threads: [] }, (r) => r.done === true && r.issues === 0],
    ["the review check's name is read loosely: no spaces, a plain dot, a hyphen, other case", { checkRuns: [], reviews: [], threads: [] },
      () => ["cubic·AI code reviewer", "cubic . AI code reviewer", "Cubic - AI Code Reviewer", " cubic  ·  AI code reviewer "].every((n) => judge({ checkRuns: [check({ name: n })], reviews: [], threads: [] }, H).done === true)
        && ["cubic", "AI code reviewer", "cubic · AI code reviewer (fix)", "not cubic · AI code reviewer", undefined].every((n) => judge({ checkRuns: [check({ name: n })], reviews: [], threads: [] }, H).done === false)],

    // --since: the round's request time
    ["--since: a review check that started before the request is not the answer to it", { checkRuns: [check()], reviews: [], threads: [], since: "2026-12-10T10:30:00Z" }, (r) => r.done === false && r.state === "none"],
    ["--since: one that started at or after the request counts", { checkRuns: [check()], reviews: [], threads: [], since: "2026-12-10T09:58:00Z" }, (r) => r.done === true],
    ["--since: the old check is skipped and the new one, still running, is waited for", { checkRuns: [check(), check({ id: 11, status: "in_progress", conclusion: null, started_at: "2026-12-10T10:31:00Z", completed_at: null })], reviews: [], threads: [], since: "2026-12-10T10:30:00Z" }, (r) => r.done === false && r.state === "running"],
    ["--since: the old check is skipped and the new one is read", { checkRuns: [check(), check({ id: 11, started_at: "2026-12-10T10:31:00Z", completed_at: "2026-12-10T10:33:00Z", output: { summary: "Found 3 issues across 2 files." } })], reviews: [], threads: [], since: "2026-12-10T10:30:00Z" }, (r) => r.done && r.issues === 3 && r.check_started_at === "2026-12-10T10:31:00Z"],
    ["--since: with no start time, the completion time is compared", { checkRuns: [check({ started_at: null })], reviews: [], threads: [], since: "2026-12-10T10:30:00Z" }, (r) => r.done === false && r.state === "none"],
    ["--since: a queued check with no time on it yet is one on its way", { checkRuns: [check({ status: "queued", conclusion: null, started_at: null, completed_at: null })], reviews: [], threads: [], since: "2026-12-10T10:30:00Z" }, (r) => r.done === false && r.state === "running"],
    ["--since: a time that can't be read is an error", { checkRuns: [check()], reviews: [], threads: [], since: "yesterday" }, (r) => !!r.error],

    // the score
    ["a score removed from the review is null, not an error", { checkRuns: [check()], reviews: [review({ body: "**0 issues found** across 3 files" })], threads: [] }, (r) => r.done && r.score === null && r.review_url === "r"],
    ["the visible score line alone is read", { checkRuns: [check()], reviews: [review({ body: "Confidence score: **3/5**" })], threads: [] }, (r) => r.done && r.score === 3],
    ["a score is never borrowed from a review of another head", { checkRuns: [check()], reviews: [review({ commit_id: OLD })], threads: [] }, (r) => r.done && r.score === null && r.review_url === null],
    ["a person's review never gives the score", { checkRuns: [check()], reviews: [review({ user: { login: "someone" } })], threads: [] }, (r) => r.done && r.score === null && r.review_url === null],
    ["the latest cubic review of the head gives the score", { checkRuns: [check()], reviews: [review({ id: 21, submitted_at: "2026-12-10T11:00:00Z", body: "Confidence score: **5/5**", html_url: "late" }), review({ body: "Confidence score: **2/5**" })], threads: [] },
      (r) => r.done && r.score === 5 && r.review_url === "late"],

    // the threads
    ["resolved threads don't count", one([thread("P1: broken", { isResolved: true }), thread("P0: worse", { isResolved: true })]), (r) => r.done && r.threads.length === 0 && r.blocking === 0],
    ["a person's thread never counts, even one that copies cubic's format", one([thread("P0: looks wrong to me", {}, "someone")]), (r) => r.done && r.threads.length === 0],
    ["another app's thread never counts", one([thread("P1: lint", {}, "some-linter")]), (r) => r.done && r.threads.length === 0],
    ["a thread whose author is gone never counts", one([thread("P1: lint", {}, null)]), (r) => r.done && r.threads.length === 0],
    ["P3 only: reported, never blocking", one([thread("P3: a nit")]), (r) => r.done && r.threads.length === 1 && r.threads[0].priority === "P3" && r.threads[0].blocking === false && r.blocking === 0],
    ["P0, P1 and P2 block; P3 beside them doesn't", one([thread("P0: a"), thread("P1: b"), thread("P2: c"), thread("P3: d")]), (r) => r.done && r.threads.length === 4 && r.blocking === 3],
    ["a cubic thread with no priority is null and blocks", one([thread("This loop never ends.")]), (r) => r.done && r.threads[0].priority === null && r.threads[0].blocking === true && r.blocking === 1],
    ["a priority later in the comment is not the comment's priority", one([thread("This is wrong.\n\nP3: said someone else")]), (r) => r.done && r.threads[0].priority === null && r.blocking === 1],
    ["an outdated thread is still open, and says so", one([thread("P1: stale line", { isOutdated: true, line: null })]), (r) => r.done && r.threads[0].isOutdated === true && r.threads[0].line === null && r.blocking === 1],

    // replies: so a restarted session never replies twice, and cubic's answer to a dispute is found
    ["a thread nobody replied on says so", one([thread("P1: x")]), (r) => r.done && r.threads[0].replied === false && r.threads[0].answered === false && r.answers.length === 0],
    ["a reply from someone other than cubic is seen: the thread is still cubic's, and still open", one([thread("P1: x", {}, C, ["someone"])]), (r) => r.done && r.blocking === 1 && r.threads[0].replied === true && r.threads[0].answered === false && r.answers.length === 0],
    ["cubic writing twice on its own thread is not a reply", one([thread("P1: x", {}, C, [C])]), (r) => r.done && r.threads[0].replied === false && r.threads[0].answered === false],
    ["cubic's answer after a reply is reported, with its link and time", one([thread("P1: x", {}, C, ["someone", C])]),
      (r) => r.done && r.threads[0].replied === true && r.threads[0].answered === true && r.answers.length === 1 && r.answers[0].comment_id === 30 && r.answers[0].isResolved === false
        && r.answers[0].reply_at === "2026-12-10T10:01:00Z" && r.answers[0].answer_url === "u2" && r.answers[0].answer_at === "2026-12-10T10:02:00Z"],
    ["cubic's answer on a thread since resolved is still reported", one([thread("P1: x", { isResolved: true }, C, ["someone", C])]), (r) => r.done && r.threads.length === 0 && r.answers.length === 1 && r.answers[0].isResolved === true],
    ["a cubic comment before the reply is not an answer to it", one([thread("P1: x", {}, C, [C, "someone"])]), (r) => r.done && r.threads[0].replied === true && r.threads[0].answered === false && r.answers.length === 0],
    ["a reply by a deleted account still counts as a reply", one([thread("P1: x", {}, C, [null])]), (r) => r.done && r.threads[0].replied === true],
    ["a thread longer than what was read, with no reply seen, is unknown: null, never false", one([thread("P1: x", {}, C, [C], 140)]), (r) => r.done && r.threads[0].replied === null && r.threads[0].answered === null],
    ["a thread longer than what was read, with a reply seen, is replied; the answer is unknown", one([thread("P1: x", {}, C, ["someone"], 140)]), (r) => r.done && r.threads[0].replied === true && r.threads[0].answered === null],
    ["a thread read without its replies is unknown, never 'no reply'", one([{ isResolved: false, isOutdated: false, path: "a", line: 1, comments: { nodes: [{ author: { login: C }, body: "P1: x", url: "t", createdAt: "c" }] } }]),
      (r) => r.done && r.blocking === 1 && r.threads[0].replied === null],

    // errors: never "nothing yet", never a pass
    ["an unparseable summary on a completed check is an error", { checkRuns: [check({ output: { summary: "AI review completed." } })], reviews: [], threads: [] }, (r) => !!r.error && /no issue count/.test(r.error)],
    ["a missing summary on a completed check is an error", { checkRuns: [check({ output: null })], reviews: [], threads: [] }, (r) => !!r.error],
    ["a summary that says the review was skipped is an error, not a pass", { checkRuns: [check({ output: { summary: "Review skipped: too many files. Found 0 issues across 0 files." } })], reviews: [], threads: [] }, (r) => !!r.error && /skipped/.test(r.error) && /too many files/.test(r.error)],
    ["a summary that points at a previous review is an error", { checkRuns: [check({ output: { summary: "No changes since the previous review. Found 0 issues across 3 files." } })], reviews: [], threads: [] }, (r) => !!r.error && /previous review/.test(r.error)],
    ["a summary with two counts is an error", { checkRuns: [check({ output: { summary: "Found 2 issues across 3 files. Found 0 issues across 1 file." } })], reviews: [], threads: [] }, (r) => !!r.error && /more than one/.test(r.error)],
    ["a completed check with no completion time is an error", { checkRuns: [check({ completed_at: null })], reviews: [], threads: [] }, (r) => !!r.error && /no completion time/.test(r.error)],
    ["a failed check is an error, with the reason", { checkRuns: [check({ conclusion: "failure", output: { summary: "Review failed: out of credits." } })], reviews: [], threads: [] }, (r) => !!r.error && /failure/.test(r.error) && /out of credits/.test(r.error)],
    ["a cancelled check is an error", { checkRuns: [check({ conclusion: "cancelled" })], reviews: [], threads: [] }, (r) => !!r.error && /cancelled/.test(r.error)],
    ["a timed-out check is an error", { checkRuns: [check({ conclusion: "timed_out" })], reviews: [], threads: [] }, (r) => !!r.error && /timed_out/.test(r.error)],
    ["a check asking for action is an error", { checkRuns: [check({ conclusion: "action_required" })], reviews: [], threads: [] }, (r) => !!r.error && /action_required/.test(r.error)],
    ["a neutral or skipped check is an error, not a pass", { checkRuns: [check({ conclusion: "neutral" })], reviews: [], threads: [] }, (r) => !!r.error],
    ["unreadable check runs are an error, not nothing yet", { checkRuns: null, reviews: [], threads: [] }, (r) => !!r.error],
    ["unreadable reviews are an error", { checkRuns: [check()], reviews: { message: "Not Found" }, threads: [] }, (r) => !!r.error],
    ["unreadable threads are an error", { checkRuns: [check()], reviews: [], threads: undefined }, (r) => !!r.error],
    ["a thread without isResolved is an error, never an open or a closed one", { checkRuns: [check()], reviews: [], threads: [{ path: "a", comments: { nodes: [] } }] }, (r) => !!r.error],
  ];

  const okArgs = ["--pr", "7", "--head", H];
  const usage = (...a) => typeof parseArgs(a).usage === "string";
  const units = [
    ["summary: 'Found 1 issue across 6 files.'", () => { const s = parseSummary("AI review completed with 1 review. Found 1 issue across 6 files."); return s.issues === 1 && s.files === 6; }],
    ["summary: 'Found 12 issues across 1 file'", () => { const s = parseSummary("Found 12 issues across 1 file"); return s.issues === 12 && s.files === 1; }],
    ["summary: 'No issues found' is 0", () => parseSummary("AI review completed. No issues found.").issues === 0],
    ["summary: empty is unreadable", () => !!parseSummary("").error && !!parseSummary(null).error && !!parseSummary("  ").error],
    ["summary: a count beside 'no issues found' is two counts, unreadable", () => !!parseSummary("Found 1 issue across 2 files. No new issues found.").error],
    ["summary: read twice gives the same answer (no state kept between reads)", () => parseSummary("Found 1 issue across 6 files.").issues === 1 && parseSummary("Found 1 issue across 6 files.").issues === 1 && parseSummary("No issues found").issues === 0 && parseSummary("No issues found").issues === 0],
    ["priority: read after cubic's hidden markers", () => priorityOf("<!-- cubic:v=1 -->\n<!-- metadata:{\"confidence\":9} -->\nP2: text") === "P2"],
    ["priority: the label is read through markdown and HTML wrapping", () => priorityOf("**P3**: text") === "P3" && priorityOf("**P1:** text") === "P1" && priorityOf("P3 - text") === "P3" && priorityOf("[P1] text") === "P1"
      && priorityOf("### P0: text") === "P0" && priorityOf("> P2: text") === "P2" && priorityOf("<b>P3:</b> text") === "P3" && priorityOf("<strong>P0</strong>: text") === "P0" && priorityOf("`P2`: text") === "P2" && priorityOf("(P1): text") === "P1" && priorityOf("p2: text") === "P2"],
    ["priority: only the first label counts", () => priorityOf("P3: a nit. P0: data loss") === "P3" && priorityOf("P3: a nit\n\nP0: data loss") === "P3"],
    ["priority: P4, P30, a word that starts with P1, a label with no mark after it, and prose are unknown", () => priorityOf("P4: text") === null && priorityOf("P30: text") === null && priorityOf("P1x: text") === null && priorityOf("P2 looks wrong") === null
      && priorityOf("Please fix") === null && priorityOf("The P1: label") === null && priorityOf("") === null && priorityOf(null) === null],
    ["list pages: two pages of reviews are joined", () => flattenPages([[{ id: 1 }], [{ id: 2 }, { id: 3 }]], "reviews").length === 3 && flattenPages([[]], "reviews").length === 0],
    ["list pages: an error object in place of a page is an error", () => throws(() => flattenPages([{ message: "Not Found" }], "reviews"), /unreadable reviews.*Not Found/) && throws(() => flattenPages([[{ id: 1 }], { message: "Server Error" }], "reviews"), /unreadable reviews/)
      && throws(() => flattenPages([], "reviews"), /no pages/) && throws(() => flattenPages({ message: "x" }, "reviews"), /no pages/)],
    ["check runs: two pages are joined", () => flattenCheckRuns([{ total_count: 3, check_runs: [{ id: 1 }, { id: 2 }] }, { total_count: 3, check_runs: [{ id: 3 }] }]).length === 3],
    ["check runs: fewer than total_count is a partial read, an error", () => throws(() => flattenCheckRuns([{ total_count: 3, check_runs: [{ id: 1 }] }]), /partial read/)],
    ["check runs: an error object in place of a page is an error", () => throws(() => flattenCheckRuns([{ message: "Not Found" }]), /unreadable/) && throws(() => flattenCheckRuns([]), /unreadable/) && throws(() => flattenCheckRuns({}), /unreadable/)],
    ["check runs: none on the commit is a clean empty list", () => flattenCheckRuns([{ total_count: 0, check_runs: [] }]).length === 0],
    ["threads: pages are followed by cursor, in order", () => { const asked = []; const got = collectThreads((after) => { asked.push(after); return after === null ? page([{ n: 1 }, { n: 2 }], "c1") : after === "c1" ? page([{ n: 3 }], "c2") : page([{ n: 4 }]); });
      return got.map((x) => x.n).join() === "1,2,3,4" && asked.join() === ",c1,c2"; }],
    ["threads: a GraphQL error is an error", () => throws(() => collectThreads(() => ({ errors: [{ message: "rate limited" }] })), /rate limited/)],
    ["threads: errors beside data are an error, whatever shape they have", () => throws(() => collectThreads(() => ({ ...page([{ n: 1 }]), errors: [{ message: "partial" }] })), /partial/)
      && throws(() => collectThreads(() => ({ ...page([{ n: 1 }]), errors: { message: "odd shape" } })), /odd shape/) && throws(() => collectThreads(() => ({ ...page([{ n: 1 }]), errors: "plain text" })), /plain text/)
      && collectThreads(() => ({ ...page([{ n: 1 }]), errors: [] })).length === 1 && collectThreads(() => ({ ...page([{ n: 1 }]), errors: null })).length === 1],
    ["threads: a missing pull request is an error", () => throws(() => collectThreads(() => ({ data: { repository: { pullRequest: null } } })), /no such pull request/)],
    ["threads: a response without page info is an error", () => throws(() => collectThreads(() => ({ data: { repository: { pullRequest: { reviewThreads: { nodes: [] } } } } })), /unreadable/)],
    ["threads: a next page with the same cursor is an error, not a loop", () => throws(() => collectThreads(() => page([], "c1")), /no new cursor/)],
    ["a 6-character sha matches nothing", () => sameCommit("529bc4", H) === false && sameCommit(H, H.slice(0, 7)) === true && sameCommit("", H) === false],
    ["check state: done, running and none are told apart for --status", () => checkState([check()], H).state === "done" && checkState([check({ status: "queued", conclusion: null, completed_at: null })], H).state === "running" && checkState([], H).state === "none"
      && checkState([check({ name: "cubic · Auto-fix" })], H).state === "none" && !!checkState(null, H).error && !!checkState([check({ conclusion: "failure" })], H).error],
    ["arguments: the defaults", () => { const o = parseArgs(okArgs); return o.pr === "7" && o.head === H && o.timeout === 600 && o.interval === 60 && o.status === false && o.repo === undefined && o.since === undefined; }],
    ["arguments: every flag with its value", () => { const o = parseArgs([...okArgs, "--repo", "o/r", "--since", "2026-12-10T13:52:00Z", "--timeout", "30", "--interval", "5", "--status"]); return o.repo === "o/r" && o.since === "2026-12-10T13:52:00Z" && o.timeout === 30 && o.interval === 5 && o.status === true; }],
    ["arguments: a flag with no value is a usage error", () => usage("--pr", "7", "--head") && usage("--pr", "7", "--head", H, "--timeout") && usage(...okArgs, "--interval") && usage(...okArgs, "--repo") && usage(...okArgs, "--since") && usage("--head", H, "--pr")],
    ["arguments: a flag followed by another flag is a usage error", () => usage("--pr", "--head", H) && usage("--pr", "7", "--head", "--timeout", "5") && usage(...okArgs, "--timeout", "--interval", "5") && usage(...okArgs, "--repo", "--status") && usage(...okArgs, "--since", "--status")],
    ["arguments: values that are not what the flag takes are usage errors", () => usage("--pr", "x", "--head", H) && usage("--pr", "7", "--head", "zzzzzzz") && usage("--pr", "7", "--head", "529bc4") && usage(...okArgs, "--timeout", "0") && usage(...okArgs, "--timeout", "abc")
      && usage(...okArgs, "--interval", "-5") && usage(...okArgs, "--repo", "noslash") && usage(...okArgs, "--since", "yesterday") && usage(...okArgs, "--since", "12") && usage()],
    ["arguments: an unknown flag, a stray word and a flag given twice are usage errors", () => usage(...okArgs, "--wait") && usage(...okArgs, "extra") && usage(...okArgs, "--pr", "8")],
    ["arguments: --self-test wins", () => parseArgs(["--self-test"]).selfTest === true],
  ];

  let failed = 0;
  const total = cases.length + units.length;
  for (const [name, input, ok] of cases) {
    const { head, since, ...data } = input;
    const r = judge(data, head || H, since);
    let pass = false;
    try { pass = !!ok(r); } catch { pass = false; }
    if (!pass) failed++;
    console.log(`${pass ? "ok  " : "FAIL"} ${name}  ${JSON.stringify(r).slice(0, 260)}`);
  }
  for (const [name, fn] of units) {
    let pass = false;
    try { pass = !!fn(); } catch { pass = false; }
    if (!pass) failed++;
    console.log(`${pass ? "ok  " : "FAIL"} ${name}`);
  }
  console.log(failed ? `CUBIC_WAIT_SELFTEST_FAIL ${failed}/${total}` : `CUBIC_WAIT_SELFTEST_OK ${total}/${total}`);
  process.exit(failed ? 1 : 0);
}

async function main() {
  const o = parseArgs(process.argv.slice(2));
  if (o.selfTest) return selfTest();
  if (o.usage) {
    console.error(`cubic-wait: ${o.usage}`);
    console.error("usage: cubic-wait.mjs --pr <n> --head <sha> [--repo <owner/name>] [--since <ISO time>] [--timeout 600] [--interval 60] [--status]");
    process.exit(64);
  }
  const { pr, head, since, timeout, interval, status } = o;
  const deadline = Date.now() + timeout * 1000;
  let repo;
  try {
    repo = repoName(o.repo);
    if (!/^[^/\s]+\/[^/\s]+$/.test(repo)) throw new Error(`not an owner/name: ${repo}`);
  } catch (e) { console.error(`CUBIC_WAIT_ERR repo: ${String(e.stderr || e.message).trim().slice(0, 300)}`); process.exit(3); }
  for (;;) {
    let verdict;
    try {
      const checkRuns = flattenCheckRuns(ghPages(`repos/${repo}/commits/${head}/check-runs?per_page=100`));
      const st = checkState(checkRuns, head, since);
      // the reviews and the threads are read only once the check is done: until then they say nothing
      verdict = st.error || st.state !== "done" ? (st.error ? st : { done: false, state: st.state })
        : judge({ checkRuns, reviews: flattenPages(ghPages(`repos/${repo}/pulls/${pr}/reviews?per_page=100`), "reviews"), threads: ghThreads(repo, pr) }, head, since);
    } catch (e) {
      console.error(`CUBIC_WAIT_ERR read: ${String(e.stderr || e.message).trim().slice(0, 300)}`);
      process.exit(3);
    }
    if (verdict.error) { console.error(`CUBIC_WAIT_ERR ${verdict.error}`); process.exit(3); }
    if (verdict.done) { console.log(JSON.stringify(verdict)); process.exit(0); }
    if (status) {
      console.log(verdict.state === "running" ? `CUBIC_WAIT_STATUS running: a cubic review check on ${head.slice(0, 7)} is queued or in progress` : `CUBIC_WAIT_STATUS none: no cubic review check on ${head.slice(0, 7)}${since ? ` since ${since}` : ""}`);
      process.exit(verdict.state === "running" ? 4 : 5);
    }
    if (Date.now() + interval * 1000 > deadline) { console.error(`CUBIC_WAIT_TIMEOUT no completed cubic review check on ${head.slice(0, 7)} after ${timeout}s`); process.exit(2); }
    await new Promise((r) => setTimeout(r, interval * 1000));
  }
}

// run only as a script, so the functions above can be imported and tested
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
