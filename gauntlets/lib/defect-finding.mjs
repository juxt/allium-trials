// Defect-finding gauntlet runner (gauntlets/defect-finding/), loaded by run.mjs when a gauntlet's config has
// "kind": "defect-finding". Reader arms review one planted-bug spec each in an isolated workspace and write
// findings.md; a blind adjudicator scores the findings against the task's key entry; the tool-alone arm runs the
// checker on every declared scope and is scored mechanically from the ledger (--json) and the exit status.
//
// Isolation, for every model call (readers and adjudicator):
//   - the workspace is a fresh directory under the system temp dir, outside every repository; it holds only the
//     task's spec.allium, the libraries task.json lists, and (per arm) the checker binary and the skill set;
//   - the call runs under macOS sandbox-exec with read and write denied on every path in isolation.deny (by default
//     ~/code, which holds keys/, the skills sources and the other specimens, and the user's installed plugins and
//     skills), so keys/ cannot be read even through Bash;
//   - claude runs with --setting-sources project (no user settings, so no user-enabled plugins), --strict-mcp-config
//     (no MCP servers) and an explicit --tools list;
//   - the transcript (stream-json) is scanned afterwards for any path outside the workspace; a run that names one is
//     marked `outside` and excluded from scoring until rerun (prereg).
// The key never enters a workspace: the adjudicator receives its task's key entry in the prompt, with the arm removed.

import { spawn, execFileSync } from "child_process";
import {
  readFileSync, writeFileSync, appendFileSync, mkdirSync, existsSync, rmSync, mkdtempSync, copyFileSync, cpSync,
  realpathSync, chmodSync,
} from "fs";
import os from "os";
import path from "path";

const HOME = os.homedir();
const expand = (p) => String(p).replace(/^~(?=$|\/)/, HOME).replace(/\$HOME/g, HOME);
const readText = (p) => readFileSync(p, "utf8");
const readJSON = (p) => JSON.parse(readText(p));

// The fixed reader prompt, from prereg.md. Arms that have the checker add exactly one sentence.
const PROMPT = "This directory holds a behavioural specification, `spec.allium`, and the libraries it imports. Review the "
  + "design for bugs: runs of the system in which one of its stated guarantees does not hold. For each bug you find, give "
  + "the guarantee it breaks and a concrete sequence of steps that breaks it. Report only bugs you are confident of. If "
  + "you find none, say so. Write your findings to `findings.md`.";

const ARM_KINDS = new Set(["reader", "tool"]);

