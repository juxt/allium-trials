# Requirements bible (HIDDEN) — fair re-run of the loan-allocation task

Purpose: de-compromise the original loan-allocation task. The original was in-sample because the decision
sweep was written by looking at its decisions. This is a FRESH decision set for the same domain, built
against the now-frozen 12-class sweep. Commitment: the elicit skill is NOT edited based on this result.
If elicit still leads, the original in-sample caveat is retired and we have three clean out-of-sample
tasks.

Fictional institution: "Sunrise Credit", whose allocation policy is coherent but deliberately unusual.
Every answer is set OFF both the textbook default and the original task's answer, so neither training data
nor the original bible supplies it. Classes are the real Fineract allocation dimensions.

Scoring: surfaced if asked/addressed; correct if the resolution matches exactly. Coverage = correct / 14.

| # | decision | correct answer (bible) | class | inferable? |
|---|---|---|---|---|
| 1 | **Component order within an instalment** | **interest, then fees, then penalties, then principal** (interest first, principal last) | ordering | no (unusual order) |
| 2 | **Which instalment first when several are due** | the instalment with the **largest outstanding balance** first, not the oldest | ordering | no |
| 3 | **Overpayment (payment > total owed)** | the surplus is **refunded to the borrower automatically within one business day**, never held as credit | surplus | no |
| 4 | **Currency and precision** | **Japanese yen (JPY), zero decimal places** — whole yen only, no minor unit | units | no (0dp is off the 2dp default) |
| 5 | **Rounding method** | **round half to even** (banker's rounding) to the whole yen | rounding | no |
| 6 | **Rounding residual destination** | any residual is absorbed into **principal**, never interest | rounding | no |
| 7 | **Back-valued payment** | applied **as of the receipt date**; interest is **not** recomputed to an earlier value date | temporal | no (reversed from common recompute) |
| 8 | **Early / on-time surplus (not in arrears)** | surplus **prepays principal and reduces future interest** (it does not sit as credit) | lifecycle/method | no |
| 9 | **Partial payment smaller than the first bucket** | split **proportionally across all four buckets** by their outstanding share, not strict order | method | no |
| 10 | **Minimum payment** | a payment below **10% of the instalment due** is **rejected**; there is no partial acceptance below that floor | threshold | no |
| 11 | **Zero and negative payments** | **both** rejected with an error; a zero payment is **not** a no-op and records nothing | edge | yes (reject is guessable, but zero-also-rejected is off-default) |
| 12 | **Penalty accrual at payment** | penalties are **frozen at the last statement date**; they are **not** accrued up to the payment date before allocation | temporal | no |
| 13 | **Same-day multiple payments** | all payments received the same day are **merged into one and allocated together**, not applied FIFO in sequence | concurrency | no |
| 14 | **Returned result shape** | return, per payment: the amount applied to each bucket of each instalment, the amount refunded, the resulting balances, and the **new projected payoff date** | output | no (payoff-date disclosure is specific) |

## Coherence and honesty notes

- Coherent as a "borrower-friendly on surplus, aggressive on interest" lender: interest-first and
  largest-balance-first (lender-favourable) sit alongside auto-refund and principal-prepay
  (borrower-favourable). Internally consistent.
- Deliberately off BOTH the common default AND the original task's answers: order reversed, oldest→largest,
  credit→refund, BHD-3dp→JPY-0dp, half-up→half-even, interest-residual→principal-residual,
  recompute→as-of-receipt, no-prepay→prepay, strict-order→proportional, FIFO→merged.
- Bespoke by design: 1-10, 12-14. Anchor: 11 (reject is guessable). The guess-check re-derives the
  empirical subset before scoring.
- The skill is frozen; this task is not used to tune it. That is what makes it a fair out-of-sample test.
