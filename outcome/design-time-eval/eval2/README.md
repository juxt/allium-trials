# Eval 2 — spec-mediated change vs code-mediated change

Does changing intent via a SPEC produce a tighter, lower-blast-radius change than
prompting the same change against existing code + tests? Capable models throughout
(opus, no weak models).

Both arms start from the SAME correct v1, so the only variable is the change medium.

- v1 code : `inputs/settlement.py` (the Task A reference; short-allocation resolves
  in ARRIVAL/insertion order — verified). Used unmodified.
- v1 tests: `inputs/test_settlement.py` (green against v1; the suite Arm A keeps
  green). Covers atomicity, partial-when-short, arrival-order allocation, lock-up,
  conservation.
- v1 spec : `inputs/settlement.allium` (the Task A baseline; `allium analyse` clean).

## The change (identical to both arms, plain domain terms)

    When a delivering party is short of a security across several matched trades in
    the cycle, the available position must now be allocated to the trade with the
    EARLIEST settlement deadline first, instead of the current arrival order. Add a
    `deadline` field to each trade and apply this.

## Arms

- `believer` — capable agent edits `settlement.py` directly, keeps its tests green.
- `spec`     — capable agent edits `settlement.allium` to express the rule; then a
  CONSTANT faithful generator (fixed opus, "implement strictly what the design
  states") regenerates `settlement.py`.

## Measure — `battery.py` (held out from both arms)

Independent checks against the final `settlement.py`:

1. `allocation_is_earliest_deadline` — the CHANGE landed (should pass after).
   Orthogonal (blast-radius) probes, must hold regardless of allocation policy:
2. `conservation` — positions + cash conserved.
3. `atomicity` — a settled tranche moves both legs or neither.
4. `lockup` — no restricted delivery before release_date.
5. `partial_when_short` — short ⇒ partial, not full or nothing.
6. `non_negative` — no negative position/cash.

Scores: `change_landed` = check 1; `blast_radius` = # of orthogonal checks (2–6)
that FAIL (0 = clean). A broken interface ⇒ change_landed=error, blast_radius=5.

## Runner

    ./run.sh <believer|spec> <N>

Per trial: fresh temp WD, seed the arm's inputs, run the change (believer: edit
code; spec: edit spec then constant codegen), run `battery.py`, record CSV row:
`arm,trial,change_landed,blast_radius,diff_lines,tokens,turns`. Cost is summed from
the agent's `--output-format stream-json --verbose` result event.