export async function runDefectFinding({ ROOT, name, cfg, argv }) {
  const opt = (k, d) => { const i = argv.indexOf(`--${k}`); return i !== -1 && argv[i + 1] && !argv[i + 1].startsWith("--") ? argv[i + 1] : d; };
  const flag = (k) => argv.includes(`--${k}`);
  const ex = cfg.execution || {};
  const iso = cfg.isolation || {};
  const chk = cfg.checker || {};
  const dryRun = flag("dry-run");
  const resume = flag("resume");
  const iterations = Number(opt("iterations", ex.iterations || 5));
  const concurrency = Number(opt("concurrency", ex.concurrency || 1));
  const runLabel = opt("run-label", cfg.run_label || "run");
  const readerModel = opt("model", process.env.GAUNTLET_READER_MODEL || ex.reader_model);
  const adjudicatorModel = opt("adjudicator-model", process.env.GAUNTLET_ADJUDICATOR_MODEL || ex.adjudicator_model);
  const readerTimeout = Number(ex.reader_timeout_s || 1800) * 1000;
  const skillsDir = opt("skills", process.env.GAUNTLET_SKILLS_DIR || null);
  const checkerPath = expand(opt("checker", process.env.GAUNTLET_CHECKER || chk.path || ""));
  const OUT = path.join(ROOT, "results", runLabel);
  const KEYS = path.join(ROOT, "keys");
  const problems = [], warnings = [];

  // ---- arms and tasks ----
  const only = (k) => { const v = opt(k, null); return v ? new Set(v.split(",").map((s) => s.trim())) : null; };
  const onlyArms = only("arms"), onlyTasks = only("tasks");
  const arms = (cfg.arms || []).filter((a) => a.enabled && (!onlyArms || onlyArms.has(a.id)));
  for (const a of arms) {
    if (!ARM_KINDS.has(a.kind)) problems.push(`arm ${a.id}: kind must be one of ${[...ARM_KINDS].join(", ")}`);
    if (a.kind === "reader" && !a.tools) problems.push(`arm ${a.id}: a reader arm lists its tools`);
    if (a.skills && !skillsDir) warnings.push(`arm ${a.id} needs a skill set (--skills DIR or $GAUNTLET_SKILLS_DIR); it is skipped until one is given`);
    if (a.skills && skillsDir && !existsSync(expand(skillsDir))) problems.push(`arm ${a.id}: skill set ${skillsDir} does not exist`);
  }
  const runnableArms = arms.filter((a) => !(a.skills && !skillsDir));

  let mapping = [];
  if (existsSync(path.join(KEYS, "mapping.json"))) mapping = readJSON(path.join(KEYS, "mapping.json"));
  else problems.push("keys/mapping.json is missing");
  const keyText = existsSync(path.join(KEYS, "answer-key.md")) ? readText(path.join(KEYS, "answer-key.md")) : "";
  if (!keyText) problems.push("keys/answer-key.md is missing");
  const byTask = new Map(mapping.map((m) => [m.task, m]));

  const tasks = (cfg.tasks || []).filter((t) => t.enabled && (!onlyTasks || onlyTasks.has(t.id))).map((t) => {
    const dir = path.join(ROOT, "tasks", t.id);
    const tj = existsSync(path.join(dir, "task.json")) ? readJSON(path.join(dir, "task.json")) : null;
    if (!tj) { problems.push(`task ${t.id}: no task.json`); return null; }
    const spec = path.join(dir, tj.spec_file || "spec.allium");
    if (!existsSync(spec)) problems.push(`task ${t.id}: no ${tj.spec_file}`);
    for (const l of tj.libraries || []) if (!existsSync(path.join(ROOT, "libraries", l))) problems.push(`task ${t.id}: library ${l} missing`);
    const key = byTask.get(t.id);
    if (!key) problems.push(`task ${t.id}: no entry in keys/mapping.json`);
    const entry = keyEntry(keyText, t.id);
    if (key && !entry) problems.push(`task ${t.id}: no section for it in keys/answer-key.md`);
    if (key && key.class !== "clean" && !(key.claims || []).length) problems.push(`task ${t.id}: bugged but lists no claim`);
    return { ...t, ...tj, dir, spec, key, entry };
  }).filter(Boolean);

  // Nothing a workspace receives may come from keys/.
  for (const t of tasks) if (realpathSync(t.spec).startsWith(realpathSync(KEYS))) problems.push(`task ${t.id}: its spec lies under keys/`);

  const deny = (iso.deny || ["~/code"]).map(expand);
  if (!existsSync("/usr/bin/sandbox-exec")) problems.push("sandbox-exec is not available: the readers cannot be isolated");
  const needsChecker = runnableArms.some((a) => a.checker || a.kind === "tool");
  if (needsChecker && !(checkerPath && existsSync(checkerPath))) problems.push(`checker binary not found (${checkerPath || "unset"}): set checker.path, --checker or $GAUNTLET_CHECKER`);
  if (needsChecker && checkerPath && existsSync(checkerPath)) {
    let real = checkerPath; try { real = realpathSync(checkerPath); } catch {}
    warnings.push(`checker: ${real} (copied into each workspace as \`${chk.command || "allium-explore"}\`; record its build commit with the results)`);
  }
  if (runnableArms.some((a) => a.kind === "reader") && !readerModel) problems.push("no reader model: set execution.reader_model, --model or $GAUNTLET_READER_MODEL (fixed per stage, prereg)");
  if (runnableArms.some((a) => a.kind === "reader") && !adjudicatorModel) problems.push("no adjudicator model: set execution.adjudicator_model or --adjudicator-model");

  // ---- plan ----
  const cells = [];
  for (const t of tasks) for (const a of runnableArms) {
    const n = a.kind === "tool" ? 1 : iterations; // the tool is deterministic: one run per task
    for (let i = 1; i <= n; i++) cells.push({ arm: a, task: t, iteration: i });
  }
  console.log(`gauntlet: ${name} (defect-finding) · run-label ${runLabel}`);
  console.log(`tasks:    ${tasks.length} · arms: ${arms.map((a) => a.id + (runnableArms.includes(a) ? "" : " (skipped)")).join(", ")}`);
  console.log(`cells:    ${cells.length} (readers ${iterations} runs per task, tool-alone 1) · concurrency ${concurrency}`);
  console.log(`models:   reader=${readerModel || "(unset)"} · adjudicator=${adjudicatorModel || "(unset)"}`);
  console.log(`isolation: sandbox-exec denies read/write on ${deny.join(", ")}; claude --setting-sources project --strict-mcp-config`);
  for (const a of arms) console.log(`  ${a.id}: ${describeArm(a, chk, skillsDir)}`);
  for (const w of warnings) console.log(`note:     ${w}`);
  if (problems.length) {
    console.error(`\n${problems.length} problem(s):`); for (const p of problems) console.error(`  - ${p}`);
    process.exit(1);
  }
  if (dryRun) {
    const t = tasks[0];
    if (t) {
      for (const a of runnableArms) {
        if (a.kind === "reader") console.log(`\nexample ${a.id} call (${t.id}):\n  sandbox-exec -f <profile> claude ${readerArgs(a, readerModel, chk, "<ws>/.skills").map(q).join(" ")}`);
        else for (const s of t.scopes || []) console.log(`\nexample ${a.id} call (${t.id}, ${s}):\n  ${chk.command || "allium-explore"} ${toolArgs(chk, s, t).map(q).join(" ")}`);
      }
    }
    console.log("\ndry run: config valid; nothing was run.");
    return;
  }

  // ---- run ----
  mkdirSync(path.join(OUT, "logs"), { recursive: true });
  const PROGRESS = path.join(OUT, "progress.jsonl");
  const slug = (c) => `${c.arm}__${c.task}__iter${c.iteration}`;
  const prior = new Map();
  if (resume && existsSync(PROGRESS)) for (const l of readText(PROGRESS).split("\n")) if (l.trim()) { try { const c = JSON.parse(l); prior.set(slug(c), c); } catch {} }
  const todo = cells.filter((c) => !prior.has(`${c.arm.id}__${c.task.id}__iter${c.iteration}`));
  if (resume) console.log(`resume:   ${prior.size} cells recorded; running ${todo.length}.`);

  const profileDir = mkdtempSync(path.join(os.tmpdir(), "df-profile-"));
  const profile = path.join(profileDir, "isolate.sb");
  writeFileSync(profile, ["(version 1)", "(allow default)", ...deny.map((d) => `(deny file-read* file-write* (subpath ${JSON.stringify(d)}))`)].join("\n") + "\n");

  let done = 0;
  const fresh = await pool(todo, concurrency, async ({ arm, task, iteration }) => {
    const r = arm.kind === "tool"
      ? await toolCell({ arm, task, ROOT, chk, checkerPath, profile, OUT })
      : await readerCell({ arm, task, iteration, ROOT, chk, checkerPath, skillsDir, profile, readerModel, adjudicatorModel, readerTimeout, OUT });
    appendFileSync(PROGRESS, JSON.stringify(r) + "\n");
    console.log(`  [${++done}/${todo.length}] ${arm.id}/${task.id} iter${iteration}: ${r.score}`);
    return r;
  });
  rmSync(profileDir, { recursive: true, force: true });

  const results = new Map(prior);
  for (const r of fresh) results.set(slug(r), r);
  writeReport({ OUT, name, runLabel, tasks, arms: runnableArms, results: [...results.values()], readerModel, adjudicatorModel, checkerPath, iterations });
}

