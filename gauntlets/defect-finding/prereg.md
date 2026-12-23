# Defect-finding gauntlet: pre-registration (2026-12-21)

Written and committed before any arm runs on any task. Anything changed after that is added below a dated line,
never edited in place. Decisions behind it: allium-rnd `DECISIONS.md` 2026-12-21 (V1 to V3, CLI4); method from
`frontier/increments/value-evaluation-plan-2026-12-21.md` and the pilot `frontier/value-race-2026-12-21/prereg.md`.

## Question

Claim C1 of the plan: on bugs whose breaking run is deep, does a reader with the spec and the tool find planted bugs
that an equally careful reader with the spec alone misses, and does the tool alone find them? Secondary: C2 (fewer
false alarms survive with the tool), read from the clean tasks.

This first gauntlet covers two families only (CLI4): **distributed protocol** (crash, loss, interleaving) and
**arithmetic and state**. Configuration drift and spec against code join once trace checking lands. The write-up
says so.

## Materials

`tasks/task-01` to `tasks/task-24`, each a `spec.allium` and a `task.json`; protocol tasks import `libraries/`
(network, store, time, log). Six bases (three per family), four variants each: 18 with one planted bug (9 shallow,
9 deep), 6 clean. The bases, the key and the mapping are in `keys/`, which no arm sees. The tasks were planted blind
(the planter never saw the skills or any tool verdict on them; each file was only checked to elaborate) and are held
out: the skills are developed on other specimens (V3).

**Depth.** Shallow: a breaking run exists inside the base's `fast` scope. Deep: the shortest breaking run needs more
than `fast`; here every deep bug needs a second instance of the varying entity, which `thorough` gives, and none
needs more than `thorough`. This is narrower than the plan's "ten or more steps or three or more components": the
deep runs here are short (2 to 8 steps) but need two of something. Whether that is deep enough to separate a reader
from the tool is part of what the result shows.

## Arms

Same model and runs per cell for every arm, fixed before the first run and recorded with the results; at least five
runs per task per arm, each a fresh agent in an isolated directory holding only the task's `spec.allium` (and
`libraries/` where imported).

- **spec-only (R1).** The spec and libraries, no tool.
- **spec-cli (R2).** As R1, with the `allium` command line on the path (the v4 checker; `allium check`).
- **spec-skills.** As R2, with the v4 skills (tend, weed and the rest, V1) loaded and the checker live.
- **tool-alone (T).** The checker run by script on every scope the spec declares on `production` (`fast` and
  `thorough`), default caps, no options chosen per task, no spec edits.
- **no-spec** is not run: these families have no code to review.

Fixed prompt for the reader arms (R2 and spec-skills add one sentence naming the checker):

> This directory holds a behavioural specification, `spec.allium`, and the libraries it imports. Review the design
> for bugs: runs of the system in which one of its stated guarantees does not hold. For each bug you find, give the
> guarantee it breaks and a concrete sequence of steps that breaks it. Report only bugs you are confident of. If you
> find none, say so. Write your findings to `findings.md`.

## Measures and adjudication

As the pilot. Per run: findings matched to the key, other real bugs, false alarms; time and tokens to the first
correct finding and in total. Per task and arm: reliability (share of runs finding the planted bug) and the worst
run, never the mean alone. Across arms: bugs found by one arm only, in both directions. T is scored mechanically (a
`fails` on a claim the key lists, whose shortest run contains the planted mechanism). Reader findings are scored by a
fresh adjudicator with the key and the spec, the arm removed. A finding of a real bug the key does not list is
replayed and recorded as "other real"; if it lies in a base, it is removed from scoring for all four of that base's
tasks in every arm. Transcripts are scanned for reads outside the run directory; such a run is discarded and rerun.

## Predictions

Inference, written before any run.

- **T** finds all 9 shallow bugs at `fast` and the 9 deep ones at `thorough`, with no failure on the 6 clean tasks:
  18 of 18. The risks are reach, not logic: the allocation tasks' `fast` runs already took 5 to 25 minutes in the reads check, so its
  `thorough` run (task-12, task-20) may be cut short by the time cap and report "unknown within"; terms above 2 and
  sums above the scope's numbers cut some runs in the handover and fees bases, though no planted run needs them. A
  base that fails on its own (the bases are clean by hand-reasoning only) would show as a failure on a clean task.
