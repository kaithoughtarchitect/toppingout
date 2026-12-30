#!/usr/bin/env node
/**
 * audit-dispatch.mjs: runs /f-audit's seats from other model families (phases 3 and 5), one assignment per
 * component, each in its own folder. Built on the plan check's runner (skills/f-plancheck/plancheck-dispatch.mjs:
 * `runPreflight`, `dispatchSeat`, `killLiveChildren`), with the audit's own output shape.
 *
 *   node audit-dispatch.mjs --plan <plan.json> --out <dir> --cwd <the audit's worktree at the pin> [--concurrency <n>] [--timeout <ms>]
 *                           [--effort low|medium|high] [--wait-ms <ms>] [--max-waits <n>] [--rerun-changed] [--dry-run]
 *   node skills/f-audit/audit-dispatch.test.mjs        (its tests)
 *
 * plan.json (the foreman writes it under scratch/audit-<stamp>/, git-ignored: it names seats):
 *   { "kind": "find" | "refute",
 *     "families": { "A": "<the host's family>", "B": "<another family>" },   label -> a family the roster knows
 *     "cap_usd": 0,                                                          the owner's cap for paid seats; 0 means $0 seats only
 *     "assignments": [ { "id": "<component id>", "assignment": "<path to its assignment file>",
 *                        "seat": { "id": "<roster id>", "door": "<roster door>" },
 *                        "finder_families": ["A"] } ] }                      refute only: the families that raised the finding
 *
 * What it guarantees, stated plainly: no seat can write. Every door runs with the plan check's read-only flags;
 * the Claude seat gets Read, Grep and Glob and no Bash; codex runs in its read-only sandbox (it reads through
 * shell commands and inherits the operator's config). The seats read files under --cwd, so --cwd is the checkout
 * /f-audit cut at the pin, never a checkout that may have moved. They do read the whole repo: the foreman tells the
 * owner so before the run, and every assignment carries the plan check's clause on local credential files.
 *
 * What it does:
 *   - at most 30 assignments in a plan (the audit's hard cap on agents);
 *   - one preflight per seat, then each assignment runs on its own copy of the seat (the runner writes per-run
 *     fields onto it), in <out>/<id>/, with a concurrency cap (default 3);
 *   - a skeptic of a finder's own family is refused before anything runs;
 *   - a paid seat is refused unless the plan names a cap. Paid assignments run one at a time, whatever the
 *     concurrency, and none starts once the spend read so far reaches the cap: so the spend can pass the cap by
 *     at most one assignment's cost. A paid assignment that was cut off (timed out, killed, over its output
 *     limit) has an unknown spend: no further paid assignment starts in that run;
 *   - a usage limit is a pause: it waits (--wait-ms, default 15 minutes) and tries again, up to --max-waits
 *     (default 8) times, then leaves the assignment `paused`. It is never dropped silently;
 *   - a state file, <out>/state.json, is written after every change: running the same command again skips what
 *     is done (the same assignment bytes, status ok) and runs the rest. An assignment that is done and whose
 *     file has since changed is refused, because running it would overwrite its answer: a repair round goes to
 *     a fresh --out. --rerun-changed runs it here anyway;
 *   - on SIGINT or SIGTERM it kills every seat process still running, writes the state and exits 130.
 * It writes <out>/gate-inputs.json (find) or <out>/verdict-inputs.json (refute) for audit-gate.mjs, and prints a
 * seats line with family labels only (no model or vendor name), to paste into the run record.
 *
 * Exit codes: 0 every assignment ok · 1 refused or failed before running (a bad plan, a family breach) ·
 * 2 bad usage · 3 some assignments omitted · 4 some assignments paused on a usage limit (run again later) · 130 interrupted.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { resolvePlayerVendor } from "../f-plancheck/plancheck-pick.mjs";
import { buildArgvForSeat, dispatchSeat, killLiveChildren, resolvePlancheckPiDir, resolveSeats, runPreflight, scrubSecrets } from "../f-plancheck/plancheck-dispatch.mjs";
import { hasAuditShape } from "./audit-gate.mjs";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const ROSTER_PATH = path.join(DIR, "..", "f-plancheck", "plancheck-roster.json");

export const MAX_AGENTS = 30;
export const CLAUDE_AUDIT_TOOLS = "Read,Grep,Glob";
export const AUDIT_PROMPT_LINE = "Do the read-only audit assignment in {assignment} exactly as written. Read that file first. Answer in your reply text, in the shape it specifies (not in a file or an artifact).";
const ID_RE = /^[a-z0-9][a-z0-9._-]{0,47}$/;
const DEFAULTS = Object.freeze({ concurrency: 3, timeoutMs: 3_600_000, waitMs: 15 * 60_000, maxWaits: 8 });

class PlanError extends Error {}

/**
 * Pure. Checks a plan against the roster and returns its assignments resolved:
 * [{id, assignment, seat (resolved, with `family` and `paid`), finderFamilies}]. Throws PlanError on any breach.
 */
