# Monitoring the real Fineract loan calculator at scale

2026-09-22. The strongest version of the monitoring benchmark: not a reproduction, the genuine
`ProgressiveEMICalculator` from `fineract-progressive-loan`, run over a grid of loans and traced,
with every schedule checked by `allium monitor` against thirteen identities distilled from the real
Fineract code.

## Setup

`AlliumTraceDumperTest.java` (in the Fineract test tree) reuses the calculator's own test scaffolding
to call the real `generatePeriodInterestScheduleModel` / `addDisbursement` across a grid of principal
(1 to 1,000,000), annual rate (0.1% to 35%), term (1 to 120 months) and day-count convention
(30/360, 365, actual). Each loan's schedule is projected to a monitor trace (emi, interest, principal,
opening and closing balance, is_last). The monitor then checks `loan_identities.allium`.

## Result: 1,584 real Fineract schedules, 13 identities, all hold

| | |
|---|---|
| real schedules traced | 1,584 |
| identities checked per schedule | 13 |
| schedules passing all identities | **1,584 / 1,584** |
| false alarms | 0 |
| degenerate loans skipped (EMI < 1 unit) | 15 |

The thirteen identities: principal = emi − interest; balance rolls forward; interest, principal, emi
and balance all non-negative; interest ≤ emi; principal ≤ opening balance; balance monotonically
non-increasing; the final period closes the balance to zero; the final period repays all remaining
principal; total principal = amount disbursed; and total (emi − interest) = amount disbursed. Every
one holds on every schedule. This is the honest, expected outcome for mature, well-tested code, and
it is exactly the assurance a monitor is for: a machine-checked confirmation that the deployed
calculation satisfies its core identities, and, if it ever stopped, a witness naming the offending
period and rule.

## The one crash we saw, root-caused: a test-harness artefact, not a Fineract bug

A $3.33 loan over 120 months made the trace run exhaust memory (`OutOfMemoryError` inside
`InterestPeriod.getCalculatedDueInterest`, reached via the EMI calculation). The user rightly asked us
to dig in rather than wave it away, and we did (`AlliumOomProbeTest.java`).

Root cause: the harness mocks `ILoanConfigurationDetails` with Mockito, and by default a Mockito mock
*records every invocation*. For a 120-period loan the calculator calls the config (e.g.
`getInterestMethod`) an enormous number of times through the per-period interest calculation, and
Mockito's inline mock-maker accumulates per-invocation state in a thread-local until the heap is
exhausted. It is the recording that runs out of memory, not the calculation.

Proof: re-run the identical case with the mock created `stubOnly` (which does not record invocations),
same 3 GB heap, same calculator. Every case completes in tens of milliseconds, including the one that
crashed:

| loan | with recording mock | with stubOnly mock |
|---|---|---|
| $120,000, 3%, 120 mo | completes | 149 ms |
| $3.33, 3%, 120 mo (the crash) | OutOfMemoryError | **86 ms**, EMI $0.03, completes |
| $1.00, 3%, 120 mo | — | 211 ms |

So the genuine Fineract calculator handles the pathological loan gracefully and fast; there is no bug,
and no non-termination. The correct fix in the harness is `stubOnly` mocks (or a hand-written stub);
the degenerate-loan skip in the dumper is a convenience, not a necessity. Honest note for the demo:
this was our code's problem, not Fineract's, and it is worth telling that way, because "we found a
crash, chased it, and it was our test harness" is itself the discipline the whole programme is about.

## Reverse-engineering surfaces a real oddity: interest is not "rate ÷ 12 × balance"

A natural first specification of monthly interest is `interest = (annual_rate / 12) × opening_balance`.
On real Fineract, for $120,000 at 7% for the first month:

| day-count convention | first-month interest |
|---|---|
| 30/360 | £700.00 (matches the naive assumption) |
| 365 | £690.41 |
| actual/actual | £688.52 |

The naive invariant holds under 30/360 and fails under the others, because Fineract accrues interest
daily using the configured day-count convention (a 31-day January is 31/365, not 1/12). A spec author
who wrote the obvious rule would see it fail against the real code and be forced to discover the
actual behaviour. That is the value of reverse-engineering a specification from code: the mismatch is
a question the tool puts in front of you, not a silent assumption you carry.

## The same mechanism is a wrong-deployment-config detector

Day-count convention is deployment configuration. If a loan contract fixes 30/360 (first-month
interest £700.00) but production is deployed with actual/actual, every schedule accrues £688.52 in the
first month instead. Pin the contracted behaviour as the monitored invariant and the misconfigured
deployment is caught on every loan, with the discrepancy in the witness. The code is correct; its
unit tests pass; the deployment is wrong; only monitoring the running system against the contracted
convention catches it. This is the model-to-production gap made concrete on real Fineract.

## Reproduce

`real-fineract/AlliumTraceDumperTest.java` (the harness, place in
`fineract-progressive-loan/src/test/.../calc/`), `real-fineract/loan_identities.allium` (the spec),
`real-fineract/sample-traces/` (four representative real traces). Run the test with
`-Dallium.trace.dir=<dir>` to regenerate the full corpus, then `allium monitor loan_identities.allium
<trace> --tol 0.005`. The Fineract test task was given `maxHeapSize = '3g'` (degenerate loans aside,
the real corpus runs within default heap). Deterministic; the only non-determinism is which loans you
put in the grid.
