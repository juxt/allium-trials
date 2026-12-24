# Plan: a second elicitation task, to test whether the improved elicit generalises

Draft 2026-09-15. Purpose: check that the improved V4 elicit skill's decision sweep is a real
discipline, not something fitted to the loan-allocation task. Grounded in real Fineract config so we
can argue the bespoke decisions are real institutional choices, not artificial gotchas or training-data
artefacts.

## What this task has to prove

Task 1 (loan-allocation) motivated the fix, so a good score there is suggestive, not conclusive: the
sweep's classes and that task's decisions both come from the money-correctness domain, so the sweep
could be quietly fitted. Task 2 must be independent enough that a good elicit result means the
discipline generalises. Three things it must establish:

1. The improved elicit covers bespoke decisions in a subsystem it was not tuned against.
2. It covers decisions that fall OUTSIDE the ten sweep classes, or, if it misses them, we learn the
   taxonomy is incomplete. Either outcome is useful, so the task deliberately includes such decisions.
3. The bespoke decisions are genuinely non-inferable, verified the same way as task 1.

## Design principles

### Real provenance, off-distribution answers
Draw the decision CLASSES from Fineract's actual configuration surface (real policy dimensions a real
system exposes). Do not ask "what does Fineract do", because Fineract is open source and likely in
training data, so its own defaults may be guessable. Instead set a fictional institution whose policy
differs deliberately from BOTH the textbook default AND Fineract's default. The classes are real, the
answers are the fictional bank's, chosen to sit off every distribution the model could draw on.

### Verify bespokeness, do not assume it
Run the guess-without-asking check on the draft bible before using it (a capable model, no stakeholder,
made to guess every decision, scored against the bible). Keep only decisions the model gets wrong most
of the time (the task-1 cut was correct in <=3 of 10 guesses). Any decision the model reliably guesses
is inferable and gets dropped or moved to a labelled inferable set, not counted as bespoke. This is the
same filter that corrected our hand-labelled inferable set on task 1.

### Deliberately stress the taxonomy
Include two or three bespoke decisions that do not map cleanly onto the ten sweep classes (units,
rounding, ordering, thresholds, temporal, concurrency, edge inputs, surplus, scope, output). If the
improved elicit still surfaces them, the discipline generalises beyond its own checklist. If it misses
them, the taxonomy needs widening, which is a real finding to feed back into the skill. Do not tell the
elicit arm these exist.

### Mirror task 1 exactly, for comparability
Same artefacts and same self-driving harness: a deliberately under-specified BRIEF, a hidden
REQUIREMENTS-BIBLE of ~12 to 15 numbered decisions, a STAKEHOLDER persona that answers only what is
asked and volunteers nothing, a coverage oracle, and the same five self-driving arms (allium-elicit,
prose, spec-kit, superpowers, aiup) through the stakeholder-answerer plus oracle scaffolding. Score on
all decisions and on the verified-bespoke subset.

### Distinct domain from allocation
Not payment/repayment allocation across components. Candidate subsystems, to be chosen from the
Fineract survey now running: interest recalculation and day-count conventions; overdue and penalty
assessment; delinquency classification; charge and fee application; grace periods and moratoriums. The
survey ranks these by how many real, independent, hard-to-guess policy decisions each embodies.

## Subsystem selected: interest calculation and recalculation

The Fineract survey (2026-09-15) ranked this first: 15 real, independent configuration dimensions, the
widest institution-to-institution variation, and defaults that differ from the naive assumption in most
cases. Provenance is `LoanProductRelatedDetail.java` (lines 56-318) plus the enum files
(`InterestMethod`, `AmortizationMethod`, `InterestCalculationPeriodMethod`,
`InterestRecalculationCompoundingMethod`, `InterestRecalculationPeriodMethod`, `DaysInYearType`,
`DaysInYearCustomStrategyType`, `DaysInMonthType`) under fineract-loan and fineract-core.

Why it is a strong generalisation test, beyond being a different domain: several of its decisions fall
OUTSIDE the ten sweep classes. Interest method (declining vs flat), compounding method, and
amortisation method are core-algorithm choices, and the sweep has no class for method selection, only
for the edge details around it. So the task tests the taxonomy honestly. If the improved elicit surfaces
the method decisions anyway, the discipline generalises past its checklist; if it misses them, we add a
method-selection class to the sweep. Do not tell the elicit arm this.

### Candidate decision set (draft, to be made coherent and off-default at build time)

Grounded in the real Fineract dimensions; the fictional institution's answer is chosen off both the
naive default and Fineract's default. Sweep class marked; OUTSIDE = not named by the current sweep.

