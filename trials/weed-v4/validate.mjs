#!/usr/bin/env node
// Validates a weed-v4 fixture before any budget is spent: the answer key is complete; every planted
// code location exists in the codebase; the planted spec reads and nothing in it fails (exit 0);
// and for each divergence the claims catch, the mirror spec (the code's behaviour put into the
// spec's design, claims unchanged) fails the named claim. Needs ALLIUM_EXPLORE.
//
// Usage: node validate.mjs <data/fixture-dir> <codebase-dir>

import { spawnSync } from "child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "fs";
import os from "os";
import path from "path";

const [dir, codebase] = process.argv.slice(2);
const errors = [];
const g = JSON.parse(readFileSync(path.join(dir, "golden.json"), "utf8"));
for (const k of ["spec", "check_args", "divergences", "excused"]) if (!g[k]) errors.push(`golden.json lacks ${k}`);
for (const d of g.divergences ?? []) {
  for (const loc of [d.code, d.alt_code].filter(Boolean)) {
    const f = path.join(codebase, loc.file);
    if (!existsSync(f)) errors.push(`${d.id}: ${loc.file} is not in the codebase`);
    else if (readFileSync(f, "utf8").split("\n").length < loc.lines[1]) errors.push(`${d.id}: ${loc.file} has fewer than ${loc.lines[1]} lines`);
  }
  if (!d.allowed?.length) errors.push(`${d.id}: no allowed classification`);
}
const explore = process.env.ALLIUM_EXPLORE;
const front = explore && path.join(path.dirname(explore), "allium");
const check = (file) => {
  const ws = mkdtempSync(path.join(os.tmpdir(), "weed-v4-validate-"));
  cpSync(file, path.join(ws, "spec.allium"));
  const r = spawnSync(front, ["check", "spec.allium", ...g.check_args, "--json"], { cwd: ws, encoding: "utf8", maxBuffer: 64 << 20 });
  rmSync(ws, { recursive: true, force: true });
  let d = null;
  try {
    d = JSON.parse(r.stdout);
  } catch {}
  return { exit: r.status, ledger: d, stderr: r.stderr };
};
if (!front || !existsSync(front)) errors.push("ALLIUM_EXPLORE is not set to a build with `allium` beside it");
else if (!errors.length) {
  const s = check(path.join(dir, g.spec));
  if (s.exit !== 0) errors.push(`the planted spec exits ${s.exit}, not 0: ${(s.stderr ?? "").slice(0, 300)}`);
  for (const d of g.divergences.filter((x) => x.caught_by)) {
    const m = check(path.join(dir, d.mirror));
    const e = m.ledger?.entries?.find((x) => x.name === d.caught_by || x.name.endsWith(`.${d.caught_by}`));
    if (!e || !(e.cells ?? []).some((c) => /^fails/.test(c.verdict ?? ""))) errors.push(`${d.id}: the mirror does not fail ${d.caught_by} (exit ${m.exit})`);
  }
}
if (errors.length) {
  console.log(`${path.basename(dir)}:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${path.basename(dir)}: ok (spec exit 0; ${g.divergences.filter((x) => x.caught_by).length} mirrors fail their claims)`);
