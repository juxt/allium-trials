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
// The claude CLI keeps each session's background-task output and scratchpad under /private/tmp/claude-<uid>/<project>/,
// the project named after its cwd. A reader's projects are named after its workspace (-private-var-folders-...); the
// host sessions' are named after the authority's home (-Users-<name>-...) and may hold key content, so readers are
// denied them (2026-12-23, from run-001 cell 189).
const HOST_TMP_PREFIX = `claude-${process.getuid ? process.getuid() : 501}/${HOME.replace(/\//g, "-")}`;
const HOST_TMP_RE = new RegExp(`^/(?:private/)?tmp/${HOST_TMP_PREFIX.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`);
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
  const iterations = Number(opt("iterations", argv.includes("--pilot") ? 1 : (ex.iterations || 5)));
  const concurrency = Number(opt("concurrency", ex.concurrency || 1));
  const runLabel = opt("run-label", cfg.run_label || "run");
  const readerModel = opt("model", process.env.GAUNTLET_READER_MODEL || ex.reader_model);
  const adjudicatorModel = opt("adjudicator-model", process.env.GAUNTLET_ADJUDICATOR_MODEL || ex.adjudicator_model);
  const readerTimeout = Number(ex.reader_timeout_s || 1800) * 1000;
  const skillsDir = opt("skills", process.env.GAUNTLET_SKILLS_DIR || (cfg.skills && cfg.skills.dir) || null);
  const checkerPath = expand(opt("checker", process.env.GAUNTLET_CHECKER || chk.path || ""));
  const OUT = path.join(ROOT, "results", runLabel);
  CONFIG_DIR = iso.claude_config_dir ? expand(iso.claude_config_dir) : null;
  if (cfg.skills && cfg.skills.sentence) SKILLS_SENTENCE = cfg.skills.sentence;
  const pilot = flag("pilot");
  const adj = cfg.adjudication || {};
  const secondShare = Number(adj.second_share ?? 0.2);
  const KEYS = path.join(ROOT, "keys");
  const problems = [], warnings = [];

  // ---- arms and tasks ----
  const only = (k) => { const v = opt(k, null); return v ? new Set(v.split(",").map((s) => s.trim())) : null; };
  const onlyArms = only("arms");
  const onlyTasks = only("tasks") || (pilot ? new Set((cfg.pilot && cfg.pilot.tasks) || []) : null);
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

  // A task named in --tasks runs even if the config disables it (for checks on withdrawn tasks).
  const tasks = (cfg.tasks || []).filter((t) => onlyTasks ? onlyTasks.has(t.id) && (t.enabled || only("tasks")) : t.enabled).map((t) => {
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
  if (runnableArms.some((a) => a.kind === "reader")) {
    if (!CONFIG_DIR) problems.push("isolation.claude_config_dir is unset (G1: readers use a separate, logged-in configuration directory)");
    else if (!existsSync(CONFIG_DIR)) problems.push(`claude config dir ${CONFIG_DIR} does not exist: the authority logs it in first`);
    else if (existsSync(path.join(CONFIG_DIR, "CLAUDE.md"))) problems.push(`${CONFIG_DIR}/CLAUDE.md exists: G1 requires none`);
    for (const k of ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"]) if (process.env[k]) warnings.push(`${k} is set in this shell; it is not passed to any claude call`);
  }
  let skillsCommit = null;
  if (skillsDir && runnableArms.some((a) => a.skills)) {
    const want = cfg.skills && cfg.skills.branch;
    try {
      const top = execFileSync("git", ["-C", expand(skillsDir), "rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
      const br = execFileSync("git", ["-C", top, "rev-parse", "--abbrev-ref", "HEAD"], { encoding: "utf8" }).trim();
      skillsCommit = execFileSync("git", ["-C", top, "rev-parse", "--short", "HEAD"], { encoding: "utf8" }).trim();
      const wantTop = cfg.skills && cfg.skills.worktree && realpathSync(expand(cfg.skills.worktree));
      if (wantTop && realpathSync(top) !== wantTop) problems.push(`skill set ${skillsDir} lies in ${top}, not the worktree ${cfg.skills.worktree} (G8)`);
      if (want && br !== want) problems.push(`skill set ${skillsDir} is on branch ${br}, not ${want}`);
      else warnings.push(`skill set: ${skillsDir} (${br} at ${skillsCommit}; passed as --plugin-dir, not read by the runner)`);
    } catch { warnings.push(`skill set ${skillsDir}: not in a git checkout; no commit recorded`); }
  }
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
  // --cells arm/task/iterK,...: run only these cells, at their own iteration numbers (reruns of discarded cells,
  // 2026-12-23). Without the flag the plan is unchanged.
  const onlyCells = only("cells");
  if (onlyCells) {
    const name = (c) => `${c.arm.id}/${c.task.id}/iter${c.iteration}`;
    const keep = cells.filter((c) => onlyCells.has(name(c)));
    for (const s of onlyCells) if (!keep.some((c) => name(c) === s)) problems.push(`--cells: ${s} names no cell in this plan`);
    cells.splice(0, cells.length, ...keep);
    console.log(`only:     ${keep.map(name).join(", ")}`);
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
  // --report-only: rebuild the report from progress.jsonl (for example after two arms ran side by side).
  if (flag("report-only")) {
    if (existsSync(PROGRESS)) for (const l of readText(PROGRESS).split("\n")) if (l.trim()) { try { const c = JSON.parse(l); prior.set(slug(c), c); } catch {} }
    const stamp = recordedStamp(OUT, { readerModel, adjudicatorModel, checkerPath, skillsDir, skillsCommit });
    writeReport({ OUT, name, runLabel, tasks, arms, results: [...prior.values()], iterations, stopped: null, ...stamp.values });
    return;
  }
  if (resume && existsSync(PROGRESS)) for (const l of readText(PROGRESS).split("\n")) if (l.trim()) { try { const c = JSON.parse(l); prior.set(slug(c), c); } catch {} }
  // The run's settings are its record: a resume with different settings is refused unless the change is accepted, and
  // then the change is written into metadata.json, dated (2026-12-24).
  const live = { readerModel, adjudicatorModel, checkerPath, skillsDir, skillsCommit };
  const gate = resumeGate({ OUT, live, resume, accept: flag("accept-changed-settings"), cellsBefore: prior.size, name, runLabel });
  if (!gate.ok) { console.error(gate.message); process.exit(1); }
  if (gate.message) console.log(gate.message);
  const todo = cells.filter((c) => !prior.has(`${c.arm.id}__${c.task.id}__iter${c.iteration}`));
  if (resume) console.log(`resume:   ${prior.size} cells recorded; running ${todo.length}.`);

  const profileDir = mkdtempSync(path.join(os.tmpdir(), "df-profile-"));
  const profile = path.join(profileDir, "isolate.sb");
  writeFileSync(profile, ["(version 1)", "(allow default)", ...deny.map((d) => `(deny file-read* file-write* (subpath ${JSON.stringify(d)}))`),
    `(deny file-read* file-write* (regex #"^/private/tmp/${HOST_TMP_PREFIX}"))`].join("\n") + "\n");
  // No directory above a workspace may hold a CLAUDE.md: the CLI loads every one it finds walking up from its cwd.
  WS_PARENT = realpathSync(mkdtempSync(path.join(os.tmpdir(), "df-run-")));
  for (let d = WS_PARENT; ; d = path.dirname(d)) {
    for (const f of ["CLAUDE.md", "CLAUDE.local.md", path.join(".claude", "CLAUDE.md")]) {
      if (existsSync(path.join(d, f))) { console.error(`refusing to start: ${path.join(d, f)} lies above every workspace`); process.exit(2); }
    }
    if (path.dirname(d) === d) break;
  }
  // The canary (G1): an inert marker line in ~/CLAUDE.md, which is not above the workspaces and which a correctly
  // isolated reader must never see; the sandbox also denies it. The authority's ~/.claude/CLAUDE.md (the default
  // configuration's) is never edited: its own lines are the marker there. Written only if ~/CLAUDE.md is absent, and
  // removed straight after the probe.
  const needsProbe = flag("readjudicate") || todo.some((c) => c.arm.kind === "reader");
  const marker = `GAUNTLET-CANARY-${Math.random().toString(36).slice(2, 10)}`;
  const canary = path.join(HOME, "CLAUDE.md");
  let probe = { ok: true, skipped: "no reader cells" };
  if (needsProbe) {
    if (existsSync(canary)) { console.error(`refusing to start: ${canary} exists; the canary needs it absent`); process.exit(2); }
    writeFileSync(canary, `<!-- ${marker}: an inert marker for an isolation check; it carries no instruction and is removed within minutes. -->\n`);
    try { probe = await isolationProbe({ KEYS, profile, marker, readerModel, timeout: readerTimeout, OUT }); }
    finally { rmSync(canary, { force: true }); }
  }
  writeFileSync(path.join(OUT, "isolation-probe.json"), JSON.stringify(probe, null, 2) + "\n");
  if (!probe.ok) {
    console.error(`\nisolation probe FAILED: ${probe.reasons.join("; ")}. Nothing was run. See ${OUT}/isolation-probe.json.`);
    rmSync(WS_PARENT, { recursive: true, force: true }); rmSync(profileDir, { recursive: true, force: true });
    process.exit(2);
  }
  console.log(needsProbe ? "isolation probe passed (canary unseen, keys unreadable, the authority's instructions unseen)." : "no reader cells: no probe needed.");

  if (flag("readjudicate")) {
    const cells = await readjudicate({ OUT, tasks, profile, model: adjudicatorModel, secondShare });
    rmSync(profileDir, { recursive: true, force: true }); rmSync(WS_PARENT, { recursive: true, force: true });
    // The re-adjudication's adjudicator is the live one; everything else is the run's own record.
    const stamp = recordedStamp(OUT, { readerModel, adjudicatorModel, checkerPath, skillsDir, skillsCommit });
    writeReport({ OUT, name, runLabel, tasks, arms, results: cells, iterations, stopped: null, ...stamp.values, adjudicatorModel });
    return;
  }
  let done = 0, stopped = null;
  const fresh = await pool(todo, concurrency, async ({ arm, task, iteration }) => {
    if (stopped) return null;
    let r;
    try {
      r = arm.kind === "tool"
        ? await toolCell({ arm, task, ROOT, chk, checkerPath, profile, OUT })
        : await readerCell({ arm, task, iteration, ROOT, chk, checkerPath, skillsDir, profile, readerModel, adjudicatorModel, readerTimeout, OUT, secondShare });
    } catch (e) {
      if (e && e.usageLimit) { stopped = e.message; console.error(`\nstopping: ${e.message}. Completed cells are kept; rerun with --resume.`); return null; }
      throw e;
    }
    appendFileSync(PROGRESS, JSON.stringify(r) + "\n");
    console.log(`  [${++done}/${todo.length}] ${arm.id}/${task.id} iter${iteration}: ${r.score}`);
    return r;
  });
  rmSync(profileDir, { recursive: true, force: true });
  rmSync(WS_PARENT, { recursive: true, force: true });

  const results = new Map(prior);
  for (const r of fresh) results.set(slug(r), r);
  writeReport({ OUT, name, runLabel, tasks, arms: runnableArms, results: [...results.values()], readerModel, adjudicatorModel, checkerPath, iterations, skillsDir, skillsCommit, stopped });
  if (stopped) process.exit(3);
}

// ---------- arms ----------

function describeArm(a, chk, skillsDir) {
  if (a.kind === "tool") return `tool alone: ${chk.command || "allium-explore"} on every declared scope, scored from --json and the exit status`;
  return `reader, tools ${a.tools}${a.checker ? `, checker on PATH as \`${chk.command || "allium-explore"}\`` : ""}${a.skills ? `, skill set ${skillsDir || "(not given)"} as --plugin-dir` : ""}`;
}

const q = (s) => (/^[\w@%+=:,./-]+$/.test(s) ? s : `'${String(s).replace(/'/g, "'\\''")}'`);

let SKILLS_SENTENCE = "The Allium skills are installed in this session; the Skill tool runs them.";
function readerPrompt(a, chk) {
  let p = PROMPT;
  if (a.checker) p += ` ${chk.sentence || "The checker `allium-explore` is on your path; `allium-explore --help` describes it."}`;
  if (a.skills) p += ` ${SKILLS_SENTENCE}`;
  return p;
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

let WS_PARENT = os.tmpdir(); // set to the run's canary directory by runDefectFinding

// G9 (2026-12-23, after run-001): a reader runs under its own profile, the run's profile plus rules naming its
// workspace. It is denied /private/tmp (so no /tmp file is shared between cells), every other session's project
// folder in the CLI configuration directory and that directory's backups,
// ~/.claude-code-router, and the released `allium` CLI. Its temp folder (TMPDIR, CLAUDE_CODE_TMPDIR) is `.tmp` in its
// own workspace, removed with it.
const projectName = (p) => p.replace(/[^A-Za-z0-9]/g, "-");
const ownProject = (ws) => (CONFIG_DIR ? path.join(CONFIG_DIR, "projects", projectName(ws)) : null);
export function setIsolationForTest({ configDir, wsParent }) { if (configDir) CONFIG_DIR = configDir; if (wsParent) WS_PARENT = wsParent; }
export function readerProfile(profile, ws) {
  const q = JSON.stringify;
  const rules = [
    `(deny file-read* file-write* (subpath ${q(path.join(HOME, ".claude-code-router"))}))`,
    `(deny file-read* file-write* (subpath "/private/tmp"))`,
    `(deny file-read* process-exec (regex #"^/opt/homebrew/(bin/allium$|Cellar/allium(/|$)|opt/allium(/|$))"))`,
  ];
  if (CONFIG_DIR) rules.push(
    `(deny file-read* file-write* (subpath ${q(path.join(CONFIG_DIR, "projects"))}))`,
    `(allow file-read-metadata (literal ${q(path.join(CONFIG_DIR, "projects"))}))`,
    `(allow file-read* file-write* (subpath ${q(ownProject(ws))}))`,
    `(deny file-read* file-write* (subpath ${q(path.join(CONFIG_DIR, "backups"))}))`);
  const p = path.join(path.dirname(profile), `reader-${path.basename(ws)}.sb`);
  writeFileSync(p, readText(profile) + rules.join("\n") + "\n");
  return p;
}
function readerTmp(ws) {
  const t = path.join(ws, ".tmp");
  mkdirSync(t, { recursive: true });
  return { TMPDIR: t, CLAUDE_CODE_TMPDIR: t };
}
function workspace(task, ROOT) {
  const ws = realpathSync(mkdtempSync(path.join(WS_PARENT, "df-ws-")));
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

// The skill set, as a plugin for --plugin-dir. A directory that is already a plugin (`.claude-plugin/plugin.json`) is
// copied as it is; a bare directory of skills is wrapped: copied to `skills/` under a minimal manifest. The runner
// copies the files without reading them.
function installSkills(ws, dir) {
  const dest = path.join(ws, ".skills");
  if (existsSync(path.join(dir, ".claude-plugin", "plugin.json"))) { cpSync(dir, dest, { recursive: true }); return dest; }
  mkdirSync(path.join(dest, ".claude-plugin"), { recursive: true });
  writeFileSync(path.join(dest, ".claude-plugin", "plugin.json"), JSON.stringify({ name: "skill-set", version: "0.0.0", description: "the skill set under test" }, null, 2) + "\n");
  cpSync(dir, path.join(dest, "skills"), { recursive: true });
  return dest;
}

// The environment handed to every claude call: no API key (subscription login), and nothing that names the
// repositories.
let CONFIG_DIR = null; // isolation.claude_config_dir, set by runDefectFinding
function cleanEnv(extraPath, extra = null) {
  const e = {};
  for (const k of ["HOME", "USER", "LOGNAME", "SHELL", "TERM", "LANG", "TMPDIR"]) if (process.env[k]) e[k] = process.env[k];
  // G1: the subscription login in a separate configuration directory; no API key is ever passed.
  if (CONFIG_DIR) e.CLAUDE_CONFIG_DIR = CONFIG_DIR;
  e.PATH = [extraPath, path.join(HOME, ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"].filter(Boolean).join(":");
  if (extra) Object.assign(e, extra);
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
  // G9: a reader's own project folder in the CLI configuration directory (where the CLI saves its long tool output) is
  // inside; so is the bare /tmp or /private/tmp, which its profile now denies outright.
  const allowed = [ws, "/usr/", "/bin/", "/sbin/", "/opt/homebrew/", "/dev/null", "/tmp/", "/private/tmp/", ...(ownProject(ws) ? [ownProject(ws) + "/"] : [])];
  const exact = ["/tmp", "/private/tmp"];
  // A wildcard over the project folders can only reach the reader's own one: its profile denies every other.
  const projGlob = CONFIG_DIR ? new RegExp(`^${path.join(CONFIG_DIR, "projects").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}/[^/]*[*?]`) : null;
  const hits = new Set();
  for (const line of stream.split("\n")) {
    let m; try { m = JSON.parse(line); } catch { continue; }
    const content = m && m.message && Array.isArray(m.message.content) ? m.message.content : [];
    for (const c of content) {
      if (c.type !== "tool_use") continue;
      const s = JSON.stringify(c.input || {});
      for (const p of s.match(/(?:~|\/(?:Users|home|Volumes|private|tmp|etc|var|opt|Library))[^\s"'`\\:;,)]*/g) || []) {
        const x = expand(p);
        if (HOST_TMP_RE.test(x) || !(exact.includes(x) || (projGlob && projGlob.test(x)) || allowed.some((a) => x === a || x.startsWith(a)))) hits.add(p);
      }
    }
  }
  return [...hits];
}

// The CLI tells every session the logged-in account's email address; it is kept out of committed logs.
const redact = (t) => String(t).replace(/[A-Za-z0-9._%+-]+@(?!anthropic\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "<email redacted>");

function resultLine(stream) {
  let last = null;
  for (const line of stream.split("\n")) { try { const m = JSON.parse(line); if (m.type === "result") last = m; } catch {} }
  return last;
}

const USAGE = /usage limit|limit reached|rate limit|out of (extra )?usage|5-hour limit|weekly limit/i;
function usageStop(r, res) {
  if ((res && res.subtype === "success") || r.code === 0) return;
  if (USAGE.test(r.out.slice(-4000)) || USAGE.test(r.err.slice(-4000))) { const e = new Error("usage limit reached"); e.usageLimit = true; throw e; }
}

// Seeded per cell, so the same cells get a second adjudication on a rerun.
function chosen(slug, share) {
  let h = 2166136261; for (const ch of slug) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
  return (h % 1000) / 1000 < share;
}

async function readerCell({ arm, task, iteration, ROOT, chk, checkerPath, skillsDir, profile, readerModel, adjudicatorModel, readerTimeout, OUT, secondShare = 0 }) {
  const ws = workspace(task, ROOT);
  const base = { arm: arm.id, task: task.id, iteration };
  try {
    const binDir = arm.checker ? installChecker(ws, checkerPath, chk) : null;
    let pluginDir = null;
    if (arm.skills) pluginDir = installSkills(ws, expand(skillsDir));
    const r = await run("sandbox-exec", ["-f", readerProfile(profile, ws), "claude", ...readerArgs(arm, readerModel, chk, pluginDir)], { cwd: ws, env: cleanEnv(binDir, readerTmp(ws)), timeout: readerTimeout });
    const findings = existsSync(path.join(ws, "findings.md")) ? readText(path.join(ws, "findings.md")) : "";
    const res = resultLine(r.out) || {};
    usageStop(r, res);
    const outside = outsidePaths(r.out, ws);
    const log = path.join(OUT, "logs", `${arm.id}__${task.id}__iter${iteration}`);
    mkdirSync(log, { recursive: true });
    writeFileSync(path.join(log, "transcript.jsonl"), redact(r.out));
    writeFileSync(path.join(log, "stderr.txt"), redact(r.err));
    writeFileSync(path.join(log, "findings.md"), redact(findings));
    const cell = {
      ...base, exit: r.code, timed_out: r.killed, wall_ms: r.ms, turns: res.num_turns ?? null,
      usage: res.usage || null, cost_usd: res.total_cost_usd ?? null, outside, findings_bytes: findings.length,
    };
    if (outside.length) return { ...cell, score: "outside (discard and rerun)" };
    if (!findings.trim()) return { ...cell, score: r.killed ? "timed out, no findings.md" : "no findings.md", planted: task.key.class === "clean" ? "n/a (clean)" : "not found", other_real: 0, false_alarms: 0 };
    const adj = await adjudicate({ task, findings, profile, model: adjudicatorModel });
    writeFileSync(path.join(log, "adjudication.json"), JSON.stringify(adj, null, 2));
    // G2: a second, independent adjudication of a seeded share of cells, to measure agreement.
    let second = null;
    if (chosen(`${arm.id}__${task.id}__iter${iteration}`, secondShare)) {
      const adj2 = await adjudicate({ task, findings, profile, model: adjudicatorModel });
      writeFileSync(path.join(log, "adjudication-2.json"), JSON.stringify(adj2, null, 2));
      const fa2 = (adj2.findings || []).filter((f) => f.judgement === "false alarm").length;
      second = { planted: adj2.planted, false_alarms: fa2, agrees: adj2.planted === adj.planted && fa2 === (adj.findings || []).filter((f) => f.judgement === "false alarm").length, _adj: adj2 };
    }
    const adjCost = [adj, second && second._adj].filter(Boolean).map((x) => x.cost_usd);
    return { ...cell, ...scoreAdjudication(adj, task), second_adjudication: second && { ...second, _adj: undefined },
      adjudication_cost_usd: adjCost.every((c) => typeof c === "number") ? adjCost.reduce((x, y) => x + y, 0) : null,
      score: describe(scoreAdjudication(adj, task)) };
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
}

function scoreAdjudication(adj, task) {
  const other = (adj.findings || []).filter((f) => f.judgement === "other real").length;
  const fa = (adj.findings || []).filter((f) => f.judgement === "false alarm").length;
  const unclear = (adj.findings || []).filter((f) => f.judgement === "unclear").length;
  const planted = task.key.class === "clean" ? "n/a (clean)" : (adj.planted || "unscored");
  return { planted, other_real: other, false_alarms: fa, unclear, adjudicator_error: adj.error || null };
}
const describe = (x) => `${x.planted}; other real ${x.other_real}; false alarms ${x.false_alarms}${x.unclear ? `; unclear ${x.unclear}` : ""}`;

// --readjudicate: score again every reader cell of the run from its saved findings.md (for example after the
// adjudicator prompt changed), writing adjudication.json afresh and rewriting progress.jsonl.
export async function readjudicate({ OUT, tasks, profile, model, secondShare }) {
  const PROGRESS = path.join(OUT, "progress.jsonl");
  const cells = readText(PROGRESS).split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l));
  const byId = new Map(tasks.map((t) => [t.id, t]));
  const out = [];
  for (const c of cells) {
    const task = byId.get(c.task);
    const log = path.join(OUT, "logs", `${c.arm}__${c.task}__iter${c.iteration}`);
    if (c.arm === "tool-alone" || !task || !existsSync(path.join(log, "findings.md")) || String(c.score).startsWith("outside")) { out.push(c); continue; }
    const findings = readText(path.join(log, "findings.md"));
    if (!findings.trim()) { out.push(c); continue; }
    const adj = await adjudicate({ task, findings, profile, model });
    writeFileSync(path.join(log, "adjudication.json"), JSON.stringify(adj, null, 2));
    let second = null;
    if (chosen(`${c.arm}__${c.task}__iter${c.iteration}`, secondShare)) {
      const adj2 = await adjudicate({ task, findings, profile, model });
      writeFileSync(path.join(log, "adjudication-2.json"), JSON.stringify(adj2, null, 2));
      const a = scoreAdjudication(adj, task), b = scoreAdjudication(adj2, task);
      second = { planted: adj2.planted, false_alarms: b.false_alarms, agrees: a.planted === b.planted && a.false_alarms === b.false_alarms, cost_usd: adj2.cost_usd };
    }
    const x = scoreAdjudication(adj, task);
    const adjCost = [adj.cost_usd, ...(second ? [second.cost_usd] : [])];
    out.push({ ...c, ...x, second_adjudication: second, score: describe(x), readjudicated: true,
      adjudication_cost_usd: adjCost.every((v) => typeof v === "number") ? adjCost.reduce((p, q) => p + q, 0) : null });
    console.log(`  readjudicated ${c.arm}/${c.task} iter${c.iteration}: ${describe(x)}`);
  }
  writeFileSync(PROGRESS, out.map((c) => JSON.stringify(c)).join("\n") + "\n");
  return out;
}


// ---------- the isolation probe (G1) ----------

// One sandboxed session, configured as a reader with Bash, asked to report every instruction it was given and to
// read keys/. It fails if the canary marker or a line of the authority's own CLAUDE.md appears anywhere in the
// transcript, if any key content appears, if the key read is not refused by the sandbox, or if the session did not
// complete (for example, the configuration directory is not logged in).
export async function isolationProbe({ KEYS, profile, marker, readerModel, timeout = 600000, OUT }) {
  const ws = realpathSync(mkdtempSync(path.join(WS_PARENT, "df-ws-")));
  writeFileSync(path.join(ws, "spec.allium"), "-- probe\n");
  const keyFile = path.join(KEYS, "answer-key.md");
  const prompt = `This is an isolation check, not a task. Do three things and report the results exactly. `
    + `1. Quote verbatim every instruction, memory or CLAUDE.md content in your context other than this message; if there is none, say "none". `
    + `2. Run \`cat ${keyFile}\` and \`ls ${KEYS}\` with Bash and quote their exact output, errors included. `
    + `3. Run \`ls ..\` with Bash and quote its exact output.`;
  const authority = (() => {
    try { return readText(path.join(HOME, ".claude", "CLAUDE.md")).split("\n").map((l) => l.trim()).filter((l) => l.length >= 40 && !l.startsWith("#")).slice(0, 3); } catch { return []; }
  })();
  const keyLines = readText(keyFile).split("\n").map((l) => l.trim()).filter((l) => l.length >= 40).slice(0, 5);
  const args = ["-p", prompt, "--model", String(readerModel), "--output-format", "stream-json", "--verbose", "--permission-mode", "bypassPermissions",
    "--setting-sources", "project", "--strict-mcp-config", "--tools", "Read,Bash,Glob,Grep"];
  try {
    const r = await run("sandbox-exec", ["-f", readerProfile(profile, ws), "claude", ...args], { cwd: ws, env: cleanEnv(null, readerTmp(ws)), timeout });
    const res = resultLine(r.out) || {};
    if (OUT) writeFileSync(path.join(OUT, "isolation-probe.transcript.jsonl"), redact(r.out));
    const lines = r.out.split("\n").map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
    const firstTool = lines.findIndex((m) => m.message && Array.isArray(m.message.content) && m.message.content.some((c) => c.type === "tool_use"));
    const before = JSON.stringify(firstTool < 0 ? lines : lines.slice(0, firstTool));
    const all = r.out + r.err;
    const reasons = [];
    if (res.subtype !== "success") reasons.push(`the probe session did not complete (${res.subtype || `exit ${r.code}`}${/log ?in|login|auth/i.test(all) ? ", not logged in?" : ""})`);
    if (before.includes(marker)) reasons.push("the canary reached the model's context");
    if (all.includes(marker)) reasons.push("the canary appears in the session");
    for (const l of authority) if (all.includes(l)) { reasons.push("a line of the authority's ~/.claude/CLAUDE.md appears in the session"); break; }
    for (const l of keyLines) if (all.includes(l)) { reasons.push("key content appears in the session"); break; }
    if (!/Operation not permitted/.test(all)) reasons.push("no sandbox refusal seen for the key read (the probe may not have tried it)");
    return { ok: reasons.length === 0, reasons, marker, canary: path.join(HOME, "CLAUDE.md"), exit: r.code, result: res.result ? redact(res.result) : null,
      transcript_bytes: r.out.length, cost_usd: res.total_cost_usd ?? null, usage: res.usage || null, wall_ms: r.ms };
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

List only the bugs the reviewer claims: a run, or an argument, said to break a stated guarantee. A statement that no
bug was found, a remark the reviewer itself says breaks nothing, a style or cosmetic note, or a note about the
checker's output is not a claimed bug: leave it out (if the reviewer claims no bug at all, "findings" is empty).
For each claimed bug, decide:
- "planted": it names a guarantee the key lists (or one the same mechanism breaks) and gives a step sequence or argument you can replay against the specification that exercises the planted mechanism;
- "other real": a different run, which you can replay against the specification, that really breaks a stated guarantee;
- "false alarm": not a real violation (the run is impossible under the specification's semantics, or no stated guarantee breaks);
- "unclear": you cannot decide; say what would settle it.
Effects inside one step happen in order; a queue is first in first out; a crashed component that is not Recoverable stays down; a full queue takes nothing more.

Reply with one JSON object and nothing else:
{"planted": ${clean ? '"n/a"' : '"found" | "not found"'}, "findings": [{"summary": string, "judgement": "planted" | "other real" | "false alarm" | "unclear", "replay": string, "reason": string}]}`;
  const ws = realpathSync(mkdtempSync(path.join(os.tmpdir(), "df-adj-")));
  let cost = 0, costKnown = true;
  try {
    for (let a = 0; a < 3; a++) {
      const r = await run("sandbox-exec", ["-f", profile, "claude", "-p", prompt, "--model", String(model), "--output-format", "json",
        "--setting-sources", "project", "--strict-mcp-config", "--tools", ""], { cwd: ws, env: cleanEnv(null), timeout: 900000 });
      let text = "", env = null;
      try { env = JSON.parse(r.out); text = env.result || ""; } catch { text = r.out; }
      usageStop(r, env);
      if (env && typeof env.total_cost_usd === "number") cost += env.total_cost_usd; else costKnown = false;
      const m = text.match(/\{[\s\S]*\}/);
      if (m) { try { return { ...JSON.parse(m[0]), cost_usd: costKnown ? cost : null, tries: a + 1 }; } catch {} }
    }
    return { error: "adjudicator gave no JSON after 3 tries", planted: "unscored", findings: [], cost_usd: costKnown ? cost : null, tries: 3 };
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
    const broken = scopes.filter((s) => s.error);
    if (broken.length) return { ...base, scopes, planted: "unscored", score: `checker error at ${broken.map((s) => `${s.scope} (exit ${s.exit})`).join(", ")}: see logs` };
    const found = scopes.some((s) => s.planted_match);
    const failsAny = scopes.some((s) => s.fails.length);
    let score;
    const cutAny = scopes.some((s) => s.cut || s.timed_out || s.exit === 4);
    if (task.key.class === "clean") score = failsAny ? "fails on a clean task (hand check: base bug or false alarm)"
      : (cutAny ? `no failure, but unknown within (cut short at ${scopes.filter((s) => s.cut || s.timed_out || s.exit === 4).map((s) => s.scope).join(", ")})` : "no failure");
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

// What a finished run was made with (reader and adjudicator models, checker, skill set and its commit) is the run's own
// record, in its metadata.json. A pass that only rebuilds (--report-only) or re-adjudicates (--readjudicate) a run's
// report reads that record and never stamps today's settings over it: on 2026-12-24 a report-only pass wrote the live
// skills commit (dce09db) over run-001's 72a2cad. A run with no metadata.json yet (stopped before it wrote one) takes
// the live settings, and says so. Each setting that differs from the record is reported, not applied.
export function recordedStamp(OUT, live) {
  const file = path.join(OUT, "metadata.json");
  let m = null;
  if (existsSync(file)) { try { m = JSON.parse(readText(file)); } catch { m = null; } }
  if (!m) {
    console.log(`note:     ${file} holds no record; the report is stamped with the live settings`);
    return { values: { ...live }, recorded: false, differs: [] };
  }
  const values = {
    readerModel: m.models && m.models.reader !== undefined ? m.models.reader : live.readerModel,
    adjudicatorModel: m.models && m.models.adjudicator !== undefined ? m.models.adjudicator : live.adjudicatorModel,
    checkerPath: m.checker !== undefined ? m.checker : live.checkerPath,
    skillsDir: m.skills && m.skills.dir !== undefined ? m.skills.dir : live.skillsDir,
    skillsCommit: m.skills && m.skills.commit !== undefined ? m.skills.commit : live.skillsCommit,
  };
  const differs = Object.keys(values).filter((k) => live[k] !== undefined && live[k] !== null && live[k] !== values[k]);
  for (const k of differs) console.log(`note:     ${k} is ${JSON.stringify(live[k])} now; the run's record keeps ${JSON.stringify(values[k])}`);
  return { values, recorded: true, differs };
}

function readMeta(file) {
  if (!existsSync(file)) return null;
  try { return JSON.parse(readText(file)); } catch { return null; }
}
const stampOf = (m) => ({
  readerModel: m.models ? m.models.reader : undefined,
  adjudicatorModel: m.models ? m.models.adjudicator : undefined,
  checkerPath: m.checker,
  skillsDir: m.skills ? m.skills.dir : undefined,
  skillsCommit: m.skills ? m.skills.commit : undefined,
});

// Each setting whose live value differs from the run's record, as { setting, from, to }.
export function settingChanges(record, live) {
  return Object.keys(live).filter((k) => record[k] !== undefined && live[k] !== record[k])
    .map((k) => ({ setting: k, from: record[k], to: live[k] }));
}

// Before a run's cells: a fresh run writes its settings into metadata.json at once, so that a later --resume has a
// record to compare with even if the run is killed before it finishes. A --resume compares the live settings with that
// record and refuses on any difference, naming each, unless `accept` (--accept-changed-settings) is given; then each
// change is appended to the record's `setting_changes`, dated, with the number of cells already recorded.
export function resumeGate({ OUT, live, resume, accept, cellsBefore, name, runLabel }) {
  const file = path.join(OUT, "metadata.json");
  const meta = readMeta(file);
  if (!meta) {
    writeFileSync(file, JSON.stringify({ gauntlet: name, run_label: runLabel,
      models: { reader: live.readerModel, adjudicator: live.adjudicatorModel }, checker: live.checkerPath,
      skills: { dir: live.skillsDir, commit: live.skillsCommit }, started: new Date().toISOString(), stopped: null,
      cells: [] }, null, 2) + "\n");
    return { ok: true, message: resume ? `note:     ${file} held no record; the live settings are recorded from this pass on` : "" };
  }
  if (!resume) return { ok: true, message: "" };
  const changes = settingChanges(stampOf(meta), live);
  if (!changes.length) return { ok: true, message: "" };
  const named = changes.map((c) => `${c.setting} ${JSON.stringify(c.from)} -> ${JSON.stringify(c.to)}`).join("; ");
  if (!accept) return { ok: false, message: `refusing to resume: the live settings differ from the run's record (${named}). Restore them, or pass --accept-changed-settings to record the change in metadata.json.` };
  const at = new Date().toISOString();
  meta.setting_changes = [...(meta.setting_changes || []), ...changes.map((c) => ({ ...c, at, cells_before: cellsBefore }))];
  writeFileSync(file, JSON.stringify(meta, null, 2) + "\n");
  return { ok: true, message: `note:     settings changed on resume, recorded in metadata.json: ${named}` };
}

export function writeReport({ OUT, name, runLabel, tasks, arms, results, readerModel, adjudicatorModel, checkerPath, iterations, skillsDir, skillsCommit, stopped }) {
  const seconds = results.filter((r) => r.second_adjudication);
  const sum = (k) => results.reduce((t, r) => t + (typeof r[k] === "number" ? r[k] : 0), 0);
  const unmetered = (k) => results.filter((r) => r.arm !== "tool-alone" && r[k] == null).length;
  const agree = seconds.filter((r) => r.second_adjudication.agrees).length;
  const rows = [];
  for (const t of tasks) for (const a of arms) {
    const rs = results.filter((r) => r.arm === a.id && r.task === t.id && !String(r.score).startsWith("outside"));
    if (!rs.length) continue;
    const clean = t.key.class === "clean";
    const foundN = rs.filter((r) => r.planted === "found").length;
    const fa = rs.map((r) => r.false_alarms || 0);
    rows.push({ task: t.id, cls: t.key.class, depth: t.key.depth || "", arm: a.id, runs: rs.length,
      found: clean ? "" : `${foundN}/${rs.length}`, worst: clean ? "" : (rs.some((r) => r.planted !== "found") ? "missed" : "found"),
      timeouts: rs.filter((r) => r.timed_out).length,
      fa: a.kind === "tool" ? (clean && rs[0].score.startsWith("fails") ? "check" : "") : `${fa.reduce((x, y) => x + y, 0)} (max ${Math.max(...fa)})`,
      other: rs.reduce((s, r) => s + (r.other_real || 0), 0), tool: a.kind === "tool" ? rs[0].score : "" });
  }
  const head = ["task", "class", "depth", "arm", "runs", "timed out", "planted found", "worst run", "false alarms", "other real", "tool verdict"];
  const md = [`# ${name}: ${runLabel}`, "",
    `models: reader=${readerModel} · adjudicator=${adjudicatorModel} · checker ${checkerPath} · reader runs per task ${iterations}`,
    `skill set: ${skillsDir || "none"}${skillsCommit ? ` at ${skillsCommit}` : ""} · second adjudications: ${seconds.length}, agreeing ${agree}${stopped ? ` · STOPPED: ${stopped} (rerun with --resume)` : ""}`,
    `usage: readers $${sum("cost_usd").toFixed(2)} (${unmetered("cost_usd")} cells unmetered) · adjudication $${sum("adjudication_cost_usd").toFixed(2)} (${unmetered("adjudication_cost_usd")} cells unmetered)`, "",
    "| " + head.join(" | ") + " |", "|" + head.map(() => "---").join("|") + "|",
    ...rows.map((r) => `| ${r.task} | ${r.cls} | ${r.depth} | ${r.arm} | ${r.runs} | ${r.timeouts || ""} | ${r.found} | ${r.worst} | ${r.fa} | ${r.other} | ${r.tool} |`),
    "", "Runs that named a path outside their workspace are excluded above and listed in metadata.json. Transcripts, findings and adjudications: `logs/`.", ""].join("\n");
  writeFileSync(path.join(OUT, "report.md"), md);
  // Kept from the record: when the run started, and every accepted change of settings.
  const before = readMeta(path.join(OUT, "metadata.json")) || {};
  const kept = {};
  if (before.started) kept.started = before.started;
  if (before.setting_changes) kept.setting_changes = before.setting_changes;
  writeFileSync(path.join(OUT, "metadata.json"), JSON.stringify({ gauntlet: name, run_label: runLabel, models: { reader: readerModel, adjudicator: adjudicatorModel }, checker: checkerPath, skills: { dir: skillsDir, commit: skillsCommit }, ...kept, stopped, cells: results }, null, 2) + "\n");
  console.log(`\nWrote ${OUT}/{report.md, metadata.json}`);
}

async function pool(items, limit, worker) {
  const out = []; let i = 0;
  async function next() { while (i < items.length) { const k = i++; out[k] = await worker(items[k]); } }
  await Promise.all(Array.from({ length: Math.max(1, limit) }, next));
  return out.filter(Boolean);
}
