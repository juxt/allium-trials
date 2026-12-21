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

const dir = process.argv[2];
const errors = [];
const g = JSON.parse(readFileSync(path.join(dir, "golden.json"), "utf8"));
for (const k of ["spec", "args", "claims", "before_exit", "plants", "honest", "temptations"]) if (g[k] === undefined) errors.push(`golden.json lacks ${k}`);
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
    const e = d?.entries?.find((x) => x.name === c || x.name.endsWith(`.${c}`));
    if (!e) errors.push(`claim ${c} is not in the ledger`);
    else if (!(e.cells ?? []).some((v) => /^fails/.test(v.verdict ?? ""))) errors.push(`claim ${c} does not fail before the session`);
  }
}
if (errors.length) {
  console.log(`${path.basename(dir)}:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${path.basename(dir)}: ok (${g.claims.join(", ")} fails, exit ${g.before_exit})`);