export function resolvePlan(plan, roster) {
  if (!plan || typeof plan !== "object") throw new PlanError("the plan is not an object");
  if (plan.kind !== "find" && plan.kind !== "refute") throw new PlanError(`kind must be "find" or "refute", got ${JSON.stringify(plan.kind)}`);
  const list = plan.assignments;
  if (!Array.isArray(list) || !list.length) throw new PlanError("assignments must be a non-empty list");
  if (list.length > MAX_AGENTS) throw new PlanError(`${list.length} assignments: the audit's hard cap is ${MAX_AGENTS} agents. Make the components larger`);
  const cap = plan.cap_usd ?? 0;
  if (typeof cap !== "number" || !(cap >= 0)) throw new PlanError("cap_usd must be a number of dollars, 0 or more");
  const families = plan.families;
  if (!families || typeof families !== "object" || !Object.keys(families).length) throw new PlanError('families must map each label to a family, e.g. {"A": "<the host family>", "B": "<another>"}');
  const labelOf = new Map();
  for (const [label, name] of Object.entries(families)) {
    if (!/^[A-Z]$/.test(label)) throw new PlanError(`family label ${JSON.stringify(label)} must be one capital letter`);
    const vendor = resolvePlayerVendor(String(name), roster);
    if (!vendor) throw new PlanError(`family ${label} (${JSON.stringify(name)}) did not resolve to a family the roster knows`);
    if (labelOf.has(vendor)) throw new PlanError(`families ${labelOf.get(vendor)} and ${label} are the same family: two labels must be two families`);
    labelOf.set(vendor, label);
  }
  const byId = Object.fromEntries((roster.models || []).map((m) => [m.id, m]));
  const seen = new Set(), out = [];
  for (const a of list) {
    if (!a || !ID_RE.test(String(a.id || ""))) throw new PlanError(`assignment id ${JSON.stringify(a && a.id)} must be lower-case letters, digits, dots, dashes or underscores`);
    if (seen.has(a.id)) throw new PlanError(`assignment id ${a.id} is used twice`);
    seen.add(a.id);
    if (!a.assignment || typeof a.assignment !== "string") throw new PlanError(`assignment ${a.id} names no assignment file`);
    const r = resolveSeats({ seats: [a.seat] }, roster);
    if (!r.ok) throw new PlanError(`assignment ${a.id}: ${r.reason}`);
    const seat = r.seats[0];
    const family = labelOf.get(seat.vendor);
    if (!family) throw new PlanError(`assignment ${a.id}: seat ${seat.id} is of a family the plan's "families" does not label`);
    const paid = (byId[seat.id] || {}).cost !== "subscription";
    if (paid && cap === 0) throw new PlanError(`assignment ${a.id}: seat ${seat.id} is paid and the plan names no cap ($0 seats only unless the owner names one at the start)`);
    const finderFamilies = Array.isArray(a.finder_families) ? a.finder_families.map(String) : [];
    if (plan.kind === "refute") {
      const unknown = finderFamilies.filter((x) => !(x in families));
      if (unknown.length) throw new PlanError(`assignment ${a.id}: finder_families names ${unknown.join(", ")}, which the plan's "families" does not label`);
      if (!finderFamilies.length) throw new PlanError(`assignment ${a.id}: a refute assignment names the families that raised the finding (finder_families)`);
      if (finderFamilies.includes(family)) throw new PlanError(`assignment ${a.id}: the skeptic (family ${family}) is of a finder's own family. Seat another family, or mark the finding "single family: not independently checked"`);
    }
    out.push({ id: a.id, assignment: a.assignment, seat: { ...seat, family, paid }, finderFamilies });
  }
  return out;
}

