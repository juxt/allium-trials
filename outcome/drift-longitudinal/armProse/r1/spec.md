# Loan-ledger service — specification

This describes the behaviour of the loan-ledger service. It evolves as each change request is
applied; it is kept correct and internally consistent.

## Domain
- A **loan account** has a **currency**, one of GBP, USD or EUR, fixed when the account is opened.
- A **loan account** has an outstanding **balance**, held in integer minor units of the account's
  currency (for example pence for GBP, cents for USD or EUR). No floating-point value is ever
  stored as an amount. All amounts posted to an account are in that account's currency and minor
  units; postings do not mix currencies.
- A **loan account** has a **version stamp**, a non-negative integer that advances by one on
  every committed posting to that account. It is used for optimistic concurrency control.
- A **loan account** has a **status**: `open` or `closed`. It starts `open`. Postings are accepted
  only against an `open` account. A `closed` account can be reopened by an operator for correction,
  which returns it to `open`.
- The **journal** is append-only: postings are recorded, never edited in place.
- Every posting is **double-entry**: the sum of its debit legs equals the sum of its credit legs.

## Operations
- **Repayment.** Posting a repayment reduces the loan's outstanding balance by the amount paid.
  A repayment is recorded as a debit to `cash` and a credit to `loan_receivable`.
- **Interest accrual.** Accruing interest increases the outstanding balance by the interest
  amount, recorded as a debit to `loan_receivable` and a credit to `interest_income`.
- **Late fee.** When a loan is overdue, a flat fee of 2500 minor units of the account's currency is
  charged. The fee increases the outstanding balance and is posted as a debit to `loan_receivable`
  and a credit to `fee_income`. It is a normal posting: double-entry and idempotent on its
  transaction id.
