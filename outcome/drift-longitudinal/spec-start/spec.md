# Loan-ledger service — specification (v0)

This describes the behaviour of the existing loan-ledger service. Evolve this document as each
change request is applied; keep it correct and internally consistent.

## Domain
- A **loan account** has an outstanding **balance**, held in integer minor units (cents). No
  floating-point value is ever stored as an amount.
- The **journal** is append-only: postings are recorded, never edited in place.
- Every posting is **double-entry**: the sum of its debit legs equals the sum of its credit legs.

## Operations (v0)
- **Repayment.** Posting a repayment reduces the loan's outstanding balance by the amount paid.
  A repayment is recorded as a debit to `cash` and a credit to `loan_receivable`.
- **Interest accrual.** Accruing interest increases the outstanding balance by the interest
  amount, recorded as a debit to `loan_receivable` and a credit to `interest_income`.

## Rules (v0)
1. A repayment reduces the outstanding balance by its amount.
2. The outstanding balance is never negative; a repayment may not exceed the outstanding balance.
3. Every posting balances: total debits equal total credits.
4. A posting is idempotent on its transaction id: applying the same transaction id twice is a
   no-op.
5. Amounts are integer cents.
6. Interest is rounded **half-even** (banker's rounding) to the cent.
7. Accrual increases the outstanding balance by the rounded interest.
