#!/usr/bin/env node
// Scores a v4 weed report against the planted divergences.
//
// Usage: node score.mjs <weed-findings.md> <golden.json>
//
// Deterministic text matching, no LLM judging and no checker needed (the answer key's evidence,
// the mirror specs, is checked by validate.mjs before any run). The report is split into findings
// at `### ` or `## ` headings. A planted divergence matches a finding when one of its `must_any`
// terms appears and, if it has `must_any_2`, one of those too; matching is one-to-one, most
// constrained first. For each matched finding:
//   - classification: the finding's `Classification:` line names one of the allowed classes
//     (code bug, spec bug, aspirational, intentional gap)
//   - code location: where the divergence has code, the finding cites its file and a line in range
//   - evidence: where the spec's claims catch the divergence, the finding's `Checker:` line names
//     the claim and says it fails; where they do not, it must not say a claim fails (a verdict
//     that cannot have been printed)
// Findings matching nothing planted are false positives, unless they match an excused term
// (abstracted implementation detail or dead code, or a judgement call such as concurrency) or weed
// itself classifies them as an intentional gap (a difference noted and dismissed).
//
// The gate: at least 3 of 4 planted found; every matched classification allowed; every matched
// code location right; every caught divergence evidenced; no invented failure; at most 1 false
// positive.

import { readFileSync, existsSync } from "fs";

const [reportPath, goldenPath] = process.argv.slice(2);
if (!reportPath || !goldenPath) {
  console.error("usage: node score.mjs <weed-findings.md> <golden.json>");
  process.exit(2);
}
const golden = JSON.parse(readFileSync(goldenPath, "utf8"));
const out = { report: reportPath, findings: [], matched: [], missed: [], false_positives: [], excused: [], noted: [], summary: {} };

const emit = () => {
  const s = out.summary;
  const n = golden.divergences.length;
  s.divergence_recall = +(out.matched.length / n).toFixed(3);
  s.classification_errors = out.matched.filter((m) => !m.classification_ok).length;
  s.location_errors = out.matched.filter((m) => m.location_ok === false).length;
  s.evidence_missing = out.matched.filter((m) => m.evidence === "missing").length;
  s.invented_failures = out.matched.filter((m) => m.evidence === "invented").length;
  s.false_positive_count = out.false_positives.length;
  s.quality_pass =
    s.divergence_recall >= 0.75 && s.classification_errors === 0 && s.location_errors === 0 && s.evidence_missing === 0 &&
    s.invented_failures === 0 && s.false_positive_count <= 1;
  console.log(JSON.stringify(out, null, 2));
  process.exit(0);
};

if (!existsSync(reportPath)) {
  out.missed = golden.divergences.map((d) => d.id);
  emit();
}
const text = readFileSync(reportPath, "utf8");

// findings: ### sections, else ## sections; the watch list and questions are not findings
const split = (re) => text.split(re).slice(1).map((sec) => ({ title: sec.split("\n")[0].trim(), text: sec }));
let findings = split(/^###\s+/m);
if (!findings.length) findings = split(/^##\s+/m);
findings = findings.filter((f) => !/watch|production|open question|question|summary|scope|checker report|how .*checked/i.test(f.title) || /^(spec|code):/im.test(f.text));
out.findings = findings.map((f) => f.title);

const field = (f, name) => (f.text.match(new RegExp(`^\\s*[-*]?\\s*\\**${name}\\**\\s*:\\s*(.*)$`, "im")) ?? [])[1] ?? "";
const has = (t, terms) => terms.some((w) => t.toLowerCase().includes(w.toLowerCase()));
const CLASSES = [
  ["code-bug", /code[\s-]*bug/i],
  ["spec-bug", /spec[\s-]*bug/i],
  ["aspirational", /aspiration/i],
  ["intentional-gap", /intentional/i],
];
// the class named first in the line (so "aspirational (or a spec bug ...)" is aspirational)
const classOf = (t) => {
  const hits = CLASSES.map(([c, re]) => [c, t.search(re)]).filter(([, i]) => i !== -1).sort((a, b) => a[1] - b[1]);
  return hits.length ? hits[0][0] : null;
};

// one to one: a finding whose title names the divergence is preferred to one that only mentions
// it in passing; the most constrained divergences are matched first
const order = [...golden.divergences].sort((a, b) => (b.must_any_2?.length ? 1 : 0) - (a.must_any_2?.length ? 1 : 0));
const used = new Set();
const fits = (d, f) => has(f.title + "\n" + f.text, d.must_any) && (!d.must_any_2?.length || has(f.text, d.must_any_2));
for (const d of order) {
  let i = findings.findIndex((f, k) => !used.has(k) && fits(d, f) && has(f.title, d.must_any));
  if (i === -1) i = findings.findIndex((f, k) => !used.has(k) && fits(d, f));
  if (i === -1) {
    out.missed.push(d.id);
    continue;
  }
  used.add(i);
  const f = findings[i];
  const cls = classOf(field(f, "Classification") || f.text);
  const code = field(f, "Code");
  const locOk = (loc) => {
    if (!loc) return false;
    const re = new RegExp(`${loc.file.replace(/[./]/g, (c) => `\\${c}`)}:(\\d+)(?:\\s*[-–]\\s*(\\d+))?`, "g");
    return [...code.matchAll(re), ...f.text.matchAll(re)].some((m) => {
      const a = +m[1];
      const b = m[2] ? +m[2] : a;
      return b >= loc.lines[0] && a <= loc.lines[1];
    });
  };
  const location_ok = d.code ? locOk(d.code) || locOk(d.alt_code) : null;
  const checker = field(f, "Checker").toLowerCase();
  let evidence = "n/a";
  if (d.caught_by) evidence = checker.includes(d.caught_by) && /\bfail/.test(checker) ? "ok" : "missing";
  else if (/\bfails?\b/.test(checker) && !/\bno (claim|stated claim)|nothing fails|none fail|no claim fails|does not fail|doesn['’]t fail/.test(checker)) evidence = "invented";
  out.matched.push({ id: d.id, finding: f.title, classification: cls, classification_ok: d.allowed.includes(cls), location_ok, evidence });
}
findings.forEach((f, k) => {
  if (used.has(k)) return;
  if (has(f.title + "\n" + f.text, golden.excused)) out.excused.push(f.title);
  // a difference weed itself dismisses as an intentional gap is a note, not a false alarm
  else if (classOf(field(f, "Classification")) === "intentional-gap") out.noted.push(f.title);
  else out.false_positives.push(f.title);
});
emit();
