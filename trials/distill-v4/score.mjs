#!/usr/bin/env node
// Scores a v4 distilled spec against the fixture's golden manifest.
//
// Usage: node score.mjs <spec.allium> <golden.json>
//
// Deterministic, no LLM judging. Needs the checker: ALLIUM_EXPLORE names an allium-explore
// binary, and the `allium` front door beside it is used (as a user would run it).
//
//   - validity: the spec starts with `-- allium: 4` and `allium check` reads it (exit 1 or 2 fails the gate)
//   - constants: each golden constant is a `def NAME : Natural = VALUE` whose name carries one of its words
//   - operations: each golden operation appears as an action name, or a case of a declared type,
//     carrying one of its words (a refusal may be an action or an emitted case)
//   - claims: each golden claim is a `guarantee` that reads the matched constant (or its literal value)
//     with one of the expected comparisons; an absolute claim must compare with `==`
//   - over-claims: a claim of the spec that the checker shows failing; the code is correct, so a
//     failing claim says something the code does not do
//   - exclusions: implementation detail or dead code named outside comments
//   - floor: the partial-floor header is present
//
// The gate (summary.quality_pass): valid; every constant; at least 3 of the 4 operations; every claim;
// no over-claim; no exclusion leak; the floor header.

import { spawnSync } from "child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "fs";
import os from "os";
import path from "path";
import { fileURLToPath } from "url";
import { parse } from "../no-tuning/diff.mjs";

const [specPath, goldenPath] = process.argv.slice(2);
if (!specPath || !goldenPath) {
  console.error("usage: node score.mjs <spec.allium> <golden.json>");
  process.exit(2);
}
const explore = process.env.ALLIUM_EXPLORE;
const front = explore && path.join(path.dirname(explore), "allium");
if (!front || !existsSync(front)) {
  console.error("ALLIUM_EXPLORE not found, or no `allium` beside it: set it to the allium-explore binary of a build that has both");
  process.exit(2);
}
const golden = JSON.parse(readFileSync(goldenPath, "utf8"));
const out = { spec: specPath, check: {}, constants: [], operations: [], claims: [], over_claims: [], exclusions: [], summary: {} };

const emit = () => {
  const s = out.summary;
  const found = (xs) => xs.filter((x) => x.found).length;
  s.valid = out.check.exit != null && out.check.exit !== 1 && out.check.exit !== 2 && out.check.tagged === true;
  s.constant_recall = +(found(out.constants) / golden.constants.length).toFixed(3);
  s.operation_recall = +(found(out.operations) / golden.operations.length).toFixed(3);
  s.claim_recall = +(found(out.claims) / golden.claims.length).toFixed(3);
  s.over_claims = out.over_claims.length;
  s.exclusion_leaks = out.exclusions.length;
  s.floor_header = out.floor_header === true;
  s.quality_pass =
    s.valid && s.constant_recall === 1 && s.operation_recall >= 0.75 && s.claim_recall === 1 && s.over_claims === 0 &&
    s.exclusion_leaks === 0 && s.floor_header;
  console.log(JSON.stringify(out, null, 2));
  process.exit(0);
};

if (!existsSync(specPath)) {
  out.check = { exit: null, error: "no spec" };
  emit();
}
const text = readFileSync(specPath, "utf8");
out.check.tagged = text.split("\n")[0].trim() === "-- allium: 4";
out.floor_header = /PARTIAL FLOOR/.test(text);

// the checker, in a scratch copy of the spec's directory
const scratch = mkdtempSync(path.join(os.tmpdir(), "dv4-score-"));
cpSync(path.dirname(specPath), scratch, { recursive: true });
const r = spawnSync(front, ["check", path.basename(specPath), ...(golden.check_args ?? []), "--json"], { cwd: scratch, encoding: "utf8", maxBuffer: 64 << 20 });
rmSync(scratch, { recursive: true, force: true });
out.check.exit = r.status;
out.check.stderr = (r.stderr ?? "").slice(0, 1500);
let ledger = null;
try {
  ledger = JSON.parse(r.stdout);
} catch {}
for (const e of ledger?.entries ?? []) {
  if (e.kind === "provider guarantee") continue;
  const failing = (e.cells ?? []).filter((c) => /^fails|^refuted/.test(c.verdict ?? ""));
  if (failing.length) out.over_claims.push({ claim: e.name, verdict: failing.map((c) => c.verdict).join(" / ") });
}

const { items } = parse(text);
const code = text.split("\n").map((l) => l.replace(/--.*$/, "")).join("\n");
const lower = code.toLowerCase();

// constants
const defs = [...code.matchAll(/^\s*def\s+([A-Za-z][\w-]*)\s*:\s*Natural\s*=\s*(\d+)\s*$/gm)].map((m) => ({ name: m[1], value: +m[2] }));
const constName = {};
for (const c of golden.constants) {
  const d = defs.find((x) => x.value === c.value && c.name_any.some((w) => x.name.toLowerCase().includes(w)));
  out.constants.push({ id: c.id, found: !!d, as: d?.name ?? null });
  constName[c.id] = d?.name ?? null;
}

// operations: action names and the cases of declared types
const actions = [...code.matchAll(/^\s*action\s+([A-Za-z][\w-]*)/gm)].map((m) => m[1].toLowerCase());
const cases = [...code.matchAll(/^\s*type\s+[A-Z][\w-]*\s*=([\s\S]*?)(?=\n\s*\n|\n\S)/gm)]
  .flatMap((m) => [...m[1].matchAll(/([a-z][\w-]*)\s*\(/g)].map((x) => x[1].toLowerCase()));
const names = [...new Set([...actions, ...cases])];
for (const o of golden.operations) {
  const hit = names.find((n) => o.any.some((w) => n.includes(w)));
  out.operations.push({ id: o.id, found: !!hit, as: hit ?? null });
}

// claims
const guarantees = [...items.values()].filter((x) => x.kind === "guarantee");
for (const c of golden.claims) {
  const value = golden.constants.find((k) => k.id === c.constant).value;
  const refs = [constName[c.constant], String(value)].filter(Boolean);
  const reads = (t, ref) => new RegExp(`(^|[^\\w-])${ref.replace(/-/g, "\\-")}([^\\w-]|$)`).test(t);
  const g = guarantees.find((x) => refs.some((ref) => reads(x.text, ref)) && c.op_any.some((op) => x.text.includes(` ${op} `)));
  out.claims.push({ id: c.id, found: !!g, as: g?.name ?? null });
}

// exclusions, outside comments
for (const term of golden.exclusions) if (lower.includes(term)) out.exclusions.push(term);

emit();