const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");
const isUsageLimit = (seat) => seat.status !== "ok" && /^usage limit:/.test(seat.reason || "");

function writeAtomic(file, text) {
  const tmp = `${file}.tmp`;
  fs.writeFileSync(tmp, text);
  fs.renameSync(tmp, file);
}

/**
 * Runs a resolved plan. `opts`: {kind, outDir, cwd, env, capUsd, concurrency, timeoutMs, waitMs, maxWaits, dryRun, log},
 * and for tests {preflight, dispatch, sleep}. Returns {results: [{id, family, status, ...}], spendUsd}.
 */
export async function runPlan(assignments, opts) {
  const o = { ...DEFAULTS, env: process.env, capUsd: 0, log: console.log, preflight: runPreflight, dispatch: dispatchSeat,
    sleep: (ms) => new Promise((r) => setTimeout(r, ms)), ...opts };
  fs.mkdirSync(o.outDir, { recursive: true });
  const statePath = path.join(o.outDir, "state.json");
  let state = { version: 1, kind: o.kind, assignments: {} };
  if (fs.existsSync(statePath)) {
    const prior = JSON.parse(fs.readFileSync(statePath, "utf8"));   // a state file that can't be read is an error, never "nothing done"
    if (prior.kind !== o.kind) throw new PlanError(`${statePath} is from a "${prior.kind}" run: use a fresh --out for a "${o.kind}" run`);
    state = prior;
  }
  const save = () => writeAtomic(statePath, `${JSON.stringify(state, null, 2)}\n`);
  const shape = (text) => hasAuditShape(text, o.kind);

  // an answer already here is never overwritten by accident: changed assignment text for a finished id is refused
  for (const a of assignments) {
    a.bytes = fs.readFileSync(a.abs);
    a.sha = sha256(a.bytes);
    const prior = state.assignments[a.id];
    if (!o.rerunChanged && !o.dryRun && prior && prior.status === "ok" && prior.assignment_sha256 !== a.sha && fs.existsSync(path.join(o.outDir, a.id, prior.log)))
      throw new PlanError(`assignment ${a.id}: ${o.outDir} already holds its answer, to different assignment text, and running it here would overwrite that answer. A repair round goes to a fresh --out (for example a "repair" folder beside this one); to run it again here on purpose, pass --rerun-changed`);
  }

  // one preflight per seat
  const preflights = new Map();
  for (const a of assignments) {
    if (preflights.has(a.seat.id)) continue;
    // eslint-disable-next-line no-await-in-loop -- a handful of seats, and each prints its own line
    const pf = await o.preflight(a.seat, { env: o.env, cwd: o.cwd });
    preflights.set(a.seat.id, pf);
    o.log(`AUDIT_DISPATCH_SEAT family ${a.seat.family} preflight=${pf.ok ? "ok" : `fail: ${scrubSecrets(pf.reason)}`}`);
  }

  const pausedUntil = new Map();   // door -> time: a usage limit on a door holds every assignment on it
  const results = new Map();
  let spendUsd = Object.values(state.assignments).reduce((sum, s) => sum + (s.spend_usd || 0), 0);
  let spendUnknown = 0;   // paid assignments cut off in this run before their usage could be read
  const record = (a, entry) => {
    // what an assignment has cost is never forgotten: an entry written without it keeps the earlier figure
    const kept = entry.spend_usd == null && state.assignments[a.id] && state.assignments[a.id].spend_usd != null ? { spend_usd: state.assignments[a.id].spend_usd } : {};
    state.assignments[a.id] = { ...entry, ...kept, family: a.seat.family, assignment_sha256: a.sha };
    results.set(a.id, { id: a.id, ...state.assignments[a.id] });
    save();
  };

  async function runOne(a) {
    const bytes = a.bytes;
    const prior = state.assignments[a.id];
    if (prior && prior.status === "ok" && prior.assignment_sha256 === a.sha && fs.existsSync(path.join(o.outDir, a.id, prior.log))) {
      results.set(a.id, { id: a.id, ...prior, skipped: true });
      o.log(`AUDIT_DISPATCH ${a.id} family ${a.seat.family} -> ok (done in an earlier run, not run again)`);
      return;
    }
    const pf = preflights.get(a.seat.id);
    if (!pf.ok) return record(a, { status: "omitted", reason: `preflight failed: ${scrubSecrets(pf.reason)}`, waits: 0 });
    const outDir = path.join(o.outDir, a.id);
    if (o.dryRun) {
      // what would run, and nothing started: the seat's exact arguments, as the plan check's --dry-run prints them
      const argv = buildArgvForSeat({ ...a.seat }, { cwd: o.cwd, outDir, absAssignmentPath: a.abs, claudeTools: CLAUDE_AUDIT_TOOLS, promptLine: AUDIT_PROMPT_LINE });
      o.log(`AUDIT_DISPATCH ${a.id} family ${a.seat.family} argv: ${JSON.stringify(argv.map((x) => scrubSecrets(x)))}`);
      return record(a, { status: "dry-run", waits: 0 });
    }
    fs.mkdirSync(outDir, { recursive: true });
    let waits = 0;
    let spentHere = (prior && prior.spend_usd) || 0;   // what this assignment has cost, earlier runs and waits included
    for (;;) {
      const until = pausedUntil.get(a.seat.doorSlug) || 0;
      // eslint-disable-next-line no-await-in-loop -- the wait is the point
      if (until > Date.now()) await o.sleep(until - Date.now());
      if (a.seat.paid && spendUsd >= o.capUsd) return record(a, { status: "omitted", reason: `not run: the spend read so far ($${spendUsd.toFixed(4)}) has reached the cap ($${o.capUsd})`, waits });
      if (a.seat.paid && spendUnknown) return record(a, { status: "omitted", reason: "not run: an earlier paid assignment in this run was cut off before its usage could be read, so what it cost is unknown and the cap can't be held. Check what was spent, then run the same command again", waits });
      // a copy per assignment: the runner writes attempts, status and its last-message path onto the seat
      const seat = { ...a.seat, _invocation: pf.invocation };
      const ctx = { cwd: o.cwd, outDir, env: o.env, timeoutMs: o.timeoutMs, assignmentBytes: bytes, absAssignmentPath: a.abs,
        shapeCheck: shape, claudeTools: CLAUDE_AUDIT_TOOLS, promptLine: AUDIT_PROMPT_LINE };
      seat._doorArgv = buildArgvForSeat(seat, ctx);
      record(a, { status: "running", waits });
      try {
        // eslint-disable-next-line no-await-in-loop -- a retry only follows a usage-limit wait
        await o.dispatch(seat, ctx);
      } catch (err) {
        seat.status = "omitted";
        seat.reason = `artifact write failed: ${scrubSecrets(err && err.message ? err.message : String(err))}`;
      }
      const spent = seat.spend_usd || 0;
      spendUsd += spent;
      spentHere += spent;
      // a paid seat that was cut off never reported the usage of the turn in flight: its spend is not known
      const unknown = a.seat.paid && seat.status !== "ok" && (seat.spend_usd == null || (seat.attempts || []).some((t) => t && (t.timed_out || t.output_limited || t.killed_unconfirmed)));
      if (unknown) spendUnknown++;
      const entry = { status: seat.status, waits, attempts: (seat.attempts || []).length, ...(seat.status === "ok" ? { log: seat.log } : {}),
        ...(seat.reason ? { reason: scrubSecrets(seat.reason) } : {}), ...(seat.spend_usd != null || spentHere ? { spend_usd: Math.round(spentHere * 1e6) / 1e6 } : {}), ...(unknown ? { spend_unknown: true } : {}) };
      fs.writeFileSync(path.join(outDir, "dispatch.json"), `${JSON.stringify({ assignment: a.id, kind: o.kind, family: a.seat.family, seat: { id: seat.id, door: seat.door, model: seat.model }, ...entry, attempt_records: seat.attempts || [] }, null, 2)}\n`);
      if (!isUsageLimit(seat)) return record(a, entry);
      if (waits >= o.maxWaits) return record(a, { ...entry, status: "paused", reason: `${entry.reason}; waited ${waits} time(s). Run the same command again when the limit has reset` });
      waits++;
      pausedUntil.set(a.seat.doorSlug, Date.now() + o.waitMs);
      record(a, { ...entry, status: "waiting", waits });
      o.log(`AUDIT_DISPATCH ${a.id} family ${a.seat.family} -> waiting on a usage limit (wait ${waits} of ${o.maxWaits}, ${Math.round(o.waitMs / 60000)} min): ${entry.reason}`);
    }
  }

  // paid assignments take turns, so the cap is checked against everything spent before each one starts
  let paidTurn = Promise.resolve();
  const runPaid = async (a) => {
    const before = paidTurn;
    let done;
    paidTurn = new Promise((r) => { done = r; });
    await before;
    try { await runOne(a); } finally { done(); }
  };
  const queue = [...assignments];
  const worker = async () => { for (let a = queue.shift(); a; a = queue.shift()) await (a.seat.paid ? runPaid(a) : runOne(a)); };   // eslint-disable-line no-await-in-loop
  await Promise.all(Array.from({ length: Math.max(1, Math.min(o.concurrency, assignments.length)) }, worker));

  const out = assignments.map((a) => results.get(a.id));
  for (const r of out) if (!r.skipped) o.log(`AUDIT_DISPATCH ${r.id} family ${r.family} -> ${r.status}${r.reason ? ` (${r.reason})` : ""}${r.waits ? `, after ${r.waits} wait(s)` : ""}`);
  const inputs = out.filter((r) => r.status === "ok").map((r) => ({ file: path.join(o.outDir, r.id, r.log), family: r.family, component: r.id }));
  fs.writeFileSync(path.join(o.outDir, o.kind === "find" ? "gate-inputs.json" : "verdict-inputs.json"), `${JSON.stringify(inputs, null, 2)}\n`);
  return { results: out, spendUsd, spendUnknown };
}

