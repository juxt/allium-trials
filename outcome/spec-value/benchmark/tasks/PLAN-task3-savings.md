# Plan: task 3, does the 12-class sweep generalise?

Draft 2026-09-15. Purpose: close the in-sample loop on the expanded (12-class) sweep the way task 2
closed it on the 10-class sweep. Task 2 v2 lifted the outside-sweep score (55.6 -> 77.8) after adding
"core method" and "lifecycle operations" classes, but that re-run is in-sample: the class descriptions
name Rule-of-78 and re-amortisation, which are task-2's own decisions. Task 3 tests whether those two
new classes work on decisions they do NOT name.

## What task 3 must prove

The two new sweep classes are general ("core method", "lifecycle operations"), not loan-specific. If
they are real, they should lift elicit's coverage of method/lifecycle decisions in a domain whose
specific methods and lifecycle events are NOTHING like loan amortisation. If elicit only does well on
the decisions the class examples name, the classes are memorised examples, not a general discipline.

## Domain: savings-account interest and lifecycle (fresh, not loans)

Chosen because its method and lifecycle decisions share no content with the loan examples baked into the
sweep:
- Core-method decision, NOT amortisation: interest on **daily balance vs average daily balance**. A real
  Fineract choice (`SavingsInterestCalculationType`), off-default, and unrelated to Rule-of-78 or EMI.
- Lifecycle decisions, NOT prepayment/rebate: **dormancy** (when an account goes dormant, what fee and
  whether interest suspends), **closure mid-period** (is pro-rata interest paid to the close date), and
  **escheatment** (unclaimed balance handed to the state after N days). None of these appear in the
  sweep's lifecycle examples (early settlement, prepayment, restructure, default), so they test the
  general class, not the illustrations.

Grounding from the Fineract savings survey (running): `SavingsInterestCalculationType`,
`SavingsCompoundingInterestPeriodType`, `SavingsPostingInterestPeriodType`,
`SavingsInterestCalculationDaysInYearType`, dormancy/escheat fields on the savings product/account.
Fill exact enum/file:line from the survey.

## Design, identical discipline to tasks 1 and 2

1. Fictional institution, answers set OFF both the textbook default and Fineract's default, so training
   data cannot supply them. Classes real, answers bespoke.
2. ~12-14 decisions. Deliberately include 3-4 that are method/lifecycle (the classes under test) with
   content unlike the sweep's examples, and some inferable anchors for honesty.
3. Guess-without-asking check FIRST. Keep only decisions guessed correctly <=3/10 as the scored bespoke
   subset. Record the per-decision map. This has corrected my hand-labels on both prior tasks; expect it
   to here too.
4. Five-arm self-driving comparison (improved 12-class elicit, prose, spec-kit, superpowers, aiup) via
   the stakeholder-answerer + oracle. Score all decisions, the bespoke subset, and separately the
   method/lifecycle subset (the analogue of task 2's outside-sweep column, now the in-focus column).
5. Read: does elicit lead on the method/lifecycle decisions in a domain whose methods it was not shown?
   If yes, the 12-class sweep generalises. If elicit falls back to the pack there, the classes are
   fitted to their loan examples and need rewriting to be genuinely general (or the taxonomy needs a
   different structure).

## Honest risks

- Fineract savings is in training data; defend with off-default answers and the guess-check filter, and
  publish the guess map.
- Three tasks is still three tasks. Consistent leads across three independent domains is strong support
  for generalisation, not proof across all domains. Say so.
- If task 3 succeeds it validates the sweep as a general discipline; if it fails it is still a useful
  finding (the classes are too example-bound), and either way the self-correcting-instrument arc holds.

## Candidate decisions (draft, to firm from the survey)

Method/lifecycle (the classes under test):
- interest calculation: average daily balance (off-default vs daily balance)
- compounding period vs posting period mismatch (e.g. compound daily, post quarterly)
- dormancy: after N months inactive, a monthly dormancy fee applies and interest continues/suspends
- closure mid-period: pro-rata interest paid to the close date (or not)
- escheatment: unclaimed balance escheated to the state after N years

Convention/threshold/edge (inside the original 10 classes, as controls):
- days-in-year basis for savings interest
- minimum balance required to earn interest
- rounding of posted interest
- withholding tax on interest at posting
- overdraft allowed / not, and interest treatment when negative
- zero/negative opening balance handling
- output/statement shape and what is disclosed

Inferable anchors (expected guessable, kept for honesty): posting is periodic; interest is a rate times
balance times time; a closed account stops earning.
