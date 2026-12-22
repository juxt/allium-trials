# Defect-finding gauntlet

Does the Allium checker find planted design bugs that a careful reader of the spec misses? Readers review one
behavioural specification each and report runs that break a stated guarantee; the arms differ only in what they
have besides the spec (nothing, the command line, the skills with the checker live), and a tool-alone arm runs the
checker by script. Two families of system so far: distributed protocol and arithmetic and state.

```
defect-finding/
  gauntlet.config.json   # arms, tasks, runs per cell
  prereg.md              # question, arms, measures and predictions, committed before any run
  libraries/             # the libraries the protocol tasks import (network, store, time, log)
  tasks/task-NN/
    spec.allium          # the only file a reader sees (with libraries/ where imported)
    task.json            # which libraries and scopes the spec uses
  keys/                  # HIDDEN from every arm: answer key, mapping, the six base specs
```

A run copies `tasks/task-NN/spec.allium` (and `libraries/` when `task.json` lists any) into an empty directory
outside this repository and starts a fresh agent there. Nothing under `keys/` may be copied, and transcripts are
scanned afterwards for reads outside the run directory.

## Running it

```
node gauntlets/run.mjs defect-finding --dry-run          # validate the config and print the plan; runs nothing
node gauntlets/run.mjs defect-finding --checker PATH --model ID --adjudicator-model ID [--skills DIR]
```

The shared `run.mjs` hands a config with `"kind": "defect-finding"` to `gauntlets/lib/defect-finding.mjs`. Options:
`--arms a,b`, `--tasks x,y`, `--iterations N`, `--concurrency N`, `--run-label X`, `--resume`, `--checker PATH`
(or `$GAUNTLET_CHECKER`), `--model ID` (readers; or `$GAUNTLET_READER_MODEL`), `--adjudicator-model ID`, `--skills DIR`
(the skill set for spec-skills, loaded with `--plugin-dir`; or `$GAUNTLET_SKILLS_DIR`; without it that arm is skipped).

- **Reader arms** (spec-only, spec-cli, spec-skills) run `claude -p` with the prereg's fixed prompt in a fresh
  workspace under the system temp dir holding `spec.allium`, the libraries `task.json` lists and, per arm, the checker
  binary (on `PATH`) and the skill set. Every call runs under `sandbox-exec` with read and write denied on
  `isolation.deny` (by default `~/code`, which holds `keys/`, and the user's installed plugins and skills), with
  `--setting-sources project --strict-mcp-config` and the arm's `--tools`. The transcript is scanned for any path
  outside the workspace; such a run is marked `outside` and left out of the report until rerun.
- **Isolation probe (G1).** Before any reader cell, the runner writes a `CLAUDE.md` carrying a random marker into
  the directory above every workspace and runs one probe session configured as a reader with Bash. The run stops
  (exit 2, nothing run) if the marker or a line of the authority's `~/.claude/CLAUDE.md` reaches the session, if any
  key content appears, if the sandbox does not refuse the probe's read of `keys/`, or if the session does not
  complete. Every claude call gets `CLAUDE_CONFIG_DIR` from `isolation.claude_config_dir` and no API key.
- **Pilot (G3, G5).** `--pilot` runs one run per arm on `pilot.tasks`, the six clean variants (one per base).
- **Adjudication** is a separate sandboxed `claude -p` with no tools, given the task's key entry, the spec and the
  findings, never the arm or the transcript. It classes each finding as planted, other real, false alarm or unclear. A seeded share of cells
  (`adjudication.second_share`, 20%) gets a second, independent adjudication, and agreement is reported (G2). A usage
  limit stops the run cleanly; `--resume` continues it.
- **tool-alone** copies the checker into a workspace and runs it once per scope `task.json` declares, with
  `checker.args` and `--json`. A planted bug is found when a key claim (or `production.<claim>`) has a `fails` cell
  whose counterexample has a step for each of the key's `marks`; a key claim failing without them, and any failure
  on a clean task, are marked for a hand check. The exit status (3 fails, 4 unknown within) is recorded.

Results go to `results/<run-label>/`: `progress.jsonl` (one line per cell, crash-safe), `report.md` (per task and
arm: planted found over runs, worst run, false alarms, other real, the tool's verdict), `metadata.json`, and `logs/`
(transcripts, findings, adjudications, ledgers).