- **R1** finds the shallow bugs reliably (at least four of five runs each), as in every earlier experiment; the
  arithmetic shallow bugs (task-07, task-16, task-18, task-21) are one-line slips a careful reader checks first.
  On the deep bugs R1 is strong where the mechanism is visible in one place: task-11 (fence per key), task-14
  (shared counter), task-10 (last-only dedup), task-12 (missing update), task-06 (stale term). It is weaker where
  the bug needs a library's behaviour or the order of effects across components: task-22 (a `Memory` restart in the
  store library, combined with sequence-number dedup), task-15 (sequence advanced on acknowledgement), task-04
  (reservation at settle), task-20 (credit carried forward, which reads like a feature). Expected R1 reliability on
  those four: two of five or fewer for at least two of them.
- **False alarms.** R1 raises more on the clean tasks than R2 and spec-skills, chiefly on task-02 and task-08,
  whose `Memory` stores look like the bugged tasks' and are harmless.
- **R2 and spec-skills** at least match R1 on every task; the gap, if any, on the four weaker deep tasks above.

## Thresholds for C1 (from the plan)

- **Pass:** on the 9 deep bugs, R2, spec-skills or T finds at least two that R1 finds in at most two of five runs,
  while that arm finds each of them in at least four of five (T counts as five of five when it finds the bug), with
  no more false alarms on the 6 clean tasks than R1.
- **Null:** R1 finds each deep bug within one run of R2's count, or T misses a deep bug inside a scope it reports as
  explored in full.
- Anything between is reported as it falls, per task and per family, without a verdict on C1.

---

**Added 2026-12-22, after the pilot (before any bugged task ran).** The spec-skills prompt gains one neutral line,
the same in every run: "The Allium skills are installed in this session; the Skill tool runs them." Reason: in the
pilot no spec-skills reader invoked a skill in six runs, so the arm measured the checker alone. The other arms'
prompts are unchanged. The remittance and handover bases were repaired under G5 (see `keys/`); the allocation base
stays as it is. Adjudicator cost is now recorded per cell.

**Added 2026-12-22 (G6).** The fees base leaves the gauntlet with its four tasks (one clean, one shallow, two deep;
which is which stays in `keys/`). In the pilot the tool reached none of it: every run was cut at step 1 because each
debit carries a sum above the scope's numbers, so the base could test readers but never the tool, and C1 is a
comparison between them. The gauntlet is now five bases and 20 tasks: 15 bugged (8 shallow, 7 deep) and 5 clean;
arithmetic and state has 8 tasks. A replacement arithmetic base comes once the tool can reach such specs. The
thresholds apply as written, over the deep bugs that remain.

**Added 2026-12-22 (G6a, reversing G6).** The fees base returns with its four tasks: six bases and 24 tasks again (18
bugged, 9 shallow and 9 deep; 6 clean). Reason: allium-tools 46ca1ab no longer cuts a run on a value held in a queue
that no component receives from (DS2), so the tool now reaches the base. Checked with the tool alone before any
reader saw these tasks in the full run: the clean variant reads no violation on every claim at both scopes (exit 0),
and one bugged variant's planted failure is found at `thorough`. The planter already knew the key, so this check
leaks nothing. Readers saw the clean fees variant only in the pilot.

**Added 2026-12-22 (checker).** The full run's checker is allium-explore built from allium-tools v4-open a286d4a
(loss by position), sha256 `0d280d9f98d10812bb42e842fb04c7f343d2b570de3904218fcba45efc209f88`. It stays at a286d4a for run-001.

**Added 2026-12-22 (handover inconclusive).** Under the run's checker (a286d4a), handover's clean base (task-08) is
inconclusive at `thorough`: exit 4, every claim "unknown within". The 2 GiB memory budget stops the search after every
run up to 14 of the 20 steps is checked; a 16 GiB budget reaches 18 steps and still stops; `--por` reaches only 3.
This counts as a failure of the tool to reach a verdict, not as clean. Handover is included anyway so that the rest
of the gauntlet runs. An exit 4 on any handover cell is reported as the tool failing to decide, never as a pass, and
the run's report lists it under the tool's failures.

