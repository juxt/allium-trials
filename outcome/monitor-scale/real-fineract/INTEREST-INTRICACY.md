# What "interest is not rate ÷ 12 × balance" actually means, and where Allium strained

Reverse-engineering an interest specification from real Fineract, then checking it against the genuine
calculator's output, surfaced two layers of behaviour a first-cut spec misses. This is the concrete
version of "the code is more intricate than expected", with the data, and an honest account of what
was easy and what was hard to express.

## The practical impact: a naive spec is wrong on most real schedules

The obvious first specification of monthly interest is `interest = (annual_rate / 12) × balance`. Run
as a monitor against 168 real Fineract 12-month schedules (every principal × rate × day-count
convention in the grid):

| specification | holds on (of 168 real schedules) |
|---|---|
| `interest = rate / 12 × balance` (naive) | 63 |
| `interest = balance × rate × daysInMonth / daysInYear` (day-count aware) | 122 |
| day-count aware, with the final period exempted | **168** |

The naive rule is right only on the 30/360 convention (where 30/360 = 1/12) and wrong on nearly
two-thirds of schedules. The error is real money: £120,000 at 7% accrues £700.00 under 30/360 but
£690.41 under 30/365 and £688.52 under actual-year. If you generated code from the naive spec it would
mis-post interest on most day-count configurations.

## Layer one: interest depends on the day-count convention

Fineract's per-period rate factor (from `ProgressiveEMICalculator.rateFactorByRepaymentPeriod`) is

    interest = balance × rate × (daysInMonth × repayEvery / daysInYear) × (actualDays / calculatedDays)

For a full monthly period that is `balance × rate × daysInMonth / daysInYear`, where the two
day-counts come from the configured convention: 30/360, 30/365, or 30/actual-year (366 in the 2024
leap year). Feeding those day-counts in, the day-count-aware spec jumps from 63 to 122 schedules and
matches 30/360 and 30/365 perfectly.

## Layer two: the final period is computed by a different rule

The day-count spec still failed on all 46 actual-year schedules, and the residual scaled with loan
size, up to £92.83 on £1,000,000 at 35%. That is not rounding. Comparing Fineract's emitted interest
period by period on that loan shows exactly where it lives:

| period | balance | Fineract interest | balance×rate×30/366 |
|---|---|---|---|
| 0 | 1,000,000.00 | 28,688.52 | 28,688.52 ✓ |
| 1 | 929,004.72 | 26,651.77 | 26,651.77 ✓ |
| … | … | … | … (all match) |
| 10 | 191,017.28 | 5,480.00 | 5,480.00 ✓ |
| 11 (final) | 96,813.48 | 2,870.27 | 2,777.44 ✗ (off by 92.83) |

Periods 0 to 10 match the flat 30/366 rule to the penny. The entire discrepancy is the **final
period**, which Fineract computes on the actual calendar days of the closing month plus the balloon
adjustment that settles the loan to exactly zero. Exempt the final period and the day-count spec holds
on **168 of 168** real schedules:

    invariant interest_non_final means every p ::
      (not is_last(p)) implies (interest(p) = outstanding_start(p) * rate * dim(p) / diy(p))

This is a genuinely non-obvious behaviour. Nobody writing the spec from first principles would guess
that the last period accrues differently; you discover it by putting your spec next to real traces and
watching precisely one period disagree. That is the reverse-engineering value: the tool points at the
exact period and amount, and the question answers itself.

## Where Allium was comfortable, and where it strained

**Comfortable: checking the intricate arithmetic.** The monitor evaluates each rule against the real
trace row by row, so the nonlinear form `balance × rate × dim / diy` and the guarded conditional
`not is_last(p) implies …` are checked without fuss. Expressing "the final period is special" is a
natural `is_last` guard, and it is what took the spec from 122 to 168. Allium handled the shape of the
real behaviour cleanly.

**The strain: day-counts must be supplied, not derived.** To check the formula we fed `dim` (days in
month) and `diy` (days in year) in as observed fields. Allium cannot compute them, because computing
them is calendar work: days-in-year is 365 or 366 depending on whether the period's year is a leap
year; days-in-month is 28 to 31 by month; the final period needs the actual day span of the closing
month. That is date arithmetic over a calendar, which a behavioural specification language does not,
and arguably should not, contain. So the honest modelling boundary is this: treat the calendar
day-counts as observed inputs to the monitor (clean, and it checks the accrual exactly, which is what
we did), rather than trying to specify their derivation inside the spec (which would need date types
and a calendar library Allium deliberately lacks). The intricacy Allium captures is the financial
rule; the intricacy it defers is the calendar underneath it.

## Artifacts

`loan_interest_naive.allium`, `loan_interest_real.allium`, `loan_interest_guarded.allium` (the three
specs above), checked against the traces in `sample-traces/` and the full corpus regenerated by
`AlliumTraceDumperTest.java`.
