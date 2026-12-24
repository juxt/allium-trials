# Task 2 comparison — does the improved elicit generalise? (loan-schedule, out-of-sample)

Date: 2026-09-15. Run: wf_a416855b-ded. The decisive generalisation test: improved V4 elicit vs the
field on a task it was NOT tuned against, grounded in Fineract interest-calc config, answers off-default.

## Result (opus, N=3)

| arm | all 14 | bespoke 6 | outside-sweep 3 | avg Q |
|---|---|---|---|---|
| allium-elicit (improved V4) | 88.1 | 72.2 | 55.6 | 9 |
| superpowers | 76.2 | 50.0 | 33.3 | 7.3 |
| prose | 71.4 | 50.0 | 33.3 | 9.7 |
| spec-kit | 69.0 | 38.9 | 33.3 | 4.7 |
| aiup | 61.9 | 38.9 | 33.3 | 5 |

bespoke 6 = [2,5,7,10,11,14]; outside-sweep 3 = [2,10,11] (amortisation, Rule of 78, re-amortisation),
the decisions the sweep's ten classes do NOT name.

## Read: the fix generalises, but imperfectly, and it found its own gap

1. **Elicit leads on a fresh task it was not tuned on.** It tops all three measures: all-14 (88.1 vs
   next-best 76.2), bespoke-6 (72.2 vs 50), and even the outside-sweep decisions (55.6 vs a flat 33.3
   for every other arm). So the improvement is not fitted to task 1. It transfers. This is the result
   the generalisation test was built to find.

2. **But the lead narrows outside the sweep, and gets noisy.** Elicit's edge is largest where its
   checklist names the class (all-14 +12, bespoke-6 +22) and smallest on the outside-sweep decisions
   (+22 in points but only 5/9 vs 3/9 in raw counts, N=3, so treat the outside-sweep lead as suggestive,
   not firm). Per run, elicit's outside-sweep score was 1/3, 3/3, 1/3: one run nailed all three
   (a clean 14/14 overall), two runs missed Rule of 78 (#10) and re-amortisation (#11).

3. **The gap is exactly where predicted: method-selection.** The decisions elicit misses about half the
   time (#10 Rule of 78 rebate, #11 re-amortisation strategy) are core-method choices the sweep has no
   class for. When the sweep names a class, elicit reliably asks; when it does not, elicit asks only
   when the model happens to think of it, which is the same failure mode as ad-hoc prose, just less
   often. This is an actionable finding, not just a number: add a method-selection / lifecycle-operation
   class to the sweep.

## Honest framing for the talk

- Across two independent tasks the improved elicit leads the field on the decisions that matter, so the
  discipline is real, not a task-1 artefact.
- It is strongest on the decision classes its sweep names and weaker (and noisier) on classes it does
  not, which is expected for a checklist-driven method and points straight at the next improvement.
- N=3, one task each; the outside-sweep lead is suggestive. Do not headline the exact outside-sweep
  number.

## v2: the engineering loop closed the gap (run wf_9776fb4d-a49)

Added two classes to the sweep, "core method" (which amortisation / interest basis / day-count / rebate)
and "lifecycle operations" (early settlement, prepayment, restructure, default), then re-ran task 2.

| measure (allium-elicit) | v1 (10-class) | v2 (12-class) |
|---|---|---|
| all 14 | 88.1 | 90.5 |
| bespoke 6 | 72.2 | 77.8 |
| outside-sweep 3 | 55.6 | 77.8 |
| runs clean on outside-3 | 1 of 3 | 2 of 3 |

Other arms unchanged (prose 73.8/50/33.3, superpowers 76.2/44.4/33.3, spec-kit 71.4/44.4/33.3, aiup
73.8/55.6/33.3). The intervention the task pointed to lifted exactly the number it was aimed at, and cut
the variance. This is the full loop: a task surfaced a gap, the gap named a fix, the fix measurably
closed it.

### The honesty caveat that must travel with v2

The v2 re-run is IN-SAMPLE for the new classes: the class descriptions name Rule-of-78 and
re-amortisation, which are task-2's own decisions. So the lift shows the fix targets the gap, NOT that
the expanded taxonomy generalises. That is the same in-sample limit as task 1's 97.6%, one level up.
Proving the 12-class sweep generalises needs a fresh task 3 with different method and lifecycle
decisions (e.g. a savings-interest or fee-schedule domain), scored the same way. Do not present the v2
outside-sweep number as evidence of generalisation; present it as evidence the loop works.

Residual: run 2 still scored 1/3 outside-sweep, so the sweep is not yet fully reliable even in-sample;
N=3 and some variance remain.

## Next

1. Task 3 (fresh domain) to test whether the 12-class sweep generalises, closing the in-sample loop the
   same way task 2 tested the 10-class sweep.
2. Downstream checkability (pending): from the best Allium spec derive a monitor check and run it against
   a correct schedule and injected-wrong ones (declining vs equal-principal, 30/360 vs actual/365). Prose
   cannot be checked, which is the structural Allium advantage this measures.