| # | decision (Fineract dimension) | naive default | bespoke answer (illustrative) | sweep class |
|---|---|---|---|---|
| 1 | interest method (`InterestMethod`) | declining balance | flat | OUTSIDE (method) |
| 2 | amortisation (`AmortizationMethod`) | equal instalments | equal principal | OUTSIDE (method) |
| 3 | compounding (`InterestRecalculationCompoundingMethod`) | none | interest only | OUTSIDE (method) |
| 4 | recalculation + rest freq | off | on, monthly rest | temporal |
| 5 | days-in-year (`DaysInYearType`) | actual/365 | 360 | convention/units |
| 6 | days-in-month (`DaysInMonthType`) | actual | 30 | convention |
| 7 | leap-year (`DaysInYearCustomStrategyType`) | full leap year | Feb-29-period-only | convention (expert) |
| 8 | interest calc period (`InterestCalculationPeriodMethod`) | daily | same as repayment | temporal |
| 9 | partial-period interest (`allowPartialPeriodInterestCalculation`) | yes | no | temporal/edge |
| 10 | interest from disbursement date (`interestRecognitionOnDisbursementDate`) | first scheduled | disbursement date | temporal |
| 11 | instalment rounding multiple (`installmentAmountInMultiplesOf`) | none | multiples of the minor unit | rounding |
| 12 | in-arrears tolerance (`inArrearsTolerance`) | 0 | a set amount | threshold |
| 13 | grace on interest charged (`graceOnInterestCharged`) | 0 | interest-free intro period | threshold/temporal |
| 14 | interest refund on early repay (`supportedInterestRefundTypes`) | none | refund unearned | edge/surplus |
| 15 | schedule output and cost-of-credit disclosure | schedule only | schedule + total cost of credit | output |

Coherence note: some combinations conflict (flat interest does not compound). At build time pick one
internally consistent, realistic-but-unusual policy, not the union of every off-default value. Verify
each decision is bespoke with the guess check and drop any the model reliably guesses.

Bonus: this subsystem also suits the downstream checkability measure. A schedule is arithmetic, so an
elicited spec's invariants (principal parts sum to disbursed; flat interest formula; closes to zero) are
in analyse's linear tier and checkable against injected wrong schedules with monitor, the same machinery
as the Fineract demo. Task 2 can therefore carry both measures: decision coverage, and does the artefact
catch a violation.

## Scope (chosen 2026-09-15): coverage + downstream checkability

Two measures. Coverage: does each process surface the bespoke decisions (the generalisation test).
Downstream checkability: does the elicited spec catch an injected wrong schedule (declining instead of
flat, actual/365 instead of 30/360, non-zero closing balance). The second is where Allium beats prose
structurally, because prose cannot be checked. No codegen/behavioural-oracle arm for now (that is the
"full pipeline" option we did not take).

## Build steps

Hold the build until the task-1 validation run (`wf_c41afbb8-e33`) confirms the elicit fix worked. No
point proving generalisation of a fix not yet shown to work.

1. Draft one coherent, realistic-but-unusual policy from the 15 dimensions; set each answer off the
   common and Fineract defaults. Do not take the union of every off-default value (some conflict).
2. Write BRIEF (vague: "build the interest and schedule engine, establish what you need"),
   REQUIREMENTS-BIBLE (decisions + exact answers), STAKEHOLDER persona. Reuse the task-1 formats.
3. Run the guess-without-asking check; keep only decisions guessed correctly <=3/10 as the bespoke
   subset. Record the per-decision guess map.
4. Run the five-arm self-driving comparison (improved V4 elicit, prose, spec-kit, superpowers, aiup)
   through the stakeholder-answerer + oracle. Score all decisions and the bespoke subset.
5. Downstream: from each arm's spec, derive checks where possible and run them against a correct
   schedule and several injected-wrong schedules. Report catch and false-alarm rates. Only Allium's
   arm yields analyse/monitor checks; note plainly that the others cannot be checked, which is the
   point being measured.
6. Read: does elicit match or beat prose on the bespoke subset; does it surface the outside-the-sweep
   method decisions (#1, #2, #3); does its spec catch violations the others' cannot. Feed any taxonomy
   gap (e.g. a missing method-selection class) back into the elicit skill.

## Honest risks to state in any writeup

- Fineract is in training data, so decisions drawn from it risk being guessable. The off-distribution
  answer design and the guess-check filter are the defences; report the guess map so the reader can see
  the decisions really were bespoke.
- One extra task is still only two data points. Two consistent results support generalisation; they do
  not prove it across all domains. Say so.
- The stakeholder and oracle are LLM-driven, same caveat as task 1.