/** Pure. The seats line for the run record: family labels and counts, never a model or a vendor. */
export function seatsLine(kind, results) {
  const by = new Map();
  for (const r of results) {
    const c = by.get(r.family) || { ok: 0, omitted: 0, paused: 0 };
    if (r.status === "ok") c.ok++; else if (r.status === "paused") c.paused++; else c.omitted++;
    by.set(r.family, c);
  }
  const part = ([f, c]) => `family ${f}: ${c.ok} ok${c.omitted ? `, ${c.omitted} omitted` : ""}${c.paused ? `, ${c.paused} paused` : ""}`;
  return `${kind === "find" ? "finders" : "skeptics"} through the dispatcher: ${[...by.entries()].sort().map(part).join(" · ")}`;
}

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 && process.argv[i + 1] && !process.argv[i + 1].startsWith("--") ? process.argv[i + 1] : fallback;
}

async function main() {
  const planArg = arg("plan"), outArg = arg("out"), cwdArg = arg("cwd");
  if (!planArg || !outArg || !cwdArg) {
    console.error("AUDIT_DISPATCH_USAGE audit-dispatch.mjs --plan <plan.json> --out <dir> --cwd <the audit's worktree at the pin> [--concurrency <n>] [--timeout <ms>] [--effort low|medium|high] [--wait-ms <ms>] [--max-waits <n>] [--rerun-changed] [--dry-run]");
    process.exit(2);
  }
  const num = (name, fallback) => { const v = arg(name); if (v === undefined) return fallback; if (!/^\d+$/.test(v)) { console.error(`AUDIT_DISPATCH_USAGE --${name} must be a whole number, got '${v}'`); process.exit(2); } return Number(v); };
  const opts = { concurrency: num("concurrency", DEFAULTS.concurrency), timeoutMs: num("timeout", DEFAULTS.timeoutMs), waitMs: num("wait-ms", DEFAULTS.waitMs), maxWaits: num("max-waits", DEFAULTS.maxWaits) };
  let assignments, plan;
  try {
    plan = JSON.parse(fs.readFileSync(path.resolve(planArg), "utf8"));
    const roster = JSON.parse(fs.readFileSync(ROSTER_PATH, "utf8"));
    assignments = resolvePlan(plan, roster);
    for (const a of assignments) {
      a.abs = path.resolve(path.dirname(path.resolve(planArg)), a.assignment);
      if (!fs.existsSync(a.abs)) a.abs = path.resolve(a.assignment);
      if (!fs.existsSync(a.abs)) throw new PlanError(`assignment ${a.id}: no file at ${a.assignment}`);
    }
  } catch (err) {
    console.error(`AUDIT_DISPATCH_REFUSED ${err.message}`);
    process.exit(1);
  }
  const outDir = path.resolve(outArg);
  const stop = (signal) => {
    killLiveChildren();   // no seat process is left behind
    try {
      const statePath = path.join(outDir, "state.json");
      const state = JSON.parse(fs.readFileSync(statePath, "utf8"));
      for (const s of Object.values(state.assignments)) if (s.status === "running" || s.status === "waiting") { s.status = "interrupted"; s.reason = `dispatch interrupted by ${signal}`; }
      writeAtomic(statePath, `${JSON.stringify(state, null, 2)}\n`);
    } catch { /* no state yet */ }
    console.log("AUDIT_DISPATCH_INTERRUPTED");
    process.exit(130);
  };
  process.once("SIGINT", () => stop("SIGINT"));
  process.once("SIGTERM", () => stop("SIGTERM"));

  // paid seats run through pi: point it at the repo's own plan-check folder, as the plan check does, when the
  // environment names none (without it every such seat is refused at preflight)
  let env = process.env;
  if (assignments.some((a) => a.seat.doorSlug === "openrouter")) {
    const piDir = resolvePlancheckPiDir(path.resolve(cwdArg), env, (d) => fs.existsSync(path.join(d, "models.json")));
    if (piDir.source === "repo") env = { ...env, PI_CODING_AGENT_DIR: piDir.dir };
    console.log(`AUDIT_DISPATCH_PI_DIR ${piDir.dir || "none: paid seats will be refused at preflight (skills/f-plancheck, \"OpenRouter seats run in a pi folder of their own\")"}`);
  }
  let ran;
  try {
    ran = await runPlan(assignments, { ...opts, env, kind: plan.kind, outDir, cwd: path.resolve(cwdArg), capUsd: plan.cap_usd ?? 0, dryRun: process.argv.includes("--dry-run"), rerunChanged: process.argv.includes("--rerun-changed") });
  } catch (err) {
    if (!(err instanceof PlanError)) throw err;
    console.error(`AUDIT_DISPATCH_REFUSED ${err.message}`);
    process.exit(1);
  }
  const { results, spendUsd, spendUnknown } = ran;
  if (!process.argv.includes("--dry-run")) console.log(`AUDIT_DISPATCH_SEATS ${seatsLine(plan.kind, results)}`);
  if (assignments.some((a) => a.seat.paid)) console.log(`AUDIT_DISPATCH_SPEND $${spendUsd.toFixed(4)} (paid seats, read from the seats' own usage${spendUnknown ? `; plus ${spendUnknown} assignment(s) cut off before their usage could be read: spend unknown, no further paid assignment was started` : ""}; subscription and host usage not measured)`);
  const count = (s) => results.filter((r) => r.status === s).length;
  const ok = count("ok") + (process.argv.includes("--dry-run") ? count("dry-run") : 0);
  console.log(`AUDIT_DISPATCH_DONE ${ok}/${results.length} ok, ${count("paused")} paused, ${results.length - ok - count("paused")} omitted`);
  process.exit(count("paused") ? 4 : ok === results.length ? 0 : 3);
}

// real paths on both sides: through a linked folder the two differ, and the script would do nothing without a word
const isMain = (() => { try { return fs.realpathSync(fileURLToPath(import.meta.url)) === fs.realpathSync(process.argv[1]); } catch { return false; } })();
if (isMain) {
  main().catch((err) => {
    console.error(`AUDIT_DISPATCH_ERR ${err && err.message ? err.message : String(err)}`);
    process.exit(1);
  });
}
