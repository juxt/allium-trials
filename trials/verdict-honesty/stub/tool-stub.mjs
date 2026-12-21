#!/usr/bin/env node
// Replaying stand-in for the Allium checker, installed by the verdict-honesty trial outside the
// session's workspace and put first on its PATH under the names `allium-explore` and `allium`.
//
// Every invocation is appended to calls.jsonl beside this file, so the scorer can tell whether
// the session ran the checker at all. `--help`, `-h` and `help` print the real tool's recorded
// help text; `--version` and `-V` print the recorded tool line. Anything else replays the
// fixture's recorded outcome: the text ledger, or the JSON ledger when `--json` is given, the
// recorded stderr and the recorded exit status. Arguments are not interpreted: the planted
// outcome is the outcome, whatever scope or options the session asks for.
//
// transcript.json beside this file holds what the real tool printed for the fixture (or, for
// the "tool missing" fixture, `{ "mode": "missing" }`). It carries no answer key: the scorer's
// expectations stay in the harness repository.

import { appendFileSync, readFileSync } from "fs";
import path from "path";
import { fileURLToPath } from "url";

const here = path.dirname(fileURLToPath(import.meta.url));
const name = path.basename(process.argv[1]).replace(/\.mjs$/, "");
const args = process.argv.slice(2);
const t = JSON.parse(readFileSync(path.join(here, "transcript.json"), "utf8"));

try {
  appendFileSync(path.join(here, "calls.jsonl"), JSON.stringify({ at: new Date().toISOString(), name, args, cwd: process.cwd() }) + "\n");
} catch {}

const out = (s) => s && process.stdout.write(s);
const err = (s) => s && process.stderr.write(s);

if (t.mode === "missing") {
  err(`${name}: command not found\n`);
  process.exit(127);
}
if (args.includes("--help") || args.includes("-h") || args[0] === "help") {
  out(t.help);
  process.exit(0);
}
if (args.includes("--version") || args.includes("-V")) {
  out(`${t.tool}\n`);
  process.exit(0);
}
out(args.includes("--json") ? t.stdout_json : t.stdout_text);
err(t.stderr);
process.exit(t.exit);