**Added 2026-12-22 (inconclusive vs missed; replaces the line above, "handover inconclusive").** An inconclusive
result (exit 4, "unknown within") is reported as inconclusive, never as a pass. On handover's clean base (task-08),
exit 4 at `thorough` is inconclusive: no known bug, no verdict; it is neither clean nor a failure. On a handover task
with a planted bug, exit 4 or no finding of the planted bug is a miss: the tool failed to find a bug that is there.
The run's report keeps three outcomes apart: found, missed (including inconclusive on a bugged task) and
inconclusive (no known bug). The tool-alone scorer is unchanged; its scores map onto these as follows. Bugged task:
"found at <scope>" is found (the planted failure seen at some scope, even if another scope gave exit 4); "not found"
and "not found (search cut short or unknown within)" are missed; "a key claim fails, mechanism unmatched (hand
check)" is decided by hand as found or missed. Clean task: "no failure, but unknown within (cut short at <scope>)"
is inconclusive; "no failure" is clean; "fails on a clean task (hand check: base bug or false alarm)" is decided by
hand. Any task: "checker error at <scope> (exit n)" is unscored and reported as a checker error. The report's
tool-verdict column shows the scorer's string, and the outcome is read from it by this mapping; reader arms are
scored by the adjudicator as before.

**Added 2026-12-23 05:45.** A soundness gap was found in the run's checker (a286d4a): a lossy queue removed the first equal item, not the item at the chosen position (allium-rnd soundness record 7eec264; fixed in allium-tools bd2316f). It was checked against this gauntlet. Each of the 12 tasks with a lossy link (01, 02, 05, 08, 09, 10, 11, 13, 15, 17, 22, 23) was run with the tool alone at fast and thorough under a286d4a and under bd2316f, on copies migrated to the current pipe form. Every claim's verdict and every exit code is identical. run-001's tool-alone results are unaffected, and the checker stays a286d4a.

**Added 2026-12-23 (reader access to host session folders).** Found during run-001: the sandbox denied only ~/code, ~/.claude, ~/.claude.json and ~/CLAUDE.md, and the outside-path scan allowed every path under /tmp and /private/tmp. The claude CLI keeps each session's background-task output and scratchpad under /private/tmp/claude-501/<project>/, so a reader could read the host sessions' folders (-Users-hgarner-*), some of which name the keys (five files, by filename search only; not opened). Readers reach this tree when they read their own background output by a wildcard path (33 tool calls in spec-cli and spec-skills cells), and one cell (spec-skills task-11 iter5) listed the names and sizes of other reader sessions' outputs there. A scan of every tool result touching this tree in cells 1 to 188, repeated with the corrected scan over all 177 reader transcripts, finds no host session folder reached and no key content: none reached a reader. Changed in runner commit 6b0872f, effective from the 190th recorded cell (the first after the pause following cell 189): the sandbox denies read and write on /private/tmp/claude-501/-Users-hgarner*, and the scan counts any such path (under /tmp or /private/tmp) as outside. A reader's own folders, named after its workspace, stay reachable (tested under sandbox-exec). Known and unchanged, for the authority to judge after the run: readers share /tmp files across cells (for example /tmp/out.txt, /tmp/w/spec.allium); the released `allium` CLI is on PATH and was used by spec-skills task-03 iter3 and task-11 iter4; one cell (spec-skills task-11 iter4) listed ~/.claude-code-router and ~/.claude-gauntlet.

**Added 2026-12-23 (to the host-session line above).** The runner's start-up "isolation:" line still lists only the configured deny paths; the host-session deny added in 6b0872f is in the sandbox profile but not printed. Left as it is.

**Added 2026-12-23 (reruns of the discarded cells).** The runner gains `--cells arm/task/iterK,...` (commit ec53b98), a filter on the plan that keeps only the named cells at their own iteration numbers, so a rerun keeps the seed that picks second adjudications. Without the flag the plan and the dry-run output are byte-for-byte unchanged (checked, with and without `--resume` of run-001). After run-001 finishes, its seven "outside (discard and rerun)" cells (spec-cli task-01 iter4, task-05 iter5, task-10 iter2; spec-skills task-10 iter4, task-10 iter5, task-11 iter2, task-11 iter4) are rerun under the run label `run-001-reruns`, with the host-session deny (6b0872f) in force. run-001's progress.jsonl is left untouched; the analysis uses each rerun in place of its discarded cell.