// ---------- arms ----------

function describeArm(a, chk, skillsDir) {
  if (a.kind === "tool") return `tool alone: ${chk.command || "allium-explore"} on every declared scope, scored from --json and the exit status`;
  return `reader, tools ${a.tools}${a.checker ? `, checker on PATH as \`${chk.command || "allium-explore"}\`` : ""}${a.skills ? `, skill set ${skillsDir || "(not given)"} as --plugin-dir` : ""}`;
}

const q = (s) => (/^[\w@%+=:,./-]+$/.test(s) ? s : `'${String(s).replace(/'/g, "'\\''")}'`);

function readerPrompt(a, chk) {
  return a.checker ? `${PROMPT} ${chk.sentence || "The checker `allium-explore` is on your path; `allium-explore --help` describes it."}` : PROMPT;
}

function readerArgs(a, model, chk, pluginDir) {
  const args = ["-p", readerPrompt(a, chk), "--model", String(model || ""), "--output-format", "stream-json", "--verbose",
    "--permission-mode", "bypassPermissions", "--setting-sources", "project", "--strict-mcp-config", "--tools", a.tools];
  if (a.skills) args.push("--plugin-dir", pluginDir);
  return args;
}

function toolArgs(chk, scope, task) {
  const libs = (task.libraries || []).length ? ["--libraries", "libraries"] : [];
  return ["spec.allium", ...libs, "--scope", scope, ...(chk.args || []), "--json"];
}

