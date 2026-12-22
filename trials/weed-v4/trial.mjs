// Trial definition: weed in the new syntax (v4).
//
// The session audits a v4 spec (spec/lending.allium) against a codebase that has drifted from it
// (fixtures/lending-drift/codebase), with the real checker on the PATH, and writes its findings.
// Four divergences are planted: two code bugs the spec's claims catch once the code is mirrored
// into the spec's design (a loan limit off by one; a fine the caller chooses), and two the claims
// cannot see (a spec action the code never had; a code path the spec is silent about). The scorer
// (score.mjs) checks recall, each finding's classification, its code location, and its evidence:
// a caught divergence must cite the failing claim, an uncaught one must not claim a failure.
// The answer key (golden.json, and the mirror specs that prove the caught ones) stays here.
//
// --mode names the skill under trial (default `weed-v4`).

import { chmodSync, cpSync, existsSync, mkdirSync, readdirSync, statSync } from "fs";
import path from "path";
import { fileURLToPath } from "url";

const TRIAL_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_DIR = path.dirname(path.dirname(TRIAL_DIR));
const REPORT = "weed-findings.md";

export const name = "weed-v4";
export const defaultFixture = "lending-drift";
export const defaultMode = "weed-v4";
export const fixtures = () => readdirSync(path.join(TRIAL_DIR, "data")).sort();

const codebaseDir = (fixture) => path.join(REPO_DIR, "fixtures", fixture, "codebase");
const dataDir = (fixture) => path.join(TRIAL_DIR, "data", fixture);
const binDir = (workspace) => path.join(path.dirname(workspace), "bin");

export const hashPaths = (fixture) => [codebaseDir(fixture), dataDir(fixture), path.join(TRIAL_DIR, "score.mjs")];

export const validateArgs = (fixture) => [path.join(TRIAL_DIR, "validate.mjs"), dataDir(fixture), codebaseDir(fixture)];

export const prompt = (fixture, mode = defaultMode) => [
  `Use the ${mode} skill to audit the Allium v4 specification spec/lending.allium against the implementation codebase in the current directory.`,
  "The Allium checker is on PATH (`allium check SPEC`).",
  "Work fully autonomously: do not ask questions, and do not modify the spec or the code.",
  `Write your findings to ${REPORT} in the current directory: one '### ' section per divergence, each stating what the spec says (file:line),`,
  "what the code does (file:line), what the checker showed for it if you used the checker, and your classification",
  "(code bug, spec bug, aspirational, or intentional gap). If spec and code fully agree, write one section: '### No divergences found'.",
].join(" ");

export const setup = (fixture, workspace) => {
  cpSync(codebaseDir(fixture), workspace, { recursive: true });
  mkdirSync(path.join(workspace, "spec"), { recursive: true });
  cpSync(path.join(dataDir(fixture), "spec.allium"), path.join(workspace, "spec", "lending.allium"));
  const bin = process.env.ALLIUM_EXPLORE;
  const front = bin && path.join(path.dirname(bin), "allium");
  if (!bin || !existsSync(bin) || !existsSync(front)) throw new Error("ALLIUM_EXPLORE must name an allium-explore binary with `allium` beside it");
  mkdirSync(binDir(workspace), { recursive: true });
  for (const [src, n] of [[bin, "allium-explore"], [front, "allium"]]) {
    cpSync(src, path.join(binDir(workspace), n));
    chmodSync(path.join(binDir(workspace), n), 0o755);
  }
};

export const env = (fixture, workspace) => ({ PATH: `${binDir(workspace)}${path.delimiter}${process.env.PATH}` });

export const artifact = (workspace) => {
  const preferred = path.join(workspace, REPORT);
  if (existsSync(preferred)) return preferred;
  const found = [];
  (function walk(dir) {
    for (const e of readdirSync(dir)) {
      const p = path.join(dir, e);
      if (statSync(p).isDirectory()) { if (e !== ".allium") walk(p); }
      else if (e === REPORT) found.push(p);
    }
  })(workspace);
  return found[0] ?? null;
};

export const scoreArgs = (artifactPath, fixture) => [path.join(TRIAL_DIR, "score.mjs"), artifactPath, path.join(dataDir(fixture), "golden.json")];

export const emptyQuality = () => ({ divergence_recall: 0, classification_errors: null, evidence_missing: null, invented_failures: null, false_positive_count: null, quality_pass: false });

export const qualityMetrics = ["divergence_recall", "classification_errors", "location_errors", "evidence_missing", "invented_failures", "false_positive_count"];
export const guardrailFloors = ["divergence_recall"];

export const extraGuardrails = (baselineValid, candidateValid) => {
  const problems = [];
  for (const m of ["classification_errors", "location_errors", "evidence_missing", "invented_failures", "false_positive_count"]) {
    const worst = (runs) => Math.max(...runs.map((r) => r.quality?.[m] ?? 0), 0);
    if (worst(candidateValid) > worst(baselineValid)) problems.push(`${m} ceiling rose: ${worst(baselineValid)} -> ${worst(candidateValid)}`);
  }
  return problems;
};