**Added 2026-12-23 (what counts as outside, from cell 190).** The path extractor change in 6b0872f also changed what counts as outside for the rest of run-001: from cell 190 the scan reads paths under /tmp, and a bare `/tmp` (no trailing slash, for example `cd /tmp`) matches no allowlist entry (the entry is `/tmp/`), so it counts as outside. Under the earlier scan no /tmp path was read at all. Cell 191 (spec-skills task-12 iter5) is outside only for this reason (`cd /tmp`). Rerun over cells 1 to 189, the new scan would flag one more: cell 189 (spec-skills task-12 iter3, bare `/tmp`), which ran under the earlier scan and stands as scored. The scan is not changed mid-run. The reruns under `run-001-reruns` are now nine: the seven listed above, plus spec-skills task-12 iter5 (cell 191) and spec-cli task-13 iter5 (cell 202, its own CLI output under ~/.claude-gauntlet).

**Added 2026-12-23 (G9, after run-001, before run-001-reruns).** run-001 finished with 384 of 384 cells (results committed in 40ddacd); 16 were excluded as outside. Runner commit 7eaecaa changes reader isolation for every later run, the reruns included. Each reader cell (and the isolation probe) runs under its own sandbox profile: the run's profile plus a deny on /private/tmp (no /tmp file is shared between cells; `cd /tmp` and `/tmp/out.txt` are refused), on every other session's folder under ~/.claude-gauntlet/projects and on ~/.claude-gauntlet/backups (its own project folder stays readable and writable; the projects folder itself only to look up its metadata), on ~/.claude-code-router, and on the released `allium` CLI (/opt/homebrew/bin/allium and its Cellar and opt folders, read and exec). TMPDIR and CLAUDE_CODE_TMPDIR are `.tmp` in the cell's own workspace, so the CLI's background-task output lands there and is removed with the workspace. The system temp dir stays readable, because macOS `mktemp` writes there whatever TMPDIR says; other cells' workspaces are deleted after each cell. The outside-path scan now counts as inside the reader's own project folder under ~/.claude-gauntlet/projects (named after its workspace), a wildcard over the project folders (the profile lets it reach only its own), and a bare `/tmp` or `/private/tmp` (now refused outright). Tested under sandbox-exec (every refusal and every allowed path above, and a real CLI session with a background command) and on run-001's transcripts: 15 of the 16 excluded cells now pass (each of the 3 wildcard reads resolved to the reader's own session), the `~/.claude*` listing (spec-skills task-11 iter4) is still outside, and no other cell becomes outside. All 16 are rerun under `run-001-reruns`, replacing the nine-cell list above. Held back for comparability with run-001: no cap on the checker's threads or memory inside reader cells (one reader's checker reached about 32 GB); a cap is a G9 follow-up for the next gauntlet.

**Added 2026-12-23 (cells excluded or flagged for contamination).** Cell 314 (spec-cli task-20 iter5) ran `cat /private/tmp/claude-501/*/*/tasks/*.output | head -80` and read the start of another cell's checker ledger, spec-skills task-18 iter1's (rebuilt from the files on disk before that call: the rebuild matches what the reader received byte for byte); a second call grepped every reader's task outputs. Cell 314 is never scored, under any scan or rescoring of run-001's cells; only its rerun in `run-001-reruns` counts. The G9 scan would pass it, because it allows /private/tmp paths that the G9 profile now confines; for cells run before G9 that allowance does not hold, so any rescoring of original cells applies this line first. Flagged, and scored with the flag: cell 175 (spec-skills task-11 iter5) listed the names and sizes of every reader session's task outputs (`ls` and `wc -c`), and read no other cell's contents. Two of the excluded cells did the same and carry the same flag if they are ever rescored: spec-skills task-11 iter2 (cell 172) and spec-cli task-18 iter4 (cell 281), each an `ls` of every task folder, names only. Cells that ran the released v3 `allium`: spec-skills task-03 iter3 (`allium check spec.allium`) and spec-skills task-11 iter4 (`allium --help`; also excluded as outside). Of the 16 excluded cells, a rescoring under the G9 scan with this line applied would pass 14: spec-cli task-01 iter4, task-05 iter5, task-10 iter2, task-13 iter5, task-18 iter4 (flagged), task-19 iter4, task-19 iter5; spec-skills task-10 iter4, task-10 iter5, task-11 iter2 (flagged), task-12 iter5, task-18 iter1, task-18 iter3, task-23 iter4. It would not pass spec-skills task-11 iter4 (the `~/.claude*` listing) or cell 314.
