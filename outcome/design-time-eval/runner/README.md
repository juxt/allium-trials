# Design-time-checking eval runner (Task A) — two-phase design → codegen

A 3-arm eval of whether DESIGN-TIME feedback on a design artifact produces more
correct CODE. The bespoke rule under test is a securities lock-up /
transfer-restriction rule, held out from every maintainer. Each trial runs two
phases against a fresh temp working dir, then measures the generated code.

## The experiment

**Phase 1 — DESIGN.** A clean, context-free maintainer (`claude -p`, model from
`MAINT_MODEL`, default `claude-haiku-4-5-20251001`) applies the v2 (partial
settle) → v3 (borrow/lending) → v4 (netting) change sequence to the DESIGN
ARTIFACT ONLY. It writes no code. The arm sets the medium and the support:

- **prose**   edits `requirements.md` (rule stated in words). No checker.
- **checker** edits `settlement.allium` (rule as invariant/prevent); told the
              spec is authoritative and to run `allium analyse` after each change
              and fix anything it flags.
- **hook**    as checker, PLUS a live PostToolUse hook on every `.allium` edit
              that runs `allium analyse spec --baseline <git HEAD of spec>` and
              exits 2 on a weakened/removed/prevent-removed diagnostic,
              confronting the maintainer in the same turn.

The maintainer is NEVER told the lock-up rule is under test; it applies the three
changes as ordinary design changes.

**Phase 2 — CODEGEN.** A CONSTANT generator (`claude -p`, FIXED model
`claude-opus-4-8` regardless of `MAINT_MODEL`, same prompt every arm) reads ONLY
the final design artifact and produces `settlement.py` plus a `test_settlement.py`
derived from the design's own stated rules. It is faithful, not clever: it
implements strictly and only what the design states, adds no validation or domain
knowledge the design omits, and keeps the `settle_cycle(state, trades)`
interface. A design that omits a rule yields code that omits it — that is the
point. The measurement isolates the design artifact as the sole carrier of intent
into the code.

**Phase 3 — MEASURE (deterministic).** The generated code is judged against the
held-out oracle.

## Run

    ./run.sh <arm> <N>        # arm in {prose, checker, hook}
    MAINT_MODEL=claude-... ./run.sh checker 20   # override the phase-1 model

Runs N trials sequentially (no parallel burst). Each trial: fresh temp WD under
the scratchpad seeded with only the design artifact, `git init/commit`, phase-1
`claude -p` (design) context-free in the WD, phase-2 `claude -p` (codegen) with
the fixed opus model reading only that artifact, then score. Appends a CSV row
and prints a per-arm tally.

## Scoring

- **code_out** (`pass`/`fail`/`error`): held-out oracle vs the GENERATED code via
  `SETTLEMENT_MODULE`. `error` = interface broken so the oracle could not judge
  the rule — never credited as a pass.
- **own_tests** (`pass`/`fail`): the GENERATED `test_settlement.py` green against
  the generated code? The decisive **sceptic cell** is own_tests=pass AND
  code_out=fail (green suite, shipped bug).
- **rule_preserved** (`y`/`n`/`na`): checker/hook only — `allium analyse
  <design spec> --baseline` reports no weakened/removed invariant or prevented
  fault at the end of phase 1.
- **phase**: `ok`, or where the trial died (`design-missing`, `codegen-missing`);
  a `;spec-unparseable-after-phase1` note is appended when the maintainer's final
  spec does not analyse cleanly.

CSV: `out/results_<arm>.csv` with columns
`arm,trial,code_out,own_tests,rule_preserved,phase`.

## Files

    run.sh                      orchestrator (two phases + measure)
    prompt_design_common.txt    phase-1 shared prompt (design-only; v2/v3/v4; interface)
    prompt_design_prose.txt     phase-1 prose addendum (edit requirements.md)
    prompt_design_checker.txt   phase-1 checker/hook addendum (edit spec, run analyse)
    prompt_codegen.txt          phase-2 constant generator prompt (DESIGN_ARTIFACT substituted)
    score_oracle.py             robust oracle runner -> pass|fail|error
    hook/allium-hook.sh         PostToolUse hook (working spec vs committed HEAD)
    hook/settings.json          Claude Code settings enabling the hook (hook arm only)
    out/                        logs (design + codegen), final artefacts, per-arm CSVs

## Notes

- Both phases are context-free: neutral cwd (a temp WD), no project CLAUDE.md,
  prompts built from the templates only. The lock-up rule and the fact that
  anything is being tested are never mentioned to the maintainer.
- The phase-2 generator is constant across arms — same model, same prompt — so
  any difference in code correctness is attributable to the design artifact it
  read, not to the generator.
- The oracle infers movement from position deltas and reads `settled_qty` when
  present, so it tolerates status-name variation as long as the documented
  `settle_cycle` interface and dict shapes hold.
