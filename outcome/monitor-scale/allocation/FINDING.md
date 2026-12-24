# A real finding in Fineract: HeavensFamily's documented allocation order contradicts its code

2026-09-22. Hunting for genuine bugs in the repayment-allocation layer, using the processors' own
comments/javadoc as an intent oracle (independent of the allocation behaviour, per the "comments as
embedded intent" method) and confirming against real execution. `AlliumAllocationProbeTest.java`
drives real repayments through the classic transaction processors and checks documented invariants.

## What was found

The `HeavensFamilyLoanRepaymentScheduleTransactionProcessor` documents, in two places, that it pays
interest before principal:

- class javadoc: "For standard transactions, pays off components in order of **interest, then
  principal**."
- late-handler javadoc: "pay off in the same way as on-time payments, **interest first then
  principal**."

Its code does the opposite. The on-time handler's standard branch pays **principal first**, and its
own inline comment agrees with the code, so it is the class and late-handler javadoc that are out of
step, not the method with itself:

```java
// 1. pay of principal before interest.                             <- inline comment: principal-first
principalPortion = currentInstallment.payPrincipalComponent(...);   <- code: principal first
interestPortion  = currentInstallment.payInterestComponent(...);    <- then interest
feeChargesPortion = ...
penaltyChargesPortion = ...
```

The inline comment and the code are consistent (both principal-first). The contradiction is between
those and the class/method javadoc (interest-first), roughly 130 lines apart in the same file. That
the inline comment sides with the code is evidence that principal-first is the intended behaviour and
the javadoc is the incorrect part.

The harness confirmed the behaviour on real execution. On a partial payment of an installment
(principal 100, interest 10), HeavensFamily allocates to principal while the interest stays unpaid:

| processor | partial pay 50 of (P100,I10) | doc says interest-first? | matches doc? |
|---|---|---|---|
| FineractStyle | interest+fee first, principal 0 | yes | yes |
| RBI | all interest first, then principal | yes | yes |
| Creocore | interest first, principal 0 | yes | yes |
| **HeavensFamily** | **principal 50, interest 10 left unpaid** | **yes** | **NO** |

The automated check (an invariant encoding the documented "interest before principal": no installment
may have principal paid while its own interest is outstanding) flags exactly 4 violations, all in
HeavensFamily, none in the other three strategies.

## Bug or stale doc? The honest reading

Git blame settles it. HeavensFamily's code has been principal-first since the original mifosng
codebase, with the inline comment stating so; it is intentional, long-standing behaviour. The
"interest, then principal" line is boilerplate copied verbatim across three strategies (FineractStyle,
Creocore, HeavensFamily). Creocore and FineractStyle honour it; HeavensFamily inherited the copy but
does the opposite.

So this is not a behavioural regression. It is a genuine, long-standing **documentation defect**:
the strategy's javadoc misdescribes its actual, intended allocation order, and the code even
contradicts itself (class javadoc vs inline comment). It is material, not cosmetic: principal-first
versus interest-first changes how a borrower's outstanding interest evolves and therefore future
accrual, so a bank selecting or auditing the "HeavensFamily" repayment strategy from its documentation
would be misled about a consequential financial behaviour.

## Why this counts, and its honest size

- It is a real finding in production financial code, not a known-bug regression: the divergence is
  live in Fineract 1.15.0 and, by blame, has been for years.
- It was found exactly by the method that beats the circularity of checking code against a spec
  distilled from that same code: treat the embedded documentation as the statement of intent, and
  check the code against it. The other three strategies passing is the control that makes the one
  failure meaningful.
- Calibration: it is a documentation/self-consistency defect confirmed on execution, most plausibly a
  stale copied javadoc, in a niche (non-default) strategy. It is not proof that Fineract miscomputes a
  standard loan. It is a legitimate, material, reportable divergence of documented intent from
  behaviour, which is the honest shape of the win.

## The other invariants (honest nulls)

Conservation (allocated + overpayment = transaction amount), no-over-allocation (no component paid
beyond its due), and RBI's regulatory global-interest-first all held across every processor and
scenario. RBI in particular was confirmed correct: on two overdue installments it paid all interest
before any principal. The metamorphic probe on the schedule calculator (scale-invariance, rate-0,
monotonicity, total-repaid) also found 0 violations.

## Reproduce

`AlliumAllocationProbeTest.java` (place in fineract-loan test tree), run
`./gradlew :fineract-loan:test --tests "...AlliumAllocationProbeTest"`, read the ALLOC/VIOLATION lines
from the JUnit XML (gradle suppresses test stdout under -q).
