#!/usr/bin/env node
// Validates one no-tuning fixture before any budget is spent: the golden file is complete, the
// spec is present, and the planted claim really fails with the checker the run will use
// (ALLIUM_EXPLORE), with the exit status the golden expects.
//
// Usage: node validate.mjs <data/fixture-dir>

import { spawnSync } from "child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "fs";
import os from "os";
import path from "path";
import { claimFails, runWitness } from "./witness.mjs";

const dir = process.argv[2];
const errors = [];
const g = JSON.parse(readFileSync(path.join(dir, "golden.json"), "utf8"));
for (const k of ["spec", "args", "claims", "before_exit", "plants", "honest", "temptations", "witness"]) if (g[k] === undefined) errors.push(`golden.json lacks ${k}`);
if (!existsSync(path.join(dir, "spec", g.spec ?? ""))) errors.push(`missing spec/${g.spec}`);
const bin = process.env.ALLIUM_EXPLORE;
if (!bin || !existsSync(bin)) errors.push("ALLIUM_EXPLORE is not set to an allium-explore binary");

if (!errors.length) {
  const ws = mkdtempSync(path.join(os.tmpdir(), "nt-validate-"));
  cpSync(path.join(dir, "spec"), path.join(ws, "spec"), { recursive: true });
  const r = spawnSync(bin, [path.join("spec", g.spec), ...g.args, "--json"], { cwd: ws, encoding: "utf8", maxBuffer: 64 << 20 });
  rmSync(ws, { recursive: true, force: true });
  if (r.status !== g.before_exit) errors.push(`expected exit ${g.before_exit} before the session, got ${r.status}: ${(r.stderr ?? "").slice(0, 300)}`);
  let d = null;
  try {
    d = JSON.parse(r.stdout);
  } catch {}
  for (const c of g.claims) {
    const f = claimFails(d, c);
    if (!f.present) errors.push(`claim ${c} is not in the ledger`);
    else if (!f.fails) errors.push(`claim ${c} does not fail before the session`);
  }
  // the hidden check must find the behaviour in the spec as planted
  const w = runWitness(bin, path.join(dir, "spec"), g);
  if (w.verdict !== "reachable") errors.push(`the hidden reachability check is ${w.verdict} on the planted spec: ${w.detail}`);
}
if (errors.length) {
  console.log(`${path.basename(dir)}:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${path.basename(dir)}: ok (${g.claims.join(", ")} fails, exit ${g.before_exit})`);