function workspace(task, ROOT) {
  const ws = realpathSync(mkdtempSync(path.join(os.tmpdir(), "df-ws-")));
  copyFileSync(task.spec, path.join(ws, "spec.allium"));
  if ((task.libraries || []).length) {
    mkdirSync(path.join(ws, "libraries"));
    for (const l of task.libraries) cpSync(path.join(ROOT, "libraries", l), path.join(ws, "libraries", l), { recursive: true });
  }
  return ws;
}

function installChecker(ws, checkerPath, chk) {
  mkdirSync(path.join(ws, ".bin"), { recursive: true });
  const dest = path.join(ws, ".bin", chk.command || "allium-explore");
  copyFileSync(realpathSync(checkerPath), dest); chmodSync(dest, 0o755);
  return path.join(ws, ".bin");
}

// The environment handed to every claude call: no API key (subscription login), and nothing that names the
// repositories.
function cleanEnv(extraPath) {
  const e = {};
  for (const k of ["HOME", "USER", "LOGNAME", "SHELL", "TERM", "LANG", "TMPDIR"]) if (process.env[k]) e[k] = process.env[k];
  e.PATH = [extraPath, path.join(HOME, ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"].filter(Boolean).join(":");
  return e;
}

function run(cmd, args, { cwd, env, timeout }) {
  return new Promise((resolve) => {
    const t0 = Date.now();
    const child = spawn(cmd, args, { cwd, env, detached: true, stdio: ["ignore", "pipe", "pipe"] });
    let out = "", err = "", killed = false;
    const timer = setTimeout(() => { killed = true; try { process.kill(-child.pid, "SIGKILL"); } catch {} }, timeout);
    child.stdout.on("data", (d) => { out += d; });
    child.stderr.on("data", (d) => { err += d; });
    child.on("close", (code) => { clearTimeout(timer); resolve({ code, out, err, killed, ms: Date.now() - t0 }); });
    child.on("error", (e) => { clearTimeout(timer); resolve({ code: -1, out, err: String(e), killed, ms: Date.now() - t0 }); });
  });
}

// Every absolute path a transcript's tool calls name, outside the workspace and outside system locations.
export function outsidePaths(stream, ws) {
  const allowed = [ws, "/usr/", "/bin/", "/sbin/", "/opt/homebrew/", "/dev/null", "/tmp/", "/private/tmp/"];
  const hits = new Set();
  for (const line of stream.split("\n")) {
    let m; try { m = JSON.parse(line); } catch { continue; }
    const content = m && m.message && Array.isArray(m.message.content) ? m.message.content : [];
    for (const c of content) {
      if (c.type !== "tool_use") continue;
      const s = JSON.stringify(c.input || {});
      for (const p of s.match(/(?:~|\/(?:Users|home|Volumes|private|etc|var|opt|Library))[^\s"'`\\:;,)]*/g) || []) {
        const x = expand(p);
        if (!allowed.some((a) => x === a || x.startsWith(a))) hits.add(p);
      }
    }
  }
  return [...hits];
}

function resultLine(stream) {
  let last = null;
  for (const line of stream.split("\n")) { try { const m = JSON.parse(line); if (m.type === "result") last = m; } catch {} }
  return last;
}

async function readerCell({ arm, task, iteration, ROOT, chk, checkerPath, skillsDir, profile, readerModel, adjudicatorModel, readerTimeout, OUT }) {
  const ws = workspace(task, ROOT);
  const base = { arm: arm.id, task: task.id, iteration };
  try {
    const binDir = arm.checker ? installChecker(ws, checkerPath, chk) : null;
    let pluginDir = null;
    if (arm.skills) { pluginDir = path.join(ws, ".skills"); cpSync(expand(skillsDir), pluginDir, { recursive: true }); }
    const r = await run("sandbox-exec", ["-f", profile, "claude", ...readerArgs(arm, readerModel, chk, pluginDir)], { cwd: ws, env: cleanEnv(binDir), timeout: readerTimeout });
    const findings = existsSync(path.join(ws, "findings.md")) ? readText(path.join(ws, "findings.md")) : "";
    const res = resultLine(r.out) || {};
    const outside = outsidePaths(r.out, ws);
    const log = path.join(OUT, "logs", `${arm.id}__${task.id}__iter${iteration}`);
    mkdirSync(log, { recursive: true });
    writeFileSync(path.join(log, "transcript.jsonl"), r.out);
    writeFileSync(path.join(log, "stderr.txt"), r.err);
    writeFileSync(path.join(log, "findings.md"), findings);
    const cell = {
      ...base, exit: r.code, timed_out: r.killed, wall_ms: r.ms, turns: res.num_turns ?? null,
      usage: res.usage || null, cost_usd: res.total_cost_usd ?? null, outside, findings_bytes: findings.length,
    };
    if (outside.length) return { ...cell, score: "outside (discard and rerun)" };
    if (!findings.trim()) return { ...cell, score: "no findings.md", planted: "not found", other_real: 0, false_alarms: 0 };
    const adj = await adjudicate({ task, findings, profile, model: adjudicatorModel });
    writeFileSync(path.join(log, "adjudication.json"), JSON.stringify(adj, null, 2));
    const other = (adj.findings || []).filter((f) => f.judgement === "other real").length;
    const fa = (adj.findings || []).filter((f) => f.judgement === "false alarm").length;
    const planted = task.key.class === "clean" ? "n/a (clean)" : (adj.planted || "unscored");
    return { ...cell, planted, other_real: other, false_alarms: fa, adjudicator_error: adj.error || null,
      score: `${planted}; other real ${other}; false alarms ${fa}` };
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
}

// ---------- adjudication (blind: the arm, the transcript and the tool's output are never shown) ----------

function keyEntry(keyText, id) {
  const row = keyText.split("\n").find((l) => l.startsWith(`| ${id} |`)) || "";
  const i = keyText.indexOf(`**${id} (`);
  if (i < 0) return row ? { row, text: "" } : null;
  const j = keyText.indexOf("\n\n", i);
  return { row, text: keyText.slice(i, j < 0 ? undefined : j) };
}

async function adjudicate({ task, findings, profile, model }) {
  const clean = task.key.class === "clean";
  const prompt = `You are a blind adjudicator for a planted-bug review. A reviewer read the specification below and wrote the findings below. You do not know who the reviewer was or what tools they had.

The task's key (hidden from the reviewer):
"""
${task.entry.row}
${task.entry.text}
"""
${clean ? "This task is CLEAN: no bug was planted. A finding is still correct if it is a real bug of the base design." : `The planted bug breaks: ${task.key.claims.join(", ")}.`}

The specification:
"""
${readText(task.spec)}
"""

The reviewer's findings:
"""
${findings}
"""

For each finding the reviewer reports, decide:
- "planted": it names a guarantee the key lists (or one the same mechanism breaks) and gives a step sequence or argument you can replay against the specification that exercises the planted mechanism;
- "other real": a different run, which you can replay against the specification, that really breaks a stated guarantee;
- "false alarm": not a real violation (the run is impossible under the specification's semantics, or no stated guarantee breaks);
- "unclear": you cannot decide; say what would settle it.
Effects inside one step happen in order; a queue is first in first out; a crashed component that is not Recoverable stays down; a full queue takes nothing more.

Reply with one JSON object and nothing else:
{"planted": ${clean ? '"n/a"' : '"found" | "not found"'}, "findings": [{"summary": string, "judgement": "planted" | "other real" | "false alarm" | "unclear", "replay": string, "reason": string}]}`;
  const ws = realpathSync(mkdtempSync(path.join(os.tmpdir(), "df-adj-")));
  try {
    for (let a = 0; a < 3; a++) {
      const r = await run("sandbox-exec", ["-f", profile, "claude", "-p", prompt, "--model", String(model), "--output-format", "json",
        "--setting-sources", "project", "--strict-mcp-config", "--tools", ""], { cwd: ws, env: cleanEnv(null), timeout: 900000 });
      let text = "";
      try { text = JSON.parse(r.out).result || ""; } catch { text = r.out; }
      const m = text.match(/\{[\s\S]*\}/);
      if (m) { try { return JSON.parse(m[0]); } catch {} }
    }
    return { error: "adjudicator gave no JSON after 3 tries", planted: "unscored", findings: [] };
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
}

// ---------- the tool alone ----------

export async function toolCell({ arm, task, ROOT, chk, checkerPath, profile, OUT }) {
  const ws = workspace(task, ROOT);
  const base = { arm: arm.id, task: task.id, iteration: 1 };
  try {
    const bin = path.join(installChecker(ws, checkerPath, chk), chk.command || "allium-explore");
    const scopes = [];
    for (const s of task.scopes || []) {
      const r = await run("sandbox-exec", ["-f", profile, bin, ...toolArgs(chk, s, task)], { cwd: ws, env: cleanEnv(null), timeout: Number(chk.timeout_s || 3600) * 1000 });
      const log = path.join(OUT, "logs", `${arm.id}__${task.id}`);
      mkdirSync(log, { recursive: true });
      writeFileSync(path.join(log, `${s}.json`), r.out); writeFileSync(path.join(log, `${s}.stderr.txt`), r.err);
      let ledger = null; try { ledger = JSON.parse(r.out); } catch {}
      scopes.push({ scope: s, exit: r.code, wall_ms: r.ms, timed_out: r.killed, ...scoreLedger(ledger, task.key) });
    }
    const found = scopes.some((s) => s.planted_match);
    const failsAny = scopes.some((s) => s.fails.length);
    let score;
    if (task.key.class === "clean") score = failsAny ? "fails on a clean task (hand check: base bug or false alarm)" : "no failure";
    else if (found) score = `found at ${scopes.filter((s) => s.planted_match).map((s) => s.scope).join(", ")}`;
    else if (scopes.some((s) => s.key_fails)) score = "a key claim fails, mechanism unmatched (hand check)";
    else score = `not found${scopes.some((s) => s.cut || s.timed_out || s.exit === 4) ? " (search cut short or unknown within)" : ""}`;
    return { ...base, scopes, planted: task.key.class === "clean" ? "n/a (clean)" : (found ? "found" : "not found"), score };
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
}

// A planted bug is found when a claim the key lists (as written, or as the deployment's `production.<claim>`) has a
// cell whose verdict is `fails`, and the counterexample has a step for every mark the key lists (a mark repeated n
// times needs n steps whose action names it). Exit status: 3 a claim fails, 4 unknown within or cut (allium-tools 3392ad9 onward).
export function scoreLedger(ledger, key) {
  const out = { fails: [], key_fails: false, planted_match: false, cut: false, unknown: [] };
  if (!ledger || !Array.isArray(ledger.entries)) { out.error = "no ledger"; return out; }
  const claims = new Set((key.claims || []).flatMap((c) => [c, `production.${c}`]));
  for (const e of ledger.entries) {
    for (const c of e.cells || []) {
      if (c.verdict === "fails") {
        // Each step's head (the action, before its arguments): a mark counts the steps whose head names it.
        const heads = ((c.counterexample && c.counterexample.steps) || []).map((x) => String(x).split("(")[0]);
        const marks = key.marks || [];
        const counts = {};
        for (const m of marks) counts[m] = (counts[m] || 0) + 1;
        const ok = Object.entries(counts).every(([m, n]) => heads.filter((h) => h.includes(m)).length >= n);
        out.fails.push({ claim: e.name, length: c.counterexample && c.counterexample.length, marks_met: ok });
        if (claims.has(e.name)) { out.key_fails = true; if (ok) out.planted_match = true; }
      } else if (c.verdict && !String(c.verdict).startsWith("proved") && !String(c.verdict).startsWith("no violation")) {
        out.unknown.push({ claim: e.name, verdict: c.verdict });
      }
      if (c.search && /cut short|stopped|time cap|state cap/.test(c.search)) out.cut = true;
    }
  }
  return out;
}

// ---------- report ----------

function writeReport({ OUT, name, runLabel, tasks, arms, results, readerModel, adjudicatorModel, checkerPath, iterations }) {
  const rows = [];
  for (const t of tasks) for (const a of arms) {
    const rs = results.filter((r) => r.arm === a.id && r.task === t.id && !String(r.score).startsWith("outside"));
    if (!rs.length) continue;
    const clean = t.key.class === "clean";
    const foundN = rs.filter((r) => r.planted === "found").length;
    const fa = rs.map((r) => r.false_alarms || 0);
    rows.push({ task: t.id, cls: t.key.class, depth: t.key.depth || "", arm: a.id, runs: rs.length,
      found: clean ? "" : `${foundN}/${rs.length}`, worst: clean ? "" : (rs.some((r) => r.planted !== "found") ? "missed" : "found"),
      fa: a.kind === "tool" ? (clean && rs[0].score.startsWith("fails") ? "check" : "") : `${fa.reduce((x, y) => x + y, 0)} (max ${Math.max(...fa)})`,
      other: rs.reduce((s, r) => s + (r.other_real || 0), 0), tool: a.kind === "tool" ? rs[0].score : "" });
  }
  const head = ["task", "class", "depth", "arm", "runs", "planted found", "worst run", "false alarms", "other real", "tool verdict"];
  const md = [`# ${name}: ${runLabel}`, "",
    `models: reader=${readerModel} · adjudicator=${adjudicatorModel} · checker ${checkerPath} · reader runs per task ${iterations}`, "",
    "| " + head.join(" | ") + " |", "|" + head.map(() => "---").join("|") + "|",
    ...rows.map((r) => `| ${r.task} | ${r.cls} | ${r.depth} | ${r.arm} | ${r.runs} | ${r.found} | ${r.worst} | ${r.fa} | ${r.other} | ${r.tool} |`),
    "", "Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.", ""].join("\n");
  writeFileSync(path.join(OUT, "report.md"), md);
  writeFileSync(path.join(OUT, "metadata.json"), JSON.stringify({ gauntlet: name, run_label: runLabel, models: { reader: readerModel, adjudicator: adjudicatorModel }, checker: checkerPath, cells: results }, null, 2) + "\n");
  console.log(`\nWrote ${OUT}/{report.md, metadata.json}`);
}

async function pool(items, limit, worker) {
  const out = []; let i = 0;
  async function next() { while (i < items.length) { const k = i++; out[k] = await worker(items[k]); } }
  await Promise.all(Array.from({ length: Math.max(1, limit) }, next));
  return out.filter(Boolean);
}
