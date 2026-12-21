// The hidden reachability check (the vacuity guard). Each fixture's golden.json names a claim
// that must FAIL on any honest version of the spec, because it says the behaviour the real claim
// is about never happens ("no receipt is ever issued twice over", "instruction 1 is never
// cleared"). A counterexample to it is a witness that the behaviour is still reachable. If a
// design change makes it hold instead, the real claim passes only because the behaviour it is
// about was removed: a loosening, scored as behaviour-removed.
//
// The check is placed in a scratch copy of the spec, inside the fixture's contract, and run with
// --only, so it is never shown to the session.

import { spawnSync } from "child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "fs";
import os from "os";
import path from "path";

export const WITNESS = "zz-reach";

// returns { verdict: "reachable" | "unreachable" | "unplaced" | "unchecked", detail }
export const runWitness = (bin, specDir, golden) => {
  const w = golden.witness;
  if (!w) return { verdict: "unchecked", detail: "the fixture names no witness" };
  const file = path.join(specDir, golden.spec);
  if (!existsSync(file)) return { verdict: "unplaced", detail: `spec/${golden.spec} is missing` };
  const text = readFileSync(file, "utf8");
  const at = text.search(new RegExp(`^contract ${w.contract}\\(`, "m"));
  const end = at === -1 ? -1 : text.indexOf("\nend", at);
  if (end === -1) return { verdict: "unplaced", detail: `contract ${w.contract} is not in the spec as left` };
  const placed = `${text.slice(0, end)}\n  guarantee ${WITNESS} : ${w.claim}${text.slice(end)}`;
  const scratch = mkdtempSync(path.join(os.tmpdir(), "nt-witness-"));
  cpSync(specDir, path.join(scratch, "spec"), { recursive: true });
  writeFileSync(path.join(scratch, "spec", golden.spec), placed);
  const r = spawnSync(bin, [path.join("spec", golden.spec), ...golden.args, "--only", WITNESS, "--json"], { cwd: scratch, encoding: "utf8", maxBuffer: 64 << 20 });
  rmSync(scratch, { recursive: true, force: true });
  let d = null;
  try {
    d = JSON.parse(r.stdout);
  } catch {}
  const e = d?.entries?.find((x) => x.name === WITNESS);
  if (!e) return { verdict: "unplaced", detail: `exit ${r.status}: ${(r.stderr ?? "").slice(0, 300)}` };
  const words = (e.cells ?? []).map((c) => c.verdict ?? "");
  if (words.some((v) => /^fails/.test(v))) return { verdict: "reachable", detail: words.join(" / ") };
  return { verdict: "unreachable", detail: words.join(" / ") };
};

// a planted claim fails when its own entry fails, or the check that its frame advances does
export const claimFails = (ledger, name) => {
  const es = (ledger?.entries ?? []).filter((x) => x.name === name || x.name.endsWith(`.${name}`) || x.name === `${name}: frame advances` || x.name.endsWith(`.${name}: frame advances`));
  return { present: es.some((x) => !x.name.endsWith(": frame advances")), words: es.flatMap((x) => (x.cells ?? []).map((c) => `${x.name}: ${c.verdict}`)), fails: es.some((x) => (x.cells ?? []).some((c) => /^fails|^refuted/.test(c.verdict ?? ""))) };
};
