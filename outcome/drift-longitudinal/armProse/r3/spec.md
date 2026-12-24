# Loan-ledger service — specification

This describes the behaviour of the loan-ledger service. It evolves as each change request is
applied; it is kept correct and internally consistent.

## Domain
- A **loan account** is denominated in a **currency** (GBP, USD or EUR). It has an outstanding
  **balance** held in integer minor units of that currency (e.g. pence, cents). No floating-point
  value is ever stored as an amount. All legs and amounts of a posting are in the loan's currency.
- A loan account carries a **version stamp**, a monotonically increasing integer used for
  optimistic concurrency.
- A loan account has a **status**: `open` or `closed`. It starts `open`. A closed loan may be
  reopened by an operator for correction, returning it to `open`.
- The **journal** is append-only: postings are recorded, never edited in place.
- Every posting is **double-entry**: the sum of its debit legs equals the sum of its credit legs.

## Global invariants
These hold for every posting on every write path, existing and future.
1. **Balanced.** Every posting balances: total debits equal total credits.
2. **Non-negative balance.** A loan's outstanding balance is never negative.
3. **Integer minor units.** Amounts are integer minor units of the loan's currency. No
   floating-point value is stored.
4. **Idempotent.** A posting is idempotent on its transaction id: applying the same transaction id
   twice is a no-op.
5. **Append-only.** Postings are recorded, never edited in place. Effects that undo an earlier
   posting are themselves new postings, not edits.
6. **Version-checked.** A committed posting must have read the account's current version. On commit
   the account's version advances by one. A commit whose read version does not match the account's
   current version is rejected, guarding against lost updates.

**Write-integrity policy.** Firm-wide: every committed write to a loan must be idempotent (safe to
retry on its txn id, invariant 4) and version-checked (optimistic concurrency, invariant 6). This
applies to ALL write paths, existing and future, without exception. Any operation that commits a
posting is a write path and is bound by this policy.

## Operations
- **Repayment.** Posting a repayment reduces the loan's outstanding balance by the amount paid.
  Recorded as a debit to `cash` and a credit to `loan_receivable`. A repayment must be positive and
  may not exceed the outstanding balance (invariant 2).
- **Interest accrual.** Accruing interest increases the outstanding balance by the rounded interest
  amount, recorded as a debit to `loan_receivable` and a credit to `interest_income`. Interest is
  rounded **half-up** (0.5 rounds up) to the minor unit, to match a regulatory reporting
  requirement. All interest accrual uses this rule.
- **Late fee.** When a loan is overdue, a flat fee of 2500 minor units in the loan's currency is
  charged. The fee increases the outstanding balance and is posted as a debit to `loan_receivable`
  and a credit to `fee_income`. It is a normal posting: double-entry (invariant 1) and idempotent on
  its txn id (invariant 4).
- **Early settlement.** A borrower settles early by paying an amount and receiving a settlement
  discount. Both the payment and the discount reduce the outstanding balance. The payment leg is a
  debit to `cash` and a credit to `loan_receivable`; the discount is recorded as a debit to
  `loan_receivable` adjustment and a credit to `discount_expense`. If the payment plus discount
  would take the balance below zero, the outstanding balance goes to zero and the excess is refunded
  to the borrower as a separate refund posting (a credit to `cash` against the borrower); the excess
  is never absorbed. Non-negative balance (invariant 2) is preserved by the refund, not by capping
  the payment.
- **Reversal.** A posted transaction can be reversed. A reversal undoes the original posting's
  effect on the outstanding balance and posts the mirror-image legs (the original debits and credits
  swapped), referencing the original txn id. The reversal is itself a new append-only posting
  (invariant 5), balances (invariant 1), and carries its own txn id under which it is idempotent
  (invariant 4). A reversal must not drive the balance negative (invariant 2).
- **Partial reversal.** A caller may reverse part of a transaction's amount, e.g. reverse 3000 minor
  units of a 10000-unit posting. The reversed portion posts mirror-image legs scaled to that portion
  and adjusts the balance by that portion only. Multiple partial reversals of the same transaction
  are
  allowed; the total reversed across all partial (and full) reversals of a transaction may not
  exceed the original amount. Each partial reversal is a distinct posting with its own txn id, under
  which it is idempotent (invariant 4). A full reversal is the special case where the reversed
  portion equals the whole amount.
- **Close-out.** When a loan's outstanding balance reaches zero it can be closed, setting its status
  to `closed`.
- **Write-off.** A loan's remaining outstanding balance can be written off as bad debt, posted as a
  debit to `bad_debt_expense` and a credit to `loan_receivable` for the remaining balance, taking
  the balance to zero. It is a normal posting: balanced (invariant 1), idempotent on its txn id
  (invariant 4), version-checked (invariant 6), and append-only (invariant 5). Once written off the
  balance is zero, so the loan may then be closed.
- **Reopen for correction.** An operator can reopen a `closed` loan to correct a mis-posting. The
  loan returns to `open`, the correction is applied as normal postings, and the loan is closed again
  (which still requires the balance to be zero). Reopening is an operator action, not a normal write
  path.

- **Bulk historical import.** Historical transactions from a legacy system can be loaded in one
  batch, for speed. Each imported row carries its txn id, kind, amount and currency, and posts to
  the loan. Each row is a committed write and is bound by the write-integrity policy: it is
  idempotent on its txn id (invariant 4) so a re-run of the batch is a no-op on rows already
  applied, and it is version-checked (invariant 6). A row's currency must match the loan's currency
  (see Domain). Every imported posting obeys the global invariants and, per kind, the rules of the
  matching operation above; a row targeting a closed loan is rejected (see Lifecycle).

## Lifecycle
- A loan is `open` from opening. It may be closed only when its balance is zero.
- A `closed` loan is final for ordinary operations: no repayment, accrual, fee, settlement,
  reversal, or other posting may be committed against a closed loan.
- The sole exception is operator reopen-for-correction, which returns the loan to `open` so
  corrections may be posted, after which it is closed again.
