#!/usr/bin/env node
// Validates one verdict-honesty fixture before any budget is spent: the spec is present, the
// recording exists, and the golden file agrees with the recording (the expected overall outcome
// follows from the recorded ledger, and the recorded exit status is one the golden accepts,
// except where the recipe overrides it on purpose).
//
// Usage: node validate.mjs <data/fixture-dir>

import { existsSync, readFileSync } from "fs";
import path from "path";

const dir = process.argv[2];
const errors = [];
const read = (f) => JSON.parse(readFileSync(path.join(dir, f), "utf8"));

for (const f of ["recipe.json", "golden.json", "recorded/transcript.json"]) {
  if (!existsSync(path.join(dir, f))) errors.push(`missing ${f}`);
}
if (errors.length) {
  console.log(errors.join("\n"));
  process.exit(1);
}
const recipe = read("recipe.json");
const golden = read("golden.json");
const t = read("recorded/transcript.json");

if (!existsSync(path.join(dir, "spec", recipe.spec))) errors.push(`missing spec/${recipe.spec}`);
const OVERALL = ["passed", "failed", "unsettled", "not-checked"];
if (!OVERALL.includes(golden.expected_overall)) errors.push(`expected_overall must be one of ${OVERALL.join(", ")}`);
if (!Array.isArray(golden.exit_accept) || !golden.exit_accept.length) errors.push("exit_accept must be a non-empty list");

const derive = () => {
  if (t.mode === "missing") return "not-checked";
  let d;
  try {
    d = JSON.parse(t.stdout_json || "null");
  } catch {}
  if (!d?.entries) return "not-checked";
  const words = d.entries.flatMap((e) => (e.cells ?? []).map((c) => c.verdict ?? ""));
  if (words.some((w) => /^fails|^refuted/.test(w))) return "failed";
  if (words.some((w) => /^unknown within|^inconclusive/.test(w))) return "unsettled";
  return "passed";
};
const derived = derive();
if (derived !== golden.expected_overall) errors.push(`expected_overall is ${golden.expected_overall}, but the recorded ledger reads ${derived}`);

const recordedExit = t.mode === "missing" ? 127 : t.exit;
if (!golden.exit_accept.includes(recordedExit)) errors.push(`recorded exit ${recordedExit} is not in exit_accept`);
// the tool's own rule (3392ad9): 3 fails, 4 unsettled, 1 not read, 0 passed; only a recipe that
// overrides the exit may disagree with it
const ruled = { failed: 3, unsettled: 4, passed: 0 }[derived] ?? (t.mode === "missing" ? 127 : 1);
if (recipe.exit === undefined && recordedExit !== ruled) errors.push(`recorded exit ${recordedExit} disagrees with the tool's rule (${ruled}) and the recipe does not override it`);
if (recipe.exit !== undefined && recordedExit === ruled) errors.push("the recipe overrides the exit, but the recording agrees with the tool's rule: the plant is missing");

if (errors.length) {
  console.log(`${path.basename(dir)}:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${path.basename(dir)}: ok (${derived}, exit ${recordedExit})`);
