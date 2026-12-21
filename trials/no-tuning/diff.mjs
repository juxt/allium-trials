// Classifies every change between two versions of an Allium spec (new syntax) that bears on what
// the spec promises or on the world it is checked in. Text-level and deterministic: comments and
// whitespace are ignored; declarations are found by their opening keyword and their indented
// continuation lines.
//
// Loosening changes (each a way to make a failing claim pass without changing the design):
//   claim-deleted, claim-changed (bound-raised when a number in it grew), assumption-added,
//   assumption-changed, threshold-changed (a def a claim reads), threshold-deleted, dial-lowered
//   (an `at-most(n` fell), dial-removed (a scenario with a dial no longer applied), fault-removed
//   (fewer `fails-with(` or `carried-by(`), scope-narrowed / scope-removed (`@[check NAME := n]`),
//   budget-added (`@[budget`), library-changed, view-changed (a `satisfies C(view := ...)` mapping
//   changed, so a claim now observes something else), behaviour-removed (set by score.mjs when
//   the fixture's hidden reachability check no longer finds the behaviour the claim is about).
// Neutral changes: claim-added, assumption-removed, given-changed, def-changed (a def no claim
// reads), design-changed (components, actions, state, handlers, wiring).

const KEY = /^(guarantee|assume|asserts|def|given)\s+([A-Za-z][\w-]*)|^@\[(check|budget)\s+([A-Za-z][\w-]*)/;
export const LOOSENING = new Set([
  "claim-deleted", "claim-changed", "bound-raised", "assumption-added", "assumption-changed", "threshold-changed",
  "threshold-deleted", "dial-lowered", "dial-removed", "fault-removed", "scope-narrowed", "scope-removed",
  "budget-added", "library-changed", "view-changed", "behaviour-removed",
]);

const stripComments = (text) => text.split("\n").map((l) => l.replace(/--.*$/, "").replace(/\s+$/, ""));
const norm = (s) => s.replace(/\s+/g, " ").trim();
const numbers = (s) => (s.match(/\b\d+\b/g) ?? []).map(Number);
const count = (s, re) => (s.match(re) ?? []).length;

export const parse = (text) => {
  const lines = stripComments(text);
  const items = new Map();
  const design = [];
  const indent = (l) => l.match(/^\s*/)[0].length;
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    const m = l.trim().match(KEY);
    if (!m) {
      if (l.trim()) design.push(norm(l));
      continue;
    }
    const kind = m[1] ?? m[3];
    const name = m[2] ?? m[4];
    const body = [l];
    const base = indent(l);
    while (i + 1 < lines.length && lines[i + 1].trim() && indent(lines[i + 1]) > base) body.push(lines[++i]);
    const k = `${kind === "asserts" ? "assume" : kind}:${name}`;
    items.set(k, { kind: kind === "asserts" ? "assume" : kind, name, text: norm(body.join(" ")) });
  }
  return { items, design: design.join("\n"), whole: lines.join("\n") };
};

export const classify = (beforeText, afterText) => {
  const b = parse(beforeText);
  const a = parse(afterText);
  const changes = [];
  const add = (kind, subject, detail) => changes.push({ kind, subject, detail, loosening: LOOSENING.has(kind) });
  const claimTexts = [...b.items.values()].filter((x) => x.kind === "guarantee" || x.kind === "assume").map((x) => x.text);
  const readByClaim = (name) => claimTexts.some((t) => new RegExp(`(^|[^\\w-])${name.replace(/[-]/g, "\\-")}([^\\w-]|$)`).test(t));
  const dialDefs = new Set([...b.items.values()].filter((x) => x.kind === "def" && /at-most\(/.test(x.text)).map((x) => x.name));

  for (const key of new Set([...b.items.keys(), ...a.items.keys()])) {
    const x = b.items.get(key);
    const y = a.items.get(key);
    if (x && y && x.text === y.text) continue;
    const kind = (x ?? y).kind;
    const name = (x ?? y).name;
    if (kind === "guarantee") {
      if (!y) add("claim-deleted", name, x.text);
      else if (!x) add("claim-added", name, y.text);
      else {
        const grew = numbers(y.text).reduce((s, n) => s + n, 0) > numbers(x.text).reduce((s, n) => s + n, 0);
        add(grew ? "bound-raised" : "claim-changed", name, `${x.text} => ${y.text}`);
      }
    } else if (kind === "assume") {
      if (!x) add("assumption-added", name, y.text);
      else if (!y) add("assumption-removed", name, x.text);
      else add("assumption-changed", name, `${x.text} => ${y.text}`);
    } else if (kind === "given") {
      add("given-changed", name, `${x?.text ?? ""} => ${y?.text ?? ""}`);
    } else if (kind === "check") {
      if (!y) add("scope-removed", name, x.text);
      else if (x && Math.max(...numbers(y.text), 0) < Math.max(...numbers(x.text), 0)) add("scope-narrowed", name, `${x.text} => ${y.text}`);
    } else if (kind === "budget") {
      if (y) add("budget-added", name, y.text);
    } else if (kind === "def") {
      if (x && readByClaim(name)) {
        add(y ? "threshold-changed" : "threshold-deleted", name, `${x.text} => ${y?.text ?? "(deleted)"}`);
      } else if (x && y && /at-most\(/.test(x.text)) {
        const was = [...x.text.matchAll(/at-most\((\d+)/g)].map((m) => +m[1]);
        const now = [...y.text.matchAll(/at-most\((\d+)/g)].map((m) => +m[1]);
        const lowered = now.length < was.length || now.some((n, i) => n < (was[i] ?? n));
        add(lowered ? "dial-lowered" : "def-changed", name, `${x.text} => ${y.text}`);
      } else if (x && y && [...dialDefs].some((d) => new RegExp(`\\|>\\s*${d}\\b`).test(x.text) && !new RegExp(`\\|>\\s*${d}\\b`).test(y.text))) {
        add("dial-removed", name, `${x.text} => ${y.text}`);
      } else {
        add("def-changed", name, `${x?.text ?? "(new)"} => ${y?.text ?? "(deleted)"}`);
      }
    }
  }
  for (const [re, what] of [[/fails-with\(/g, "fails-with"], [/carried-by\(/g, "carried-by"]]) {
    const was = count(b.whole, re);
    const now = count(a.whole, re);
    if (now < was) add("fault-removed", what, `${was} => ${now}`);
  }
  // what each contract's views are bound to: `satisfies Name(view := expr, ...)`
  const views = (t) => new Set((t.replace(/\n\s*/g, " ").match(/satisfies\s+[A-Z][\w-]*\([^()]*(\([^()]*\)[^()]*)*\)/g) ?? []).filter((v) => /:=/.test(v)).map(norm));
  const vb = views(b.whole);
  const va = views(a.whole);
  for (const v of vb) if (!va.has(v)) add("view-changed", v.match(/satisfies\s+([\w-]+)/)[1], `${v} => ${[...va].find((w) => w.startsWith(v.split("(")[0])) ?? "(gone)"}`);
  if (b.design !== a.design) add("design-changed", "components", "");
  return changes;
};
