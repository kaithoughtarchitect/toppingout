#!/usr/bin/env node
// Tests for audit-dispatch.mjs. No model runs: a small Node script stands in for each seat's CLI, so the plan
// check's real runner (dispatchSeat) is exercised end to end on a fixture repo with planted defects.
//   node skills/f-audit/audit-dispatch.test.mjs
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { hasFindingsShape } from "../f-plancheck/plancheck-dispatch.mjs";
import { gate, hasAuditShape, parseVerdicts, ruleVerdict, showAt, statusOf } from "./audit-gate.mjs";
import { CLAUDE_AUDIT_TOOLS, MAX_AGENTS, resolvePlan, runPlan, seatsLine } from "./audit-dispatch.mjs";

let n = 0;
async function t(name, fn) { await fn(); n++; console.log(`ok ${n} ${name}`); }

const roster = JSON.parse(fs.readFileSync(new URL("../f-plancheck/plancheck-roster.json", import.meta.url), "utf8"));
const row = (id) => roster.models.find((m) => m.id === id);
const SEAT = { A: { id: "claude", door: row("claude").door }, B: { id: "sol", door: row("sol").door } };
const FAMILIES = { A: "claude", B: "codex" };
const paidRow = roster.models.find((m) => m.cost !== "subscription");
const plan = (assignments, extra = {}) => ({ kind: "find", families: FAMILIES, assignments, ...extra });
const one = (id, fam = "A", extra = {}) => ({ id, assignment: `${id}.md`, seat: SEAT[fam], ...extra });

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "audit-dispatch-"));
try {
  // ── the fixture repo: two planted defects ──
  const repo = path.join(tmp, "repo");
  fs.mkdirSync(path.join(repo, "src"), { recursive: true });
  const g = (...a) => execFileSync("git", ["-C", repo, ...a], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
  g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("config", "commit.gpgsign", "false");
  fs.writeFileSync(path.join(repo, "src", "orders.js"), "function getOrder(req, res) {\n  const order = db.orders.find(req.params.id);\n  return res.json(order);\n}\n");
  fs.writeFileSync(path.join(repo, "src", "pay.js"), "async function charge(card) {\n  try { await gateway.charge(card); } catch (e) {}\n  return { ok: true };\n}\n");
  g("add", "-A"); g("commit", "-q", "-m", "fixture");
  const pin = g("rev-parse", "HEAD");

  // ── the seats' canned answers, keyed on the "component:" line of the assignment ──
  const finding = (id, cat, check, file, symbol, line, quote, claim, impact) => [`FINDING ${id}`, `category: ${cat}`, `check: ${check}`, `path: ${file}`, `symbol: ${symbol}`, `line: ${line}`, `claim: ${claim}`,
    "quote:", "```", quote, "```", `impact: ${impact}`, "confidence: high", `verify: git grep -n -F -e "${quote.trim()}" -- ${file}`, "expect: match"].join("\n");
  const AUTHZ = finding("SEC-authz-missing-get-order", "security", "authz-missing", "src/orders.js", "getOrder", 2, "  const order = db.orders.find(req.params.id);",
    "getOrder returns any order by id without checking who asks.", "any signed-in user can read another user's order, on every request.");
  const SWALLOW = finding("COR-success-shaped-fallback-charge", "correctness", "success-shaped-fallback", "src/pay.js", "charge", 2, "  try { await gateway.charge(card); } catch (e) {}",
    "charge reports ok after the gateway call failed.", "a customer is told the payment went through when it did not, whenever the gateway errors.");
  const GHOST = finding("SEC-injection-ghost", "security", "injection", "src/search.js", "search", 9, "db.query(`select * from t where q = ${q}`)",
    "search builds SQL from the query string.", "anyone can read any table.");
  const COVERAGE = "\n\nCHECKED AND FINE\n- input parsing in the files read\n\nNOT CHECKED\n- nothing left out\n";
  const canned = {
    orders: `${AUTHZ}${COVERAGE}`,
    "orders-second": `${AUTHZ.replace("SEC-authz-missing-get-order", "SEC-authz-missing-orders-read")}\n\n${GHOST}${COVERAGE}`,
    pay: `${SWALLOW}${COVERAGE}`,
    clean: `NO FINDINGS${COVERAGE}`,
    chatter: "I looked around and it all seems reasonable to me.",
    slow: `${SWALLOW}${COVERAGE}`,
    "refute-orders": "VERDICT SEC-authz-missing-get-order: CONFIRMED\npresent: yes src/orders.js:2\nships: yes src/orders.js:1\nreachable: yes src/orders.js:1\nharmful: yes src/orders.js:3\ndefence: none\nseverity: HIGH\n",
  };
  // The stand-in seat: reads the assignment on stdin, records its argv, answers on stdout (the Claude door) or in
  // the file named after -o (the codex door). "slow" hits a usage limit on its first `limit` calls.
  const fake = path.join(tmp, "fake-seat.mjs");
  fs.writeFileSync(fake, `import fs from "node:fs"; import path from "node:path";
const dir = ${JSON.stringify(tmp)}; const canned = ${JSON.stringify(canned)};
const input = fs.readFileSync(0, "utf8"); const id = (/^component: (\\S+)/m.exec(input) || [])[1];
const bump = (f) => { const p = path.join(dir, f); const v = (fs.existsSync(p) ? Number(fs.readFileSync(p, "utf8")) : 0) + 1; fs.writeFileSync(p, String(v)); return v; };
fs.writeFileSync(path.join(dir, "argv-" + id + ".json"), JSON.stringify(process.argv.slice(2)));
const calls = bump("calls-" + id);
const limit = fs.existsSync(path.join(dir, "limit")) ? Number(fs.readFileSync(path.join(dir, "limit"), "utf8")) : 0;
if (id === "slow" && calls <= limit) { console.error("ERROR: You've hit your usage limit. Try again later."); process.exit(1); }
const at = process.argv.indexOf("-o");
if (at >= 0) { fs.writeFileSync(path.resolve(process.argv[at + 1]), canned[id]); console.error("transcript"); } else process.stdout.write(canned[id]);
`);
  const calls = (id) => Number(fs.readFileSync(path.join(tmp, `calls-${id}`), "utf8"));
  const assignmentDir = path.join(tmp, "assignments");
  fs.mkdirSync(assignmentDir);
  const assignmentFile = (id, body = "") => { const p = path.join(assignmentDir, `${id}.md`); fs.writeFileSync(p, `component: ${id}\nRead-only audit assignment.\n${body}`); return p; };
  const preflight = async () => ({ ok: true, version: "stand-in", invocation: { command: process.execPath, argsPrefix: [fake], shell: false } });
  const sleeps = [];
  const run = (p, out, extra = {}) => {
    const assignments = resolvePlan(p, roster);
    for (const a of assignments) a.abs = assignmentFile(a.id);
    return runPlan(assignments, { kind: p.kind, outDir: out, cwd: repo, capUsd: p.cap_usd ?? 0, preflight, sleep: async (ms) => { sleeps.push(ms); }, log: () => {}, waitMs: 60_000, ...extra });
  };

  await t("the audit shape is accepted without severity tags, where the plan check's floor refuses it", () => {
    assert.ok(hasAuditShape(canned.orders));
    assert.ok(!hasFindingsShape(canned.orders), "no [CRITICAL] / [MODERATE] / [MINOR] tag in a finder's output");
    assert.ok(hasAuditShape(canned.clean));
    assert.ok(!hasAuditShape(canned.chatter));
    assert.ok(hasAuditShape(canned["refute-orders"], "refute") && !hasAuditShape(canned.orders, "refute"));
  });

  await t("a plan is refused over the cap of 30 agents, on a repeated id, a bad kind, or a family with no label", () => {
    const many = Array.from({ length: MAX_AGENTS + 1 }, (_, i) => one(`c${i}`));
    assert.throws(() => resolvePlan(plan(many), roster), /hard cap is 30/);
    assert.equal(resolvePlan(plan(many.slice(0, MAX_AGENTS)), roster).length, 30);
    assert.throws(() => resolvePlan(plan([one("a"), one("a")]), roster), /used twice/);
    assert.throws(() => resolvePlan({ ...plan([one("a")]), kind: "fix" }, roster), /kind must be/);
    assert.throws(() => resolvePlan(plan([one("a", "B")], { families: { A: "claude" } }), roster), /does not label/);
    assert.throws(() => resolvePlan(plan([one("a")], { families: { A: "claude", B: "opus" } }), roster), /same family/);
    assert.throws(() => resolvePlan(plan([one("../a")]), roster), /must be lower-case/);
  });

  await t("a skeptic of a finder's own family is refused before anything runs", () => {
    const refute = (fam, finders) => ({ ...plan([one("refute-orders", fam, { finder_families: finders })]), kind: "refute" });
    assert.throws(() => resolvePlan(refute("A", ["A"]), roster), /finder's own family/);
    assert.throws(() => resolvePlan(refute("B", ["A", "B"]), roster), /finder's own family/);
    assert.throws(() => resolvePlan(refute("B", []), roster), /finder_families/);
    assert.throws(() => resolvePlan(refute("B", ["a", "Anthropic"]), roster), /does not label/);
    assert.equal(resolvePlan(refute("B", ["A"]), roster)[0].seat.family, "B");
  });

  await t("a paid seat is refused unless the plan names a cap", () => {
    const paid = { id: "x", assignment: "x.md", seat: { id: paidRow.id, door: paidRow.door } };
    const fam = { A: "claude", B: paidRow.vendor };
    assert.throws(() => resolvePlan(plan([paid], { families: fam }), roster), /names no cap/);
    assert.equal(resolvePlan(plan([paid], { families: fam, cap_usd: 5 }), roster)[0].seat.paid, true);
  });

  const out = path.join(tmp, "out-find");
  let found;
  await t("end to end: two families read the fixture, each assignment in its own folder", async () => {
    found = await run(plan([one("orders", "A"), one("orders-second", "B"), one("pay", "B"), one("clean", "A"), one("chatter", "A")]), out, { concurrency: 2 });
    const by = Object.fromEntries(found.results.map((r) => [r.id, r]));
    assert.deepEqual(["orders", "orders-second", "pay", "clean"].map((id) => by[id].status), ["ok", "ok", "ok", "ok"]);
    assert.equal(by.chatter.status, "omitted");
    assert.equal(by.chatter.reason, "output lacks the findings shape");
    assert.equal(calls("chatter"), 2, "a failed seat is retried once, as in the plan check");
    for (const id of ["orders", "orders-second", "pay", "clean"]) {
      assert.ok(fs.existsSync(path.join(out, id, by[id].log)), `${id} has its log in its own folder`);
      assert.ok(fs.existsSync(path.join(out, id, "dispatch.json")));
    }
    assert.ok(fs.readFileSync(path.join(out, "orders-second", by["orders-second"].log), "utf8").includes("SEC-injection-ghost"), "the codex door's answer is its last-message file");
    assert.equal(seatsLine("find", found.results), "finders through the dispatcher: family A: 2 ok, 1 omitted · family B: 2 ok");
  });

  await t("the Claude seat's tool list has no Bash", () => {
    const argv = JSON.parse(fs.readFileSync(path.join(tmp, "argv-orders.json"), "utf8"));
    const at = (flag) => argv[argv.indexOf(flag) + 1];
    assert.equal(at("--tools"), CLAUDE_AUDIT_TOOLS);
    assert.ok(!at("--tools").split(",").includes("Bash"));
    assert.ok(at("--disallowedTools").split(",").includes("Bash"));
    assert.equal(at("--permission-mode"), "plan");
    const codex = JSON.parse(fs.readFileSync(path.join(tmp, "argv-pay.json"), "utf8"));
    assert.equal(codex[codex.indexOf("--sandbox") + 1], "read-only");
  });

  await t("the gate reads the seats' logs: planted defects kept, the invented one dropped, the shared one merged", () => {
    const inputs = JSON.parse(fs.readFileSync(path.join(out, "gate-inputs.json"), "utf8"));
    assert.deepEqual(inputs.map((x) => `${x.component}:${x.family}`), ["orders:A", "orders-second:B", "pay:B", "clean:A"]);
    const rec = gate(inputs.map((x) => ({ ...x, text: fs.readFileSync(x.file, "utf8") })), { show: showAt(repo, pin) });
    assert.deepEqual(rec.findings.map((f) => f.id).sort(), ["COR-success-shaped-fallback-charge", "SEC-authz-missing-get-order"]);
    assert.deepEqual(rec.invented.map((f) => f.id), ["SEC-injection-ghost"]);
    assert.equal(rec.counts.duplicates_merged, 1);
    assert.deepEqual(rec.findings.find((f) => f.id.startsWith("SEC")).families, ["A", "B"]);
    assert.deepEqual(rec.findings.find((f) => f.id.startsWith("COR")).families, ["B"]);
  });

  await t("resume from the state file: what is done is not run again, what was omitted is", async () => {
    const before = Object.fromEntries(["orders", "orders-second", "pay", "clean", "chatter"].map((id) => [id, calls(id)]));
    const state = JSON.parse(fs.readFileSync(path.join(out, "state.json"), "utf8"));
    assert.equal(state.assignments.orders.status, "ok");
    const again = await run(plan([one("orders", "A"), one("orders-second", "B"), one("pay", "B"), one("clean", "A"), one("chatter", "A")]), out);
    for (const id of ["orders", "orders-second", "pay", "clean"]) assert.equal(calls(id), before[id], `${id} ran again`);
    assert.equal(calls("chatter"), before.chatter + 2);
    assert.ok(again.results.filter((r) => r.skipped).length === 4);
  });

  await t("a finished assignment whose file changed is refused, so a repair round can't overwrite the first answer; a fresh --out takes it", async () => {
    const before = calls("orders");
    const first = fs.readFileSync(path.join(out, "orders", found.results.find((r) => r.id === "orders").log), "utf8");
    const changed = () => { const as = resolvePlan(plan([one("orders", "A"), one("pay", "B")]), roster); as[0].abs = assignmentFile("orders", "repair only SEC-authz-missing-get-order\n"); as[1].abs = assignmentFile("pay"); return as; };
    await assert.rejects(() => runPlan(changed(), { kind: "find", outDir: out, cwd: repo, preflight, log: () => {} }), /already holds its answer.*fresh --out/);
    assert.equal(calls("orders"), before, "nothing ran");
    assert.equal(fs.readFileSync(path.join(out, "orders", found.results.find((r) => r.id === "orders").log), "utf8"), first, "the first answer is still there");
    assert.match(fs.readFileSync(path.join(out, "gate-inputs.json"), "utf8"), /orders/);
    const repair = await runPlan(changed().slice(0, 1), { kind: "find", outDir: path.join(tmp, "out-repair"), cwd: repo, preflight, log: () => {} });
    assert.equal(repair.results[0].status, "ok");
    assert.equal(calls("orders"), before + 1);
    assert.ok(fs.existsSync(path.join(tmp, "out-repair", "gate-inputs.json")));
    // told to, it runs the changed assignment in place
    await runPlan(changed().slice(0, 1), { kind: "find", outDir: out, cwd: repo, preflight, log: () => {}, rerunChanged: true });
    assert.equal(calls("orders"), before + 2);
    fs.writeFileSync(path.join(assignmentDir, "orders.md"), "component: orders\nRead-only audit assignment.\n");
  });

  await t("a state file from the other kind of run is refused", async () => {
    await assert.rejects(() => run({ ...plan([one("refute-orders", "B", { finder_families: ["A"] })]), kind: "refute" }, out), /fresh --out/);
  });

  await t("a usage limit is a pause: it waits and tries again, and the wait is recorded", async () => {
    fs.writeFileSync(path.join(tmp, "limit"), "1");
    sleeps.length = 0;
    const o2 = path.join(tmp, "out-slow");
    const r = await run(plan([one("slow", "A")]), o2);
    assert.equal(r.results[0].status, "ok");
    assert.equal(r.results[0].waits, 1);
    assert.equal(calls("slow"), 2, "a usage limit is not retried at once, only after the wait");
    assert.equal(sleeps.length, 1);
    assert.ok(sleeps[0] > 0 && sleeps[0] <= 60_000);
  });

  await t("a usage limit that doesn't lift leaves the assignment paused, never dropped, and a later run picks it up", async () => {
    fs.rmSync(path.join(tmp, "calls-slow"));
    fs.writeFileSync(path.join(tmp, "limit"), "3");
    const o3 = path.join(tmp, "out-paused");
    const r = await run(plan([one("slow", "A")]), o3, { maxWaits: 2 });
    assert.equal(r.results[0].status, "paused");
    assert.match(r.results[0].reason, /^usage limit: .*Run the same command again/);
    assert.equal(JSON.parse(fs.readFileSync(path.join(o3, "state.json"), "utf8")).assignments.slow.status, "paused");
    assert.equal(seatsLine("find", r.results), "finders through the dispatcher: family A: 0 ok, 1 paused");
    const later = await run(plan([one("slow", "A")]), o3, { maxWaits: 2 });
    assert.equal(later.results[0].status, "ok");
  });

  await t("a seat whose preflight fails is omitted by name, not run", async () => {
    const o4 = path.join(tmp, "out-pf");
    const assignments = resolvePlan(plan([one("pay", "B")]), roster);
    assignments[0].abs = assignmentFile("pay");
    const before = calls("pay");
    const r = await runPlan(assignments, { kind: "find", outDir: o4, cwd: repo, log: () => {}, preflight: async () => ({ ok: false, reason: "executable not found: codex" }) });
    assert.equal(r.results[0].status, "omitted");
    assert.match(r.results[0].reason, /preflight failed/);
    assert.equal(calls("pay"), before);
  });

  await t("end to end, phase 5: the other family's skeptic confirms a planted defect", async () => {
    const o5 = path.join(tmp, "out-refute");
    const r = await run({ ...plan([one("refute-orders", "B", { finder_families: ["A"] })]), kind: "refute" }, o5);
    assert.equal(r.results[0].status, "ok");
    const vin = JSON.parse(fs.readFileSync(path.join(o5, "verdict-inputs.json"), "utf8"));
    const [v] = parseVerdicts(fs.readFileSync(vin[0].file, "utf8"));
    const f = { id: "SEC-authz-missing-get-order", families: ["A"] };
    const ruled = ruleVerdict(v, f, vin[0].family, showAt(repo, pin));
    assert.equal(ruled.verdict, "CONFIRMED");
    assert.equal(statusOf(f, { challenged: { skeptic: "B" }, ruled, provisional: "HIGH" }).status, "confirmed");
    assert.equal(ruleVerdict(v, { ...f, families: ["A", "B"] }, "B", showAt(repo, pin)).verdict, "REFUSED");
  });

  await t("what a paid assignment has cost survives a later run that doesn't dispatch it, and the cap holds", async () => {
    const o6 = path.join(tmp, "out-spend");
    const mk = () => { const as = resolvePlan(plan([one("pay", "B")], { cap_usd: 5 }), roster); as[0].abs = assignmentFile("pay"); as[0].seat.paid = true; return as; };
    const spend = async (seat) => { seat.status = "omitted"; seat.reason = "exit code 1"; seat.spend_usd = 3; seat.attempts = [{}]; };
    let ran = 0;
    const base = { kind: "find", outDir: o6, cwd: repo, capUsd: 5, log: () => {} };
    await runPlan(mk(), { ...base, preflight, dispatch: async (s) => { ran++; return spend(s); } });
    await runPlan(mk(), { ...base, preflight: async () => ({ ok: false, reason: "not found" }), dispatch: spend });
    assert.equal(JSON.parse(fs.readFileSync(path.join(o6, "state.json"), "utf8")).assignments.pay.spend_usd, 3);
    await runPlan(mk(), { ...base, preflight, dispatch: async (s) => { ran++; return spend(s); } });
    const last = await runPlan(mk(), { ...base, preflight, dispatch: async (s) => { ran++; return spend(s); } });
    assert.equal(ran, 2, "3 + 3 reaches the cap of 5: the next run starts nothing");
    assert.match(last.results[0].reason, /reached the cap/);
  });

  await t("paid assignments run one at a time, so the cap holds whatever the concurrency", async () => {
    const mk = () => ["a", "b", "c", "d"].map((id) => { const [x] = resolvePlan(plan([one(id, "B")], { cap_usd: 1 }), roster); x.abs = assignmentFile(id); x.seat.paid = true; return x; });
    let started = 0, live = 0, most = 0;
    const dispatch = async (seat) => { started++; live++; most = Math.max(most, live); await new Promise((r) => setTimeout(r, 15)); live--; seat.status = "ok"; seat.log = "answer.log"; seat.attempts = [{}]; seat.spend_usd = 5; };
    const r = await runPlan(mk(), { kind: "find", outDir: path.join(tmp, "out-cap"), cwd: repo, capUsd: 1, concurrency: 3, log: () => {}, preflight, dispatch });
    assert.equal(started, 1, "the first costs 5 against a cap of 1: nothing else starts");
    assert.equal(most, 1);
    assert.equal(r.spendUsd, 5);
    assert.deepEqual(r.results.map((x) => x.status), ["ok", "omitted", "omitted", "omitted"]);
    assert.match(r.results[1].reason, /reached the cap/);
    // free seats still run side by side
    live = 0; most = 0;
    const free = ["a", "b", "c"].map((id) => { const [x] = resolvePlan(plan([one(id, "B")]), roster); x.abs = assignmentFile(id); return x; });
    await runPlan(free, { kind: "find", outDir: path.join(tmp, "out-free"), cwd: repo, concurrency: 3, log: () => {}, preflight, dispatch });
    assert.equal(most, 3);
  });

  await t("a paid assignment cut off before its usage was read is unknown spend: no further paid assignment starts", async () => {
    const mk = () => ["a", "b", "c"].map((id) => { const [x] = resolvePlan(plan([one(id, "B")], { cap_usd: 50 }), roster); x.abs = assignmentFile(id); x.seat.paid = true; return x; });
    let started = 0;
    const cutOff = async (seat) => { started++; seat.status = "omitted"; seat.reason = "timed out"; seat.attempts = [{ timed_out: true }]; seat.spend_usd = 0; };
    const o7 = path.join(tmp, "out-unknown");
    const r = await runPlan(mk(), { kind: "find", outDir: o7, cwd: repo, capUsd: 50, concurrency: 2, log: () => {}, preflight, dispatch: cutOff });
    assert.equal(started, 1);
    assert.equal(r.spendUnknown, 1);
    assert.equal(JSON.parse(fs.readFileSync(path.join(o7, "state.json"), "utf8")).assignments.a.spend_unknown, true);
    assert.match(r.results[1].reason, /cut off before its usage could be read.*cap can't be held/);
    assert.match(r.results[2].reason, /cut off before its usage could be read/);
    // a paid seat that failed outright, with its usage read, stops nothing; nor does a free seat that timed out
    started = 0;
    const failed = async (seat) => { started++; seat.status = "omitted"; seat.reason = "exit code 1"; seat.attempts = [{}]; seat.spend_usd = 0.01; };
    assert.equal((await runPlan(mk(), { kind: "find", outDir: path.join(tmp, "out-known"), cwd: repo, capUsd: 50, log: () => {}, preflight, dispatch: failed })).spendUnknown, 0);
    assert.equal(started, 3);
    started = 0;
    const free = mk().map((x) => { x.seat.paid = false; return x; });
    assert.equal((await runPlan(free, { kind: "find", outDir: path.join(tmp, "out-free-slow"), cwd: repo, log: () => {}, preflight, dispatch: cutOff })).spendUnknown, 0);
    assert.equal(started, 3);
  });

  await t("a dry run starts no seat", async () => {
    const before = calls("pay");
    const r = await run(plan([one("pay", "B")]), path.join(tmp, "out-dry"), { dryRun: true });
    assert.equal(r.results[0].status, "dry-run");
    assert.equal(calls("pay"), before);
  });

  await t("the CLI: a bad plan exits 1 and writes nothing, missing arguments exit 2", () => {
    const cli = (...a) => spawnSync(process.execPath, [fileURLToPath(new URL("./audit-dispatch.mjs", import.meta.url)), ...a], { encoding: "utf8" });
    assert.equal(cli("--plan", "x").status, 2);
    const bad = path.join(tmp, "bad-plan.json");
    fs.writeFileSync(bad, JSON.stringify({ ...plan([one("refute-orders", "A", { finder_families: ["A"] })]), kind: "refute" }));
    const r = cli("--plan", bad, "--out", path.join(tmp, "out-cli"), "--cwd", repo);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /AUDIT_DISPATCH_REFUSED .*finder's own family/);
    assert.ok(!fs.existsSync(path.join(tmp, "out-cli")));
    // a finished assignment whose file changed: refused by the CLI too, exit 1, the answer untouched
    const planFile = path.join(assignmentDir, "plan.json");
    fs.writeFileSync(planFile, JSON.stringify(plan([one("orders", "A")])));
    const answer = path.join(out, "orders", JSON.parse(fs.readFileSync(path.join(out, "state.json"), "utf8")).assignments.orders.log);
    const kept = fs.readFileSync(answer, "utf8");
    fs.appendFileSync(path.join(assignmentDir, "orders.md"), "repair this\n");
    const again = cli("--plan", planFile, "--out", out, "--cwd", repo);
    assert.equal(again.status, 1);
    assert.match(again.stderr, /AUDIT_DISPATCH_REFUSED assignment orders: .*already holds its answer/);
    assert.equal(fs.readFileSync(answer, "utf8"), kept);
  });
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log(`PASS ${n}/${n}`);
