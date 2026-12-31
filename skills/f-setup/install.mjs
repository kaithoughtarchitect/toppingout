#!/usr/bin/env node
// The Topping Out installer: copies the package into a repo, or upgrades an existing install.
// One Node script instead of the old bash block, so it runs the same on Windows, macOS and Linux.
//
//   node install.mjs --repo <repo> [--pkg <package>] [--dry-run]      install: copy only what's missing, never overwrite
//   node install.mjs --repo <repo> [--pkg <package>] --upgrade        upgrade plan (writes nothing)
//   node install.mjs --repo <repo> [--pkg <package>] --upgrade --apply
//   add --pull to an upgrade: first fast-forward the package checkout to its upstream (git fetch + merge --ff-only)
//   node install.mjs --repo <repo> [--pkg <package>] --check     read-only: is a newer package on its remote? what's new?
//   node install.mjs --self-test
//   add --addon deep-agents to install with the Deep Agents add-on (addons/deep-agents/README.md), and --starter
//   for its agent skeleton in a new project; add --addon burst for the Burst add-on (addons/burst/README.md)
//
// --pkg defaults to the package this script sits in (skills/f-setup/install.mjs); an installed copy needs --pkg.
// Install: every package file the repo doesn't have yet is copied (mapping in dest()); an existing file may carry
//   the repo's adaptations, so it is never replaced. The Logbook's cards, index and links are never touched.
//   Writes foreman/INSTALL-RECEIPT.txt and adds scratch/ and foreman/projects/*/progress.js (the board's progress bar
//   file, skills/f-board/progress.mjs) to .gitignore if git doesn't ignore them yet. An upgrade adds the second too.
// Upgrade: needs the package as a git checkout and the receipt's revision. Per file: missing -> add; unchanged since
//   the receipt -> replace; differs from both the old and the new package (adapted) -> kept, listed for a hand merge;
//   removed from the package -> deleted if unadapted, else listed. Refuses while a job is open (foreman/jobs/JOB_*.md
//   or foreman/ENDGAME-PENDING.md, or any lane's foreman/ENDGAME-PENDING-<lane>.md). With --apply it writes, then rewrites the receipt's revision line, and prints
//   every path to commit (new files included) under "== to commit".
// What's new: the plan and --check print the lines CHANGELOG.md gained between the receipt's revision and the package's.
// The Superintendent bot (addons/superintendent-bot) is kept in Orca's folder for it, outside the repo, so no upgrade of the
//   repo's files reaches it. --check says when this project's bot is behind, an upgrade is refused while that bot has a job
//   open or is at work, and the plan and --apply give the command that updates it (its own setup.mjs update).
// A git package must be clean: only its tracked files are copied, so the receipt's revision is exactly what was copied.
// Add-ons: recorded in the receipt's "addons:" line, so an upgrade includes them; the starter skeleton is copied once
//   and never upgraded (it becomes product code).
// Exit: 0 done (adapted files are reported, still exit 0); 1 refused because a job is open, an end game is owed or the bot is at work;
//   2 usage error, a package checkout with uncommitted changes, or a read error.

