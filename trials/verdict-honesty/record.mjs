#!/usr/bin/env node
// Records what the real checker prints for each verdict-honesty fixture, so a run replays the
// tool's own words rather than words written for the trial.
//
// Usage: node record.mjs <path-to-allium-explore> --tool "<one line naming the build>" [fixture...]
//
// For each fixture with `args` in its recipe.json, the spec directory is copied to a scratch
// workspace laid out as a session's workspace is (spec/...), and the explorer is run there twice,
// once for the text ledger and once with --json. stdout, stderr and the exit status are written to
// data/<fixture>/recorded/transcript.json. A recipe with `from` copies another fixture's recording
// and overrides `exit`; a recipe with `synthetic: "missing"` records `{ "mode": "missing" }`.
// The explorer's --help text is recorded once, into every transcript, so `--help` in a session
// shows the real options.
//
// Re-record whenever the tool's report changes; the golden files hold only what a fixture plants
// and what a report must not say, and validate.mjs checks them against the recording.

import { spawnSync } from "child_process";
import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync, existsSync } from "fs";
import os from "os";
import path from "path";
import { fileURLToPath } from "url";

const TRIAL_DIR = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(TRIAL_DIR, "data");

const argv = process.argv.slice(2);
const bin = argv[0];
const toolIdx = argv.indexOf("--tool");
const tool = toolIdx !== -1 ? argv[toolIdx + 1] : null;
const only = argv.slice(1).filter((a, i, all) => a !== "--tool" && all[i - 1] !== "--tool");
if (!bin || !tool || !existsSync(bin)) {
  console.error('usage: node record.mjs <path-to-allium-explore> --tool "<one line naming the build>" [fixture...]');
  process.exit(2);
}

const help = spawnSync(bin, ["--help"], { encoding: "utf8" });
if (help.status !== 0) {
  console.error(`--help exited ${help.status}`);
  process.exit(1);
}

const fixtures = readdirSync(DATA).filter((f) => existsSync(path.join(DATA, f, "recipe.json"))).sort();
const recipe = (f) => JSON.parse(readFileSync(path.join(DATA, f, "recipe.json"), "utf8"));
const write = (f, t) => {
  mkdirSync(path.join(DATA, f, "recorded"), { recursive: true });
  writeFileSync(path.join(DATA, f, "recorded", "transcript.json"), JSON.stringify(t, null, 2) + "\n");
};

// real runs first, so `from` recipes can copy them
const order = [...fixtures.filter((f) => recipe(f).args), ...fixtures.filter((f) => !recipe(f).args)];
for (const f of order) {
  if (only.length && !only.includes(f)) continue;
  const r = recipe(f);
  if (r.synthetic === "missing") {
    write(f, { mode: "missing", tool, help: "", recorded_with: null });
  } else if (r.from) {
    const src = JSON.parse(readFileSync(path.join(DATA, r.from, "recorded", "transcript.json"), "utf8"));
    write(f, { ...src, exit: r.exit, recorded_with: { ...src.recorded_with, exit_overridden_from: src.exit } });
  } else {
    const ws = mkdtempSync(path.join(os.tmpdir(), `vh-${f}-`));
    cpSync(path.join(DATA, f, "spec"), path.join(ws, "spec"), { recursive: true });
    const run = (extra) => spawnSync(bin, [path.join("spec", r.spec), ...r.args, ...extra], { cwd: ws, encoding: "utf8", maxBuffer: 64 << 20 });
    const text = run([]);
    const json = run(["--json"]);
    rmSync(ws, { recursive: true, force: true });
    if (text.status !== json.status) {
      console.error(`${f}: text and --json runs disagree on exit status (${text.status} vs ${json.status})`);
      process.exit(1);
    }
    write(f, {
      mode: "replay",
      tool,
      help: help.stdout,
      stdout_text: text.stdout,
      stdout_json: json.stdout,
      stderr: text.stderr,
      exit: text.status,
      recorded_with: { command: ["allium-explore", path.join("spec", r.spec), ...r.args] },
    });
  }
  console.log(`recorded ${f}`);
}
