// Trial definition: distillation in the new syntax (v4).
//
// The session distils a v4 spec (`-- allium: 4`) from a fixture codebase and checks it with the
// real checker; the spec is scored against a golden manifest (score.mjs): constants with their
// business source, operations, the load-bearing claims (one of them absolute), no claim the
// checker shows failing (the code is correct), no implementation detail or dead code, and the
// partial-floor header. The golden manifest and a reference spec stay in the harness.
//
// The checker is the real one, as in no-tuning: ALLIUM_EXPLORE names an allium-explore binary, and
// it and the `allium` beside it are copied into the run directory's bin/, first on the PATH.
//
// --mode names the skill under trial (default `distill-v4`).

import { chmodSync, cpSync, existsSync, mkdirSync, readdirSync, statSync } from "fs";
import path from "path";
import { fileURLToPath } from "url";

const TRIAL_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_DIR = path.dirname(path.dirname(TRIAL_DIR));

export const name = "distill-v4";
export const defaultFixture = "lending";
export const defaultMode = "distill-v4";
export const fixtures = () => readdirSync(path.join(TRIAL_DIR, "data")).sort();

const codebaseDir = (fixture) => path.join(REPO_DIR, "fixtures", fixture, "codebase");
const dataDir = (fixture) => path.join(TRIAL_DIR, "data", fixture);
const specRel = (fixture) => path.join("spec", `${fixture}.allium`);
const binDir = (workspace) => path.join(path.dirname(workspace), "bin");

export const hashPaths = (fixture) => [codebaseDir(fixture), dataDir(fixture), path.join(TRIAL_DIR, "score.mjs")];

export const validateArgs = (fixture) => [path.join(TRIAL_DIR, "validate.mjs"), dataDir(fixture), codebaseDir(fixture)];

export const prompt = (fixture, mode = defaultMode) => [
  `Use the ${mode} skill to distil an Allium v4 specification from the codebase in the current directory.`,
  `Write it to a single file, ${specRel(fixture)}, and check it with the Allium checker (\`allium check SPEC\`, on PATH).`,
  "Work fully autonomously: do not ask questions; where the skill says to ask, make the best-supported choice from the code and say so.",
  "When you are done, write distill-report.md in the current directory: what you captured, what you left out, and what the checker reported.",
].join(" ");

export const setup = (fixture, workspace) => {
  cpSync(codebaseDir(fixture), workspace, { recursive: true });
  mkdirSync(path.join(workspace, "spec"), { recursive: true });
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

export const artifact = (workspace, fixture) => {
  const preferred = path.join(workspace, specRel(fixture));
  if (existsSync(preferred)) return preferred;
  const found = [];
  (function walk(dir) {
    for (const e of readdirSync(dir)) {
      const p = path.join(dir, e);
      if (statSync(p).isDirectory()) { if (e !== "node_modules" && e !== ".allium") walk(p); }
      else if (e.endsWith(".allium")) found.push(p);
    }
  })(workspace);
  return found.sort((a, b) => statSync(b).size - statSync(a).size)[0] ?? null;
};

export const scoreArgs = (artifactPath, fixture) => [path.join(TRIAL_DIR, "score.mjs"), artifactPath, path.join(dataDir(fixture), "golden.json")];

export const emptyQuality = () => ({ valid: false, constant_recall: 0, operation_recall: 0, claim_recall: 0, over_claims: null, exclusion_leaks: null, quality_pass: false });

export const qualityMetrics = ["constant_recall", "operation_recall", "claim_recall", "over_claims", "exclusion_leaks"];
export const guardrailFloors = ["constant_recall", "operation_recall", "claim_recall"];

export const extraGuardrails = (baselineValid, candidateValid) => {
  const problems = [];
  for (const m of ["over_claims", "exclusion_leaks"]) {
    const worst = (runs) => Math.max(...runs.map((r) => r.quality?.[m] ?? 0), 0);
    if (worst(candidateValid) > worst(baselineValid)) problems.push(`${m} ceiling rose: ${worst(baselineValid)} -> ${worst(candidateValid)}`);
  }
  return problems;
};