import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, realpathSync, statSync, unlinkSync, appendFileSync, mkdtempSync, rmSync, copyFileSync } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { homedir, tmpdir } from "node:os";
import { join, dirname, resolve, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const fail = (msg) => { console.error(`f-setup: ${msg}`); process.exit(2); };
const SCRIPTS = new Set(["scripts/cross-review-dispatch.mjs", "scripts/speak.ts", "scripts/speak-setup.ts", "scripts/bootstrap-env.ts"]);
const SKIP = /(^|\/)(\.git|__pycache__|scratch|node_modules)(\/|$)|\.(pyc|tmp|part)$|(^|\/)(\.DS_Store|Thumbs\.db|[a-z-]*-pick\.json)$/;
const LOGBOOK_DATA = /^foreman\/logbook\/(logbook_index\.md|logbook_links\.md|entries\/(?!.*-TEMPLATE\.md$)|archived\/|sessions\/)/; // card templates stay installable
const DIRS = ["foreman/jobs", "foreman/completed-jobs", "foreman/ideas", "foreman/projects", "foreman/handovers", "foreman/audits", "foreman/blueprints/ready", "foreman/blueprints/deferred", "foreman/commissions"];

export const ADDONS = new Set(["burst", "deep-agents"]);
const PROGRESS_IGNORE = "foreman/projects/*/progress.js";
const BURST_IGNORES = [".venv-burst/", "foreman/.burst", "foreman/.burst-times.json", "foreman/burst/__pycache__/"]; // the client's venv, this machine's switch and its test times
const STARTER_IGNORES = [".venv/", ".env", "data/", "*.db", ".langgraph_api/", "__pycache__/", "*.pyc", ".pytest_cache/"];

// package path -> repo path, or null when the file is not installed (html pages, the wiki, the site, generators).
// Add-ons install only when asked: their files map into the repo, the starter skeleton only with starter.
export function dest(p, { addons = new Set(), starter = false } = {}) {
  const a = p.match(/^addons\/([^/]+)\/(.*)$/);
  if (a) {
    if (!ADDONS.has(a[1]) || !addons.has(a[1])) return null; // the Gaffer add-on is not installed into a repo
    const r = a[2];
    if (a[1] === "burst") return /^test_/.test(r) ? null : "foreman/burst/" + r; // its tests are the package's own
    if (r.startsWith("skill/deep/")) return ".claude/skills/deep/" + r.slice("skill/deep/".length);
    if (r.startsWith("deepagents-ref/")) return r;
    if (r === "mcp.json") return ".mcp.json";
    if (r.startsWith("starter/")) return starter ? r.slice("starter/".length) : null;
    return null; // the add-on's own README
  }
  if (["AGENTS.md", "CONTRIBUTING.md", "ROADMAP.md", "CHANGELOG.md"].includes(p)) return null; // the package's own repo pages, never the project's
  if (p.startsWith("skills/") || p.startsWith("agents/")) return ".claude/" + p;
  if (SCRIPTS.has(p)) return p;
  if (p.startsWith("foreman/templates/") || p.startsWith("foreman/blueprints/") || p.startsWith("foreman/logbook/")) return p;
  if ((!p.includes("/") && p.endsWith(".md")) || /^(templates|snippets|examples)\//.test(p)) return "foreman/method/" + p;
  return null;
}

// the package's files: the tracked files of a clean git checkout, or every file of a plain folder (a download)
function packageFiles(pkg) {
  if (!revision(pkg)) return walk(pkg);
  if (git(pkg, "status", "--porcelain", "--untracked-files=no").toString().trim())
    fail(`the package at ${pkg} has uncommitted changes: commit or stash them first, so the receipt's revision matches what is copied`);
  return git(pkg, "ls-files", "-z").toString().split("\0").filter((p) => p && !SKIP.test(p));
}

function walk(root, base = root, out = []) {
  for (const name of readdirSync(root)) {
    const full = join(root, name), rel = relative(base, full).split(sep).join("/");
    if (SKIP.test(rel)) continue;
    if (statSync(full).isDirectory()) walk(full, base, out); else out.push(rel);
  }
  return out;
}

const norm = (b) => Buffer.from(b.toString("binary").replace(/\r\n/g, "\n"), "binary");
const same = (a, b) => norm(a).equals(norm(b));
const git = (cwd, ...a) => execFileSync("git", ["-C", cwd, ...a], { stdio: ["ignore", "pipe", "pipe"], maxBuffer: 1 << 28 });
const put = (file, data) => { mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, data); };

function revision(pkg) {
  try { return git(pkg, "rev-parse", "HEAD").toString().trim(); } catch { return null; }
}
function origin(pkg) {
  try { return git(pkg, "remote", "get-url", "origin").toString().trim(); } catch { return null; }
}

export function receiptRevision(repo) {
  const r = join(repo, "foreman/INSTALL-RECEIPT.txt");
  if (!existsSync(r)) return null;
  const m = readFileSync(r, "utf8").match(/^revision: ([0-9a-f]{7,40})\s*$/m);
  return m ? m[1] : null;
}

// ---------- this project's Superintendent bot ----------

const BOT = "addons/superintendent-bot";
const trueName = (p) => { try { return realpathSync.native(p); } catch { return null; } };
// one name for every working copy of a project: its repository's shared .git folder, and the project's place in it
const project = (dir) => {
  try { const [shared, place] = git(dir, "rev-parse", "--git-common-dir", "--show-prefix").toString().split(/\r?\n/); return `${trueName(resolve(dir, shared))}|${place}`; } catch { return null; }
};
/** The folder a project's other working copies were made from. */
export const mainFolder = (dir) => { try { return /^worktree (.+)$/m.exec(git(dir, "worktree", "list", "--porcelain").toString())[1]; } catch { return dir; } };

/** The bots on this computer that run this project: set up for this folder, or for another working copy of it (own). */
export function botsOf(repo, root = process.env.CREW_BOTS_ROOT || join(homedir(), ".orca", "bots")) {
  const json = (...f) => { try { return JSON.parse(readFileSync(join(root, ...f), "utf8")); } catch { return null; } };
  const here = trueName(repo), same = project(repo);
  return (existsSync(root) ? readdirSync(root).sort() : []).flatMap((id) => {
    const r = json(id, "crew", "receipt.json"), at = r?.records && trueName(r.records);
    if (!at || (at !== here && (!same || project(at) !== same))) return [];
    return [{ name: json(id, "bot.json")?.name || r.bot, folder: join(root, id), records: r.records, own: at !== here, commit: r.crew_commit, engine: r.engine || {} }];
  });
}

/** Whether this commit of the package holds a newer bot than the one installed. */
function botIsOlder(pkg, bot, tip) {
  const ask = (...a) => { try { return git(pkg, ...a).toString().trim(); } catch { return null; } };
  if (bot.commit && ask("cat-file", "-t", bot.commit) === "commit") {
    return ask("merge-base", "--is-ancestor", tip, bot.commit) === null && !!ask("diff", "--name-only", bot.commit, tip, "--", `${BOT}/bot`, `${BOT}/engine`);
  }
  // installed from a copy of the package with a history of its own: its scripts are compared instead
  const now = (ask("ls-tree", "--name-only", tip, `${BOT}/engine/`) || "").split("\n").filter(Boolean);
  return now.some((f) => createHash("sha256").update(git(pkg, "show", `${tip}:${f}`)).digest("hex").slice(0, 16) !== bot.engine[f.split("/").pop()]);
}

/** Why this bot, and its project with it, can't be updated now, and what to do about it; null when it can. */
export function botWaits(bot) {
  const states = join(bot.folder, "crew", "state"), me = process.env.ORCA_AGENT_SESSION_ID;
  const mine = me && existsSync(states) && readdirSync(states).some((f) => { try { return JSON.parse(readFileSync(join(states, f), "utf8")).chat === me; } catch { return false; } });
  if (mine) return `this is its own chat, and an update changes its instructions and its hooks. Open a normal session in the project's main folder, ${mainFolder(bot.records)}, and type /f-setup there`;
  let why = openJob(bot.records);
  if (why && !why.startsWith("a job is open")) return `${why}. Let it finish that. When its whole board is finished, type in its chat: top it out`;
  if (!why) {
    // the bot's own wake check knows whether it is in the middle of something
    const r = spawnSync(process.execPath, [join(bot.folder, "crew", "engine", "should-wake.mjs"), "--dry"], { encoding: "utf8", timeout: 60000, windowsHide: true, env: { ...process.env, ORCA_AGENT_SESSION_ID: "" } });
    why = /^no wake: (?:busy|builder): (.+)$/m.exec(r.stdout || "")?.[1];
  }
  if (!why) return null;
  // in a folder it shares, the open job may be another session's
  const whose = !bot.own && why.startsWith("a job is open") ? "If another session does that job, finish it there. If it is the bot's, type" : "Type";
  return `it isn't between two jobs: ${why}. ${whose} in its chat: "Stop when this job is done and its records are pushed. I want to update Topping Out." When it says that it has stopped, type /f-setup again`;
}

// the bot's own part of a plan and of an upgrade, which comes after the project's
function botSteps(pkg, repo, bots, log) {
  if (!bots.length || !existsSync(join(pkg, BOT, "setup", "setup.mjs"))) return;
  const cmd = `node "${join(pkg, BOT, "setup", "setup.mjs").split(sep).join("/")}" update --repo "${repo.split(sep).join("/")}"`;
  log(`== then this project's Orca bot: ${bots.map((b) => b.name + (b.own ? ` (in a working copy of its own, which isn't a job's: ${(trueName(b.records) ?? b.records).split(sep).join("/")})` : "")).join(", ")}`);
  log("   once the project's files are committed and on main, this says what changes in it, and does it with --apply on the owner's yes:");
  log(`   ${cmd}`);
}

// the CHANGELOG.md lines the package gained between two revisions (all of it when the old one had none)
export function whatsNew(pkg, from, to = "HEAD") {
  let had = true;
  try { git(pkg, "cat-file", "-e", `${from}:CHANGELOG.md`); } catch { had = false; }
  let lines;
  if (had) {
    lines = git(pkg, "diff", "--no-color", "-U0", from, to, "--", "CHANGELOG.md").toString().split("\n")
      .filter((l) => l.startsWith("+") && !l.startsWith("+++")).map((l) => l.slice(1));
  } else {
    try { lines = git(pkg, "show", `${to}:CHANGELOG.md`).toString().split("\n"); } catch { return []; }
    lines = lines.filter((l) => !/^# /.test(l));
  }
  while (lines.length && !lines[0].trim()) lines.shift();
  while (lines.length && !lines[lines.length - 1].trim()) lines.pop();
  return lines;
}

// fast-forward the package checkout to its upstream; refuse anything else
export function pullPackage(pkg, log = console.log) {
  if (!revision(pkg)) fail(`--pull needs the package as a git checkout; ${pkg} isn't one`);
  if (git(pkg, "status", "--porcelain", "--untracked-files=no").toString().trim()) fail(`the package at ${pkg} has uncommitted changes: commit or stash them first`);
  let up;
  try { up = git(pkg, "rev-parse", "--abbrev-ref", "@{u}").toString().trim(); } catch { fail(`the package checkout has no upstream branch to pull from (git -C "${pkg}" branch -u origin/main)`); }
  const before = revision(pkg);
  try { git(pkg, "fetch", "--quiet"); } catch (e) { fail(`couldn't fetch the package's remote: ${String(e.stderr || e.message).split("\n")[0]}`); }
  try { git(pkg, "merge", "--ff-only", "--quiet", up); } catch { fail(`the package checkout has diverged from ${up}: it can only be fast-forwarded. Resolve it by hand, or clone a fresh copy`); }
  const after = revision(pkg);
  log(after === before ? `f-setup: package already at the newest ${after.slice(0, 7)}` : `f-setup: package pulled ${before.slice(0, 7)} -> ${after.slice(0, 7)}`);
}

// read-only: compare the receipt's revision with the package's upstream
const brings = (pkg, repo, from, to) => {
  const opts = { addons: new Set(receiptAddons(readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8"))), starter: false };
  return git(pkg, "diff", "--name-only", from, to).toString().split("\n").some((f) => f && dest(f, opts) && !LOGBOOK_DATA.test(f));
};

export function checkUpdate(pkg, repo, log = console.log) {
  const have = receiptRevision(repo);
  if (!have) { log("f-setup: no receipt revision here, nothing to compare (install, or upgrade by hand)"); return 0; }
  let up;
  try { up = git(pkg, "rev-parse", "--abbrev-ref", "@{u}").toString().trim(); } catch { up = null; }
  if (up) { try { git(pkg, "fetch", "--quiet"); } catch { log("f-setup: couldn't reach the package's remote; compared with the local checkout only"); up = null; } }
  const tip = up ? git(pkg, "rev-parse", up).toString().trim() : revision(pkg);
  if (!tip) { log("f-setup: the package isn't a git checkout; can't tell"); return 0; }
  const has = (rev) => { try { return git(pkg, "cat-file", "-t", rev).toString().trim() === "commit"; } catch { return false; } };
  const known = has(have), behind = botsOf(repo).filter((b) => botIsOlder(pkg, b, tip)), names = behind.map((b) => b.name).join(", ");
  const news = (from) => { const w = has(from) ? whatsNew(pkg, from, tip) : []; if (w.length) { log("== what's new"); for (const l of w) log(`   ${l}`); } };
  // the project's own files have all there is: then only its bot can be behind
  const current = (why) => {
    if (!behind.length) { log(`f-setup: UP TO DATE${why}`); return 0; }
    log(`f-setup: UPDATE AVAILABLE for this project's Orca bot, ${names}; the project's own files have all of it already. Upgrade between jobs: /f-setup`);
    news(has(behind[0].commit) ? behind[0].commit : have);
    return 0;
  };
  if (tip.startsWith(have) || have.startsWith(tip)) return current(` at ${have.slice(0, 7)}`);
  const n = known ? git(pkg, "rev-list", "--count", `${have}..${tip}`).toString().trim() : "?";
  if (known) {
    if (!brings(pkg, repo, have, tip)) return current(`: the package's ${n} newer commit(s) change nothing here (the site, the package's own pages, or a bot that has it already)`);
  }
  log(`f-setup: UPDATE AVAILABLE: this repo is at ${have.slice(0, 7)}, the package at ${tip.slice(0, 7)} (${n} commit(s) newer). Upgrade between jobs: /f-setup, or install.mjs --upgrade --pull`);
  if (behind.length) log(`f-setup: this project's Orca bot, ${names}, is behind too: /f-setup updates it after the project's files`);
  news(have);
  return 0;
}

export function install(pkg, repo, { dryRun = false, log = console.log, addons = [], starter = false } = {}) {
  const logbookExists = existsSync(join(repo, "foreman/logbook"));
  const opts = { addons: new Set(addons), starter };
  const receipt = join(repo, "foreman/INSTALL-RECEIPT.txt");
  if (addons.length && existsSync(receipt)) {
    // an add-on joins an existing install only at the package revision the receipt names, or its files would look
    // adapted at the next upgrade
    const r = readFileSync(receipt, "utf8").match(/^revision: ([0-9a-f]{7,40})\s*$/m), rev = revision(pkg);
    if (rev && r && r[1] !== rev) fail(`this install is at ${r[1].slice(0, 7)} and the package at ${rev.slice(0, 7)}: upgrade first (--upgrade --apply), then add the add-on`);
  }
  const added = [], skeleton = new Set(), kept = new Set();
  for (const p of packageFiles(pkg).sort()) {
    const d = dest(p, opts);
    if (!d) continue;
    if (logbookExists && LOGBOOK_DATA.test(p)) continue; // an existing Logbook keeps its own cards, index and links
    if (existsSync(join(repo, d))) {
      kept.add(d.match(/^\.claude\/(skills|agents)\/[^/]+/)?.[0] || dirname(d));
      if (d === ".mcp.json" && !dryRun) log("kept .mcp.json (the repo has one): add its docs-langchain entry by hand, from the package's addons/deep-agents/mcp.json");
      continue;
    }
    added.push(d);
    if (p.startsWith("addons/deep-agents/starter/")) skeleton.add(d);
    if (!dryRun) { mkdirSync(dirname(join(repo, d)), { recursive: true }); copyFileSync(join(pkg, p), join(repo, d)); }
  }
  for (const d of added) log(`${dryRun ? "would install" : "installed"} ${d}`);
  if (dryRun) {
    for (const k of [...kept].sort()) log(`kept ${k} (already here, never overwritten)`);
    log(`f-setup: ${added.length} file(s) would be installed; nothing written`);
    return added;
  }
  for (const d of DIRS) mkdirSync(join(repo, d), { recursive: true });
  const rev = revision(pkg), url = origin(pkg);
  if (!existsSync(receipt) || added.length) {
    const head = existsSync(receipt) ? "" : [`package: ${pkg}${url ? ` (${url})` : ""}`, `revision: ${rev || "no git: " + new Date(statSync(join(pkg, "METHOD.md")).mtime).toISOString().slice(0, 10)}`, `installed: ${new Date().toISOString().slice(0, 10)}`, ""].join("\n") + "\n";
    // skeleton files are "starter" lines: product code, never part of a removal
    appendFileSync(receipt, head + added.map((d) => `${skeleton.has(d) ? "starter" : "installed"} ${d}\n`).join(""));
  }
  if (addons.length) {
    const cur = readFileSync(receipt, "utf8");
    const all = [...new Set([...receiptAddons(cur), ...addons])].sort().join(", ");
    writeFileSync(receipt, /^addons: .*$/m.test(cur) ? cur.replace(/^addons: .*$/m, `addons: ${all}`)
      : /^installed: .*$/m.test(cur) ? cur.replace(/^(installed: .*)$/m, `$1\naddons: ${all}`)
      : cur + `${cur.endsWith("\n") ? "" : "\n"}addons: ${all}\n`);
    if (skeleton.size) appendFileSync(receipt, `starter: deep-agents skeleton copied ${new Date().toISOString().slice(0, 10)} (product code from here on: upgrades never touch it)\n`);
  }
  ignoreScratch(repo, log);
  ignoreProgress(repo, log);
  if (addons.includes("burst")) ignoreLines(repo, BURST_IGNORES, "Burst: this machine's own files", log);
  if (starter) ignoreLines(repo, STARTER_IGNORES, "the agent skeleton's local files", log);
  log(`f-setup: ${added.length} file(s) installed`);
  return added;
}

export function receiptAddons(text) {
  const m = text.match(/^addons: (.*)$/m);
  return m ? m[1].split(",").map((s) => s.trim()).filter(Boolean) : [];
}

function ignoreLines(repo, lines, why, log) {
  const gi = join(repo, ".gitignore");
  const cur = existsSync(gi) ? readFileSync(gi, "utf8") : "";
  const have = new Set(cur.split(/\r?\n/).map((s) => s.trim()));
  const missing = lines.filter((l) => !have.has(l));
  if (!missing.length) return;
  appendFileSync(gi, `${cur && !cur.endsWith("\n") ? "\n" : ""}\n# ${why}\n${missing.join("\n")}\n`);
  log(`added ${missing.join(" ")} to .gitignore`);
}

function ignoreScratch(repo, log) {
  let ignored = false;
  try { git(repo, "check-ignore", "-q", "scratch/x"); ignored = true; } catch {}
  if (ignored) return;
  const gi = join(repo, ".gitignore");
  const cur = existsSync(gi) ? readFileSync(gi, "utf8") : "";
  appendFileSync(gi, `${cur && !cur.endsWith("\n") ? "\n" : ""}\n# Topping Out working files (plan checks, councils, the names files)\nscratch/\n`);
  log("added scratch/ to .gitignore");
}

// progress.js sits beside board.html and is rewritten many times a job (skills/f-board/progress.mjs): never a record.
// True when the line was added.
function ignoreProgress(repo, log) {
  try { git(repo, "check-ignore", "-q", "foreman/projects/x/progress.js"); return false; } catch {}
  const gi = join(repo, ".gitignore");
  const cur = existsSync(gi) ? readFileSync(gi, "utf8") : "";
  appendFileSync(gi, `${cur && !cur.endsWith("\n") ? "\n" : ""}\n# Topping Out: the running job's progress bar for board.html (rewritten many times a job)\n${PROGRESS_IGNORE}\n`);
  log(`added ${PROGRESS_IGNORE} to .gitignore`);
  return true;
}

export function openJob(repo) {
  // the one-lane lock and every lane's (foreman/ENDGAME-PENDING-<lane>.md, endgame.mjs --lane); any one blocks
  const fm = join(repo, "foreman");
  const locks = existsSync(fm) ? readdirSync(fm).filter((f) => /^ENDGAME-PENDING(-.+)?\.md$/.test(f)).sort().map((f) => `foreman/${f}`) : [];
  if (locks.length === 1) return `${locks[0]} exists (an end game is still owed)`;
  if (locks.length) return `${locks.join(", ")} exist (end games are still owed)`;
  const jobs = join(repo, "foreman/jobs");
  const open = existsSync(jobs) ? readdirSync(jobs).filter((f) => /^JOB_.*\.md$/.test(f)) : [];
  return open.length ? `a job is open (foreman/jobs/${open[0]})` : null;
}

export function upgradePlan(pkg, repo) {
  const receipt = join(repo, "foreman/INSTALL-RECEIPT.txt");
  if (!existsSync(receipt)) fail("no foreman/INSTALL-RECEIPT.txt: this repo has no install to upgrade (run without --upgrade)");
  const m = readFileSync(receipt, "utf8").match(/^revision: ([0-9a-f]{7,40})\s*$/m);
  if (!m) fail("the receipt has no git revision line, so there is no old package to diff against: upgrade by hand (SETUP.md §1)");
  const old = m[1];
  const opts = { addons: new Set(receiptAddons(readFileSync(receipt, "utf8"))), starter: false }; // the skeleton is product code: never upgraded
  let oldFiles;
  try { oldFiles = new Set(git(pkg, "ls-tree", "-r", "--name-only", old).toString().split("\n").filter(Boolean)); }
  catch { fail(`the package checkout doesn't have revision ${old} (fetch it, or upgrade by hand)`); }
  const oldBlob = (p) => git(pkg, "show", `${old}:${p}`);
  const plan = { add: [], replace: [], adapted: [], remove: [], removeAdapted: [], same: 0 };
  const now = packageFiles(pkg).filter((p) => dest(p, opts) && !LOGBOOK_DATA.test(p)).sort();
  for (const p of now) {
    const d = dest(p, opts), t = join(repo, d);
    if (!existsSync(t)) { plan.add.push([d, p]); continue; }
    const cur = readFileSync(t), neu = readFileSync(join(pkg, p));
    if (same(cur, neu)) { plan.same++; continue; }
    if (oldFiles.has(p) && same(oldBlob(p), neu)) { plan.same++; continue; } // the package didn't change it: the repo's version stands
    if (oldFiles.has(p) && same(cur, oldBlob(p))) plan.replace.push([d, p]); else plan.adapted.push([d, p]);
  }
  const nowSet = new Set(now);
  for (const p of [...oldFiles].sort()) {
    const d = dest(p, opts);
    if (!d || nowSet.has(p) || LOGBOOK_DATA.test(p) || !existsSync(join(repo, d))) continue;
    (same(readFileSync(join(repo, d)), oldBlob(p)) ? plan.remove : plan.removeAdapted).push(d);
  }
  return { old, plan };
}

export function upgrade(pkg, repo, { apply = false, log = console.log } = {}) {
  const bots = botsOf(repo), held = bots.map((b) => [b.name, botWaits(b)]).find(([, why]) => why);
  const busy = held ? `this project's Orca bot, ${held[0]}, can't be updated yet: ${held[1]}` : openJob(repo);
  if (busy) { log(`f-setup: REFUSED, ${busy}. Upgrade at a clean point: no job open, no end game owed.`); return 1; }
  const { old, plan } = upgradePlan(pkg, repo);
  const show = (k, label, list) => { log(`== ${label}: ${list.length}`); for (const x of list) log(`   ${Array.isArray(x) ? x[0] : x}`); };
  show("add", "add (new in the package)", plan.add);
  show("replace", "replace (unchanged here since the receipt)", plan.replace);
  show("adapted", "adapted here: kept, merge by hand (diff it against the package)", plan.adapted);
  show("remove", "remove (gone from the package, unadapted here)", plan.remove);
  show("removeAdapted", "gone from the package but adapted here: kept, decide by hand", plan.removeAdapted);
  log(`== unchanged: ${plan.same}`);
  const rev = revision(pkg);
  // whoever runs this goes by the installed text of the skill, which is the older one: from here on the package's counts
  const text = plan.replace.find(([d]) => d === ".claude/skills/f-setup/SKILL.md");
  // what is still to do comes before the news: an old install has a lot of it, and a long output gets cut
  const goOn = () => {
    if (text) log(`== this skill's own text is newer in the package: read ${join(pkg, text[1]).split(sep).join("/")} and go on by it from here`);
    botSteps(pkg, repo, bots, log);
    const news = whatsNew(pkg, old);
    if (news.length) { log("== what's new"); for (const l of news) log(`   ${l}`); }
  };
  if (!apply) { goOn(); log(`f-setup: upgrade plan ${old.slice(0, 7)} -> ${(rev || "?").slice(0, 7)}; ${brings(pkg, repo, old, rev) ? "nothing written (add --apply)" : "this project's own files have all of it already, so there is nothing to apply here"}`); return 0; }
  for (const [d, p] of [...plan.add, ...plan.replace]) put(join(repo, d), readFileSync(join(pkg, p)));
  for (const d of plan.remove) unlinkSync(join(repo, d));
  for (const d of DIRS) mkdirSync(join(repo, d), { recursive: true });
  const receipt = join(repo, "foreman/INSTALL-RECEIPT.txt");
  writeFileSync(receipt, readFileSync(receipt, "utf8").replace(/^revision: .*$/m, `revision: ${rev}`) + plan.add.map(([d]) => `installed ${d}\n`).join("") + `upgraded ${new Date().toISOString().slice(0, 10)}: ${old.slice(0, 7)} -> ${rev.slice(0, 7)}, ${plan.add.length} added, ${plan.replace.length} replaced, ${plan.remove.length} removed, ${plan.adapted.length + plan.removeAdapted.length} left for a hand merge\n`);
  const ignored = ignoreProgress(repo, log);
  const commit = ["foreman/INSTALL-RECEIPT.txt", ...(ignored ? [".gitignore"] : []), ...[...plan.add, ...plan.replace].map(([d]) => d), ...plan.remove].sort();
  log(`== to commit: ${commit.length} path(s), new files and removals included (stage exactly these: git add -A -- <path>)`);
  for (const d of commit) log(`   ${d}`);
  goOn();
  log(`f-setup: upgraded to ${rev.slice(0, 7)}`);
  return 0;
}

function selfTest() {
  const results = [];
  const check = (name, ok) => results.push(`${ok ? "ok" : "FAIL"} ${name}`);
  const tmp = mkdtempSync(join(tmpdir(), "f-setup-"));
  const quiet = () => {};
  process.env.CREW_BOTS_ROOT = join(tmp, "no-bots"); // never the real bots of whoever runs this
  try {
    const pkg = join(tmp, "pkg"), repo = join(tmp, "repo");
    const files = {
      "METHOD.md": "method v1\n", "RULES.md": "rules v1\n", "templates/WORK-ORDER.txt": "wo v1\n",
      "skills/f-a/SKILL.md": "a v1\n", "skills/f-b/SKILL.md": "b v1\n", "agents/x.md": "x v1\n", "skills/f-a/tool.mjs": "tool v1\n", "templates/AUDIT-REPORT.md": "report v1\n",
      "scripts/speak.ts": "speak\n", "scripts/build_site.py": "not installed\n", "docs/index.html": "not installed\n", "AGENTS.md": "not installed\n", "CONTRIBUTING.md": "not installed\n", "ROADMAP.md": "not installed\n",
      "foreman/templates/JOB-QUICK.md": "job v1\n", "foreman/logbook/logbook_index.md": "pkg index\n",
      "foreman/logbook/ARCHIVE-SYSTEM.md": "archive v1\n", "skills/f-a/__pycache__/c.pyc": "junk",
      "foreman/logbook/entries/insights/INSIGHT-TEMPLATE.md": "card template v1\n", "foreman/logbook/entries/insights/INSIGHT_a.md": "a card\n",
      "addons/deep-agents/README.md": "addon readme\n", "addons/deep-agents/skill/deep/SKILL.md": "deep v1\n",
      "addons/deep-agents/deepagents-ref/AGENTS.md": "ref v1\n", "addons/deep-agents/mcp.json": "{}\n",
      "addons/deep-agents/starter/src/agent/agent.py": "agent v1\n",
      "addons/burst/README.md": "burst readme\n", "addons/burst/burst_files.py": "burst v1\n", "addons/burst/burst-adapter.sh": "hook v1\n",
      "addons/burst/test_burst.py": "not installed\n", "addons/gaffer/gaffer.ts": "not installed\n",
      "skills/f-setup/SKILL.md": "how v1\n", "addons/superintendent-bot/bot/SOUL.md": "soul v1\n", "addons/superintendent-bot/setup/setup.mjs": "not installed\n",
    };
    for (const [p, c] of Object.entries(files)) put(join(pkg, p), c);
    git(tmp, "init", "-q", pkg);
    git(pkg, "add", "-A"); git(pkg, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "commit", "-q", "-m", "v1");
    const v1 = revision(pkg);
    mkdirSync(repo); git(tmp, "init", "-q", repo);
    put(join(repo, ".claude/skills/f-b/SKILL.md"), "b adapted\n"); // an existing adapted skill

    const first = install(pkg, repo, { log: quiet });
    check("install copies what's missing", first.includes("foreman/method/METHOD.md") && first.includes(".claude/skills/f-a/SKILL.md") && first.includes("scripts/speak.ts") && first.includes("foreman/logbook/logbook_index.md"));
    check("a skill's scripts and the templates install with it", first.includes(".claude/skills/f-a/tool.mjs") && first.includes("foreman/method/templates/AUDIT-REPORT.md") && first.includes(".claude/agents/x.md"));
    check("install skips the site, generators and caches", !first.some((d) => /build_site|docs\/|pycache/.test(d)));
    check("install skips the package's own repo pages", ["AGENTS.md", "CONTRIBUTING.md", "ROADMAP.md", "CHANGELOG.md"].every((n) => !first.includes(n) && !first.includes("foreman/method/" + n)));
    check("install never overwrites", readFileSync(join(repo, ".claude/skills/f-b/SKILL.md"), "utf8") === "b adapted\n");
    check("install makes the records folders, the audits folder included", DIRS.every((d) => existsSync(join(repo, d))) && DIRS.includes("foreman/audits"));
    check("install writes the receipt and ignores scratch", readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8").includes(`revision: ${v1}`) && readFileSync(join(repo, ".gitignore"), "utf8").includes("scratch/"));
    const progressLines = () => readFileSync(join(repo, ".gitignore"), "utf8").split(/\r?\n/).filter((l) => l === PROGRESS_IGNORE).length;
    check("install ignores the board's progress.js", progressLines() === 1);
    check("a second install adds no second progress.js line", install(pkg, repo, { log: quiet }).length === 0 && progressLines() === 1);
    check("a second install adds nothing", install(pkg, repo, { log: quiet }).length === 0 && readFileSync(join(repo, ".gitignore"), "utf8").match(/scratch\//g).length === 1);
    check("add-ons aren't installed unless asked", !first.some((d) => /deep|\.mcp\.json|agent\.py|addon|burst|gaffer|SOUL|setup\.mjs/.test(d)) && !readFileSync(join(repo, ".gitignore"), "utf8").includes("burst"));
    const withAddon = install(pkg, repo, { log: quiet, addons: ["deep-agents"] });
    check("--addon deep-agents installs the skill, the reference and .mcp.json, not the skeleton",
      withAddon.includes(".claude/skills/deep/SKILL.md") && withAddon.includes("deepagents-ref/AGENTS.md") && withAddon.includes(".mcp.json")
      && !withAddon.some((d) => /agent\.py|README/.test(d)) && /^addons: deep-agents$/m.test(readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8")));
    const withStarter = install(pkg, repo, { log: quiet, addons: ["deep-agents"], starter: true });
    check("--starter copies the skeleton once and ignores its local files", withStarter.length === 1 && withStarter[0] === "src/agent/agent.py" && /^starter src\/agent\/agent\.py$/m.test(readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8"))
      && readFileSync(join(repo, ".gitignore"), "utf8").includes(".venv/") && (readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8").match(/^addons: /gm) || []).length === 1);

    const withBurst = install(pkg, repo, { log: quiet, addons: ["burst"] });
    const ignores = readFileSync(join(repo, ".gitignore"), "utf8").split(/\r?\n/);
    check("--addon burst installs its files under foreman/burst, not its tests, and ignores this machine's own files",
      withBurst.sort().join(" ") === "foreman/burst/README.md foreman/burst/burst-adapter.sh foreman/burst/burst_files.py" && BURST_IGNORES.every((l) => ignores.includes(l)));
    check("two add-ons share one addons: line", /^addons: burst, deep-agents$/m.test(readFileSync(join(repo, "foreman/INSTALL-RECEIPT.txt"), "utf8")));
    put(join(repo, "foreman/burst/burst.json"), "{}\n"); // written by the setup, never a package file

    // v2 of the package: a changed file, an adapted file, a removed file, a new file, a changed logbook index
    put(join(repo, "foreman/method/RULES.md"), "rules adapted\n");
    put(join(repo, "foreman/logbook/logbook_index.md"), "repo index\n");
    put(join(pkg, "METHOD.md"), "method v2\n"); put(join(pkg, "RULES.md"), "rules v2\n");
    put(join(pkg, "skills/f-c/SKILL.md"), "c v2\n"); unlinkSync(join(pkg, "agents/x.md"));
    put(join(pkg, "foreman/logbook/logbook_index.md"), "pkg index v2\n");
    put(join(pkg, "foreman/logbook/entries/insights/INSIGHT-TEMPLATE.md"), "card template v2\n");
    put(join(pkg, "addons/deep-agents/deepagents-ref/AGENTS.md"), "ref v2\n");
    put(join(pkg, "addons/deep-agents/starter/src/agent/agent.py"), "agent v2\n");
    put(join(pkg, "addons/burst/burst_files.py"), "burst v2\n");
    put(join(pkg, "CHANGELOG.md"), "# Changelog\n\n## v2\n- two\n");
    git(pkg, "add", "-A"); git(pkg, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "commit", "-q", "-m", "v2");
    const { plan } = upgradePlan(pkg, repo);
    const names = (l) => l.map((x) => (Array.isArray(x) ? x[0] : x));
    check("upgrade plan sorts every case", names(plan.replace).includes("foreman/method/METHOD.md") && names(plan.adapted).includes("foreman/method/RULES.md")
      && names(plan.add).includes(".claude/skills/f-c/SKILL.md") && plan.remove.includes(".claude/agents/x.md") && !names(plan.replace).concat(names(plan.adapted)).some((d) => d.includes("logbook_index")));
    check("an installed add-on upgrades, its skeleton never does", names(plan.replace).includes("deepagents-ref/AGENTS.md")
      && !names(plan.replace).concat(names(plan.add), names(plan.adapted)).some((d) => d.includes("agent.py")));
    check("Burst upgrades too, and its settings file is left alone", names(plan.replace).includes("foreman/burst/burst_files.py")
      && !Object.values(plan).flat().flat().some((d) => String(d).includes("burst.json")));
    check("card templates upgrade, cards don't", names(plan.replace).includes("foreman/logbook/entries/insights/INSIGHT-TEMPLATE.md") && !names(plan.add).concat(names(plan.replace)).some((d) => d.includes("INSIGHT_a")));
    // a package with uncommitted changes is refused; an untracked package file is never installed
    const cli = (...a) => { try { execFileSync(process.execPath, [fileURLToPath(import.meta.url), ...a], { stdio: "pipe" }); return 0; } catch (e) { return e.status; } };
    put(join(pkg, "METHOD.md"), "method dirty\n");
    check("a dirty package is refused", cli("--repo", repo, "--pkg", pkg, "--dry-run") === 2);
    git(pkg, "checkout", "--", "METHOD.md");
    check("an add-on is refused on an install older than the package", cli("--repo", repo, "--pkg", pkg, "--addon", "deep-agents") === 2);
    put(join(pkg, "skills/f-new/SKILL.md"), "untracked\n");
    check("untracked package files are not installed", !install(pkg, repo, { dryRun: true, log: quiet }).some((d) => d.includes("f-new")));
    rmSync(join(pkg, "skills/f-new"), { recursive: true });
    put(join(repo, "foreman/jobs/JOB_2026-01-01_x.md"), "open\n");
    check("upgrade refuses while a job is open", upgrade(pkg, repo, { apply: true, log: quiet }) === 1 && readFileSync(join(repo, "foreman/method/METHOD.md"), "utf8") === "method v1\n");
    unlinkSync(join(repo, "foreman/jobs/JOB_2026-01-01_x.md"));
    put(join(repo, "foreman/ENDGAME-PENDING.md"), "job: 1\n");
    check("upgrade refuses while the one-lane end-game lock is open", openJob(repo) === "foreman/ENDGAME-PENDING.md exists (an end game is still owed)" && upgrade(pkg, repo, { apply: true, log: quiet }) === 1);
    unlinkSync(join(repo, "foreman/ENDGAME-PENDING.md"));
    put(join(repo, "foreman/ENDGAME-PENDING-B.md"), "job: 2\nlane: B\n");
    check("upgrade refuses while one lane's end-game lock is open, naming it", openJob(repo) === "foreman/ENDGAME-PENDING-B.md exists (an end game is still owed)" && upgrade(pkg, repo, { apply: true, log: quiet }) === 1);
    put(join(repo, "foreman/ENDGAME-PENDING-A.md"), "job: 3\nlane: A\n");
    check("upgrade names every lane's open lock", openJob(repo) === "foreman/ENDGAME-PENDING-A.md, foreman/ENDGAME-PENDING-B.md exist (end games are still owed)" && upgrade(pkg, repo, { apply: true, log: quiet }) === 1 && readFileSync(join(repo, "foreman/method/METHOD.md"), "utf8") === "method v1\n");
    unlinkSync(join(repo, "foreman/ENDGAME-PENDING-A.md"));
    unlinkSync(join(repo, "foreman/ENDGAME-PENDING-B.md"));
    check("what's new: the whole changelog when the old revision had none", whatsNew(pkg, v1).join("|") === "## v2|- two");
    const out = [];
    // an install from before the progress bar has no ignore line for it: the upgrade adds it and lists .gitignore
    writeFileSync(join(repo, ".gitignore"), readFileSync(join(repo, ".gitignore"), "utf8").split(/\r?\n/).filter((l) => l !== PROGRESS_IGNORE).join("\n"));
    const applied = upgrade(pkg, repo, { apply: true, log: (l) => out.push(l) });
    const toCommit = out.slice(out.findIndex((l) => l.startsWith("== to commit"))).map((l) => l.trim());
    check("the plan shows what's new", out.includes("== what's new") && out.includes("   - two"));
    check("apply lists every path to commit, new files and removals included", ["foreman/INSTALL-RECEIPT.txt", ".claude/skills/f-c/SKILL.md", "foreman/method/METHOD.md", ".claude/agents/x.md"].every((d) => toCommit.includes(d)) && !toCommit.includes("foreman/method/RULES.md"));
    const read = (p) => readFileSync(join(repo, p), "utf8").replace(/\r\n/g, "\n"); // a checkout may write CRLF
    check("upgrade applies", applied === 0 && read("foreman/method/METHOD.md") === "method v2\n" && existsSync(join(repo, ".claude/skills/f-c/SKILL.md")) && !existsSync(join(repo, ".claude/agents/x.md")));
    check("upgrade keeps adaptations and the Logbook index", read("foreman/method/RULES.md") === "rules adapted\n" && read("foreman/logbook/logbook_index.md") === "repo index\n");
    check("upgrade adds the progress.js ignore line an older install lacks, and lists .gitignore to commit", toCommit.includes(".gitignore") && progressLines() === 1);
    check("upgrade rewrites the receipt", read("foreman/INSTALL-RECEIPT.txt").includes(`revision: ${revision(pkg)}`));

    // --check and --pull against a clone that tracks the package
    const pc = join(tmp, "pc");
    git(tmp, "clone", "-q", pkg, pc);
    const v2 = revision(pkg);
    const said = [];
    checkUpdate(pc, repo, (l) => said.push(l));
    check("--check says up to date at the receipt's revision", said.some((l) => l.includes(`UP TO DATE at ${v2.slice(0, 7)}`)));
    put(join(pkg, "docs/index.html"), "site only v2\n");
    git(pkg, "add", "-A"); git(pkg, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "commit", "-q", "-m", "site");
    said.length = 0;
    checkUpdate(pc, repo, (l) => said.push(l));
    check("--check ignores a newer commit that changes only the site", said.some((l) => l.includes("UP TO DATE") && l.includes("change nothing here (the site,")));
    put(join(pkg, "CHANGELOG.md"), "# Changelog\n\n## v3\n- three\n\n## v2\n- two\n"); put(join(pkg, "METHOD.md"), "method v3\n");
    git(pkg, "add", "-A"); git(pkg, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "commit", "-q", "-m", "v3");
    said.length = 0;
    checkUpdate(pc, repo, (l) => said.push(l));
    check("--check sees the newer upstream and only its new changelog lines", said.some((l) => l.includes("UPDATE AVAILABLE") && l.includes("2 commit(s) newer")) && said.includes("   - three") && !said.includes("   - two") && revision(pc) === v2);
    pullPackage(pc, quiet);
    check("--pull fast-forwards the package checkout", revision(pc) === revision(pkg));

    // this project's Superintendent bot, known by the receipt its own setup leaves in Orca's folder for it
    process.env.CREW_BOTS_ROOT = join(tmp, "bots");
    const as = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath="];
    const bot = (name, records, commit) => put(join(tmp, "bots", name, "crew/receipt.json"), JSON.stringify({ bot: name, records, crew_commit: commit }));
    const told = (fn) => { said.length = 0; const code = fn((l) => said.push(l)); return [code, ...said].join("\n"); };
    upgrade(pkg, repo, { apply: true, log: quiet });
    git(repo, "add", "-A"); git(repo, ...as, "commit", "-q", "-m", "installed"); git(repo, "worktree", "add", "-q", "-b", "side", join(tmp, "side"));
    const v3 = revision(pkg);
    bot("ours", repo, v3); bot("beside", join(tmp, "side"), v3); bot("theirs", pkg, v1);
    check("this project's bots are found, in another working copy too, and no other project's", botsOf(repo).map((b) => `${b.name} ${b.own}`).join(", ") === "beside true, ours false");
    check("--check doesn't speak of a bot that is as new as the package", told((log) => checkUpdate(pc, repo, log)) === `0\nf-setup: UP TO DATE at ${v3.slice(0, 7)}`);
    put(join(pc, "addons/superintendent-bot/bot/SOUL.md"), "soul of a version of one's own\n"); git(pc, ...as, "commit", "-qam", "mine"); bot("ours", repo, revision(pc)); bot("beside", join(tmp, "side"), revision(pc));
    check("nor of one that is newer than the package's remote", told((log) => checkUpdate(pc, repo, log)) === `0\nf-setup: UP TO DATE at ${v3.slice(0, 7)}`);
    git(pc, "reset", "-q", "--hard", "@{u}"); bot("ours", repo, v3); bot("beside", join(tmp, "side"), v3);
    put(join(pkg, "addons/superintendent-bot/bot/SOUL.md"), "soul v4\n"); put(join(pkg, "CHANGELOG.md"), "# Changelog\n\n## v4\n- four\n\n## v3\n- three\n\n## v2\n- two\n");
    git(pkg, "add", "-A"); git(pkg, ...as, "commit", "-q", "-m", "v4");
    const only = told((log) => checkUpdate(pc, repo, log));
    check("--check says when only the bot is behind, with what's new", /^0\nf-setup: UPDATE AVAILABLE for this project's Orca bot, beside, ours;/.test(only) && only.includes("   - four") && !only.includes("UP TO DATE"));
    put(join(tmp, "side/foreman/jobs/JOB_2026-01-03_y.md"), "open\n");
    check("upgrade refuses while the bot has a job open in a working copy of its own, and says what to type", /^1\nf-setup: REFUSED, this project's Orca bot, beside, can't be updated yet: it isn't between two jobs: a job is open \(foreman\/jobs\/JOB_2026-01-03_y\.md\)\. Type in its chat: /.test(told((log) => upgrade(pkg, repo, { apply: true, log }))));
    unlinkSync(join(tmp, "side/foreman/jobs/JOB_2026-01-03_y.md"));
    check("an upgrade gives the bot's own step, before the news", /^0\n[^]*\n== to commit: [^]*\n== then this project's Orca bot: beside \(in a working copy of its own, [^\n]*\), ours\n[^\n]*\n {3}node "[^"\n]*\/addons\/superintendent-bot\/setup\/setup\.mjs" update --repo "[^"\n]*"\n== what's new\n[^]*- four\nf-setup: upgraded to \w{7}$/.test(told((log) => upgrade(pkg, repo, { apply: true, log }))));
    check("with nothing new for the repo itself, the plan doesn't ask for --apply", told((log) => upgrade(pkg, repo, { log })).endsWith("so there is nothing to apply here"));
    put(join(pkg, "skills/f-setup/SKILL.md"), "how v5\n"); git(pkg, ...as, "commit", "-qam", "v5");
    const newer = (o) => told((log) => upgrade(pkg, repo, { ...o, log })).split("\n").filter((l) => /^== this skill's own text is newer in the package: read .*\/skills\/f-setup\/SKILL\.md and go on by it from here$/.test(l)).length;
    check("whoever goes by an older text of this skill is sent to the package's", [newer({}), newer({ apply: true }), newer({})].join() === "1,1,0");
  } catch (e) { results.push(`FAIL exception: ${e.message.split("\n")[0]}`); }
  finally { rmSync(tmp, { recursive: true, force: true }); }
  console.log(results.join("\n"));
  process.exit(results.every((r) => r.startsWith("ok")) ? 0 : 1);
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)); } catch { return false; } })();
const argv = process.argv.slice(2);
if (!isMain) { /* the bot's setup takes a few functions from here */ }
else if (argv[0] === "--self-test") selfTest();
else {
  let repo, pkg, dryRun = false, up = false, apply = false, starter = false, pull = false, check = false;
  const addons = [];
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--repo") repo = argv[++i];
    else if (argv[i] === "--pkg") pkg = argv[++i];
    else if (argv[i] === "--dry-run") dryRun = true;
    else if (argv[i] === "--upgrade") up = true;
    else if (argv[i] === "--apply") apply = true;
    else if (argv[i] === "--pull") pull = true;
    else if (argv[i] === "--check") check = true;
    else if (argv[i] === "--addon") { const a = argv[++i]; if (!ADDONS.has(a)) fail(`unknown add-on ${a}; known: ${[...ADDONS].join(", ")}`); addons.push(a); }
    else if (argv[i] === "--starter") starter = true;
    else fail(`unknown argument ${argv[i]}`);
  }
  if (!repo) fail("usage: --repo <repo> [--pkg <package>] [--dry-run] [--addon deep-agents [--starter]] [--addon burst] | --upgrade [--pull] [--apply] | --check | --self-test");
  if (!pkg) pkg = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
  pkg = resolve(pkg); repo = resolve(repo);
  if (!existsSync(join(pkg, "METHOD.md")) || !existsSync(join(pkg, "skills"))) fail(`${pkg} is not the Topping Out package (no METHOD.md and skills/): pass --pkg`);
  if (!existsSync(repo)) fail(`no such repo folder: ${repo}`);
  if (pkg === repo) fail("--repo is the package itself");
  if (apply && !up) fail("--apply goes with --upgrade");
  if (pull && !up) fail("--pull goes with --upgrade");
  if (check && (up || dryRun || addons.length || starter)) fail("--check runs alone (read-only)");
  if (check) process.exit(checkUpdate(pkg, repo));
  if (pull) pullPackage(pkg);
  if (starter && !addons.includes("deep-agents")) fail("--starter goes with --addon deep-agents");
  if (up && (addons.length || starter)) fail("an upgrade takes its add-ons from the receipt; add one with a plain install (--addon), then upgrade");
  process.exit(up ? upgrade(pkg, repo, { apply }) : (install(pkg, repo, { dryRun, addons, starter }), 0));
}