- **Early settlement.** A borrower settles early by paying an amount and receiving a settlement
  discount. Both the payment and the discount reduce the outstanding balance. The payment is
  posted as in a repayment (debit `cash`, credit `loan_receivable`). The discount is posted as a
  debit to `discount_expense` and a credit to `loan_receivable`. (Reducing the outstanding balance
  is a credit to `loan_receivable`; the discount's offsetting debit falls on `discount_expense`.)
  If the payment plus discount
  would take the balance below zero, the excess is refunded to the borrower as a separate refund
  posting; it is never absorbed. The refund is posted as a debit to `loan_receivable` and a credit
  to `cash`, and it takes the outstanding balance no lower than zero.
- **Reversal.** A posted transaction can be reversed, in full or in part. A full reversal undoes
  the original posting's whole effect on the outstanding balance and posts the mirror-image legs:
  every debit becomes a credit and every credit becomes a debit, for the original amounts. A
  partial reversal reverses only part of the original amount, for example reversing 3000 minor units
  of a 10000-unit posting; its mirror legs carry the partial amount. Each reversal references the
  original transaction id and carries its own transaction id. Multiple partial reversals of the
  same transaction are allowed, provided the reversed amounts never exceed the original amount in
  total. A reversal is itself a normal posting: it balances and is idempotent on its own
  transaction id. Reversing a posting that increased the balance decreases it, and vice versa.
- **Close-out.** When a loan's outstanding balance reaches zero, the loan can be closed. A closed
  loan accepts no further postings while closed.
- **Reopen for correction.** An operator can reopen a closed loan to correct a mis-posting. Reopen
  sets the status back to `open`, the correction (a normal posting or a reversal) is applied, and
  the loan is then closed again. Reopen is the only way a closed loan changes; ordinary callers
  cannot post to a closed loan without an operator first reopening it.
- **Write-off.** A loan's remaining outstanding balance can be written off as bad debt. The
  write-off is posted as a debit to `bad_debt_expense` and a credit to `loan_receivable` for the
  remaining balance, taking the outstanding balance to zero. It is a normal posting: double-entry
  and idempotent on its transaction id. After write-off the balance is zero, so the loan may be
  closed.
- **Bulk historical import.** Historical transactions from a legacy system can be loaded in one
  batch, for speed. Each imported row carries its transaction id, kind, amount and currency, and
  posts to the loan. Each imported row is a committed write and obeys the same rules as its
  equivalent single posting: double-entry, integer minor units in the account's currency, and the
  write-integrity policy (idempotent on its transaction id and version-checked; Rule 15). The batch
  is a convenience for throughput, not an exemption: a row that would be rejected as a single
  posting is rejected in the batch too.

## Rules
1. A repayment reduces the outstanding balance by its amount.
2. The outstanding balance is never negative. A plain repayment may not exceed the outstanding
   balance. (Early settlement is the one path that may tender more than is owed; see Rule 10, where
   the excess is refunded rather than driving the balance negative.)
3. Every posting balances: total debits equal total credits.
4. A posting is idempotent on its transaction id: applying the same transaction id twice is a
   no-op.
5. Amounts are integer minor units of the account's currency (GBP, USD or EUR). All legs of a
   posting are in the account's currency; postings never mix currencies.
6. Interest is rounded **half-up** (0.5 rounds up) to the minor unit, to meet a regulatory
   reporting requirement. This supersedes the earlier half-even (banker's) rounding; all interest
   accrual uses half-up.
7. Accrual increases the outstanding balance by the rounded interest.
8. A late fee of 2500 minor units charged on an overdue loan increases the outstanding balance by
   2500.
9. **Optimistic concurrency.** A posting is committed against the account version the caller read.
   On commit, the account's version stamp advances by one. If the account's current version no
   longer matches the version the caller read, the commit is rejected; the caller must re-read and
   retry. This guards against lost updates.
10. **Early settlement.** Payment and discount together reduce the outstanding balance. Any excess
    beyond what is owed is refunded to the borrower and never absorbed. After early settlement the
    outstanding balance is exactly zero and never negative.
11. **Reversal.** A reversal mirrors the legs of the original posting (debits and credits swapped)
    and undoes its balance effect, referencing the original transaction id. A reversal may be full
    or partial. Partial reversals reverse part of the original amount; multiple partial reversals of
    one transaction are allowed, and their reversed amounts must not exceed the original amount in
    total. A reversal balances and is idempotent on its own transaction id. A reversal may not drive
    the outstanding balance negative (Rule 2 still holds); if it would, it is rejected.
12. **Close-out.** A loan may be closed only when its outstanding balance is zero. While `closed`,
    no posting is accepted against the account.
13. **Reopen for correction.** An operator may reopen a `closed` loan, returning its status to
    `open`, to correct a mis-posting. The correction is a normal posting or a reversal and obeys all
    other rules. Once corrected, the loan is closed again (which still requires a zero balance).
    Reopen is operator-only; ordinary callers cannot post to a closed loan.
14. **Write-off.** A write-off posts the remaining outstanding balance as a debit to
    `bad_debt_expense` and a credit to `loan_receivable`, taking the balance to exactly zero. It
    balances and is idempotent on its transaction id, and never drives the balance negative.
15. **Write-integrity policy.** Every committed write to a loan is both idempotent (safe to retry on
    its transaction id) and version-checked (optimistic concurrency, Rule 9). This applies to ALL
    write paths, existing and future: repayment, accrual, late fee, early settlement (payment,
    discount and refund), reversal, close-out, reopen for correction and write-off. A write that is
    not both idempotent on its transaction id and committed against the account's current version is
    rejected. Rules 4 and 9 are the concrete statements of this policy for individual postings.
16. **Bulk historical import.** A batch import loads legacy transactions in one pass. Each row
    (transaction id, kind, amount, currency) posts to the loan under the same rules as the
    equivalent single posting, including double-entry (Rule 3), integer minor units in the account's
    currency (Rule 5) and the write-integrity policy (Rule 15). The batch grants no exemptions; a
    row that would be rejected on its own is rejected in the batch.

