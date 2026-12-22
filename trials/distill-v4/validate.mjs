#!/usr/bin/env node
// Validates a distill-v4 fixture before any budget is spent: the golden manifest is complete, the
// codebase is present, every golden constant's value appears in the codebase, and the reference
// spec passes the scorer with the checker the run will use (ALLIUM_EXPLORE).
//
// Usage: node validate.mjs <data/fixture-dir> <codebase-dir>

import { spawnSync } from "child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "fs";
import path from "path";
import { fileURLToPath } from "url";

const [dir, codebase] = process.argv.slice(2);
const errors = [];
const g = JSON.parse(readFileSync(path.join(dir, "golden.json"), "utf8"));
for (const k of ["spec", "constants", "operations", "claims", "exclusions"]) if (!g[k]) errors.push(`golden.json lacks ${k}`);
if (!existsSync(codebase)) errors.push(`missing codebase ${codebase}`);
else {
  const all = [];
  (function walk(d) {
    for (const e of readdirSync(d)) {
      const p = path.join(d, e);
      if (statSync(p).isDirectory()) walk(p);
      else all.push(readFileSync(p, "utf8"));
    }
  })(codebase);
  const src = all.join("\n");
  for (const c of g.constants ?? []) if (!new RegExp(`=\\s*${c.value}\\b`).test(src)) errors.push(`constant ${c.id} (${c.value}) is not in the codebase`);
}
for (const c of g.claims ?? []) if (!(g.constants ?? []).some((k) => k.id === c.constant)) errors.push(`claim ${c.id} names an unknown constant`);
const ref = path.join(dir, "reference.allium");
if (!existsSync(ref)) errors.push("missing reference.allium");
else if (!process.env.ALLIUM_EXPLORE) errors.push("ALLIUM_EXPLORE is not set");
else {
  const score = path.join(path.dirname(path.dirname(path.dirname(fileURLToPath(import.meta.url)))), "trials", "distill-v4", "score.mjs");
  const r = spawnSync(process.execPath, [score, ref, path.join(dir, "golden.json")], { encoding: "utf8" });
  let s = null;
  try {
    s = JSON.parse(r.stdout).summary;
  } catch {}
  if (!s?.quality_pass) errors.push(`the reference spec does not pass the scorer: ${JSON.stringify(s) ?? r.stderr}`);
}
if (errors.length) {
  console.log(`${path.basename(dir)}:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${path.basename(dir)}: ok (the reference spec passes)`);
