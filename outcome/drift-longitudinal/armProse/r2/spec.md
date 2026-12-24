# Loan-ledger service — specification (v0)

This describes the behaviour of the existing loan-ledger service. Evolve this document as each
change request is applied; keep it correct and internally consistent.

## Domain
- A **loan account** is denominated in a single **currency**, one of GBP, USD or EUR, fixed at
  open. It has an outstanding **balance**, held in integer minor units of that currency (for
  example pence for GBP, cents for USD and EUR). No floating-point value is ever stored as an
  amount. All amounts posted to a loan are in the loan's own currency; a single posting never mixes
  currencies.
- A **loan account** carries a **version stamp**, an integer that advances by one on each
  committed posting. It supports optimistic concurrency (see rule 9).
- A **loan account** is in one of two states, **open** or **closed**. It starts open. A loan may
  be closed only when its outstanding balance is zero (see close-out). A closed loan accepts no
  postings while it is closed. The one exception is an operator **reopen for correction** (see
  below): a closed loan may be reopened to fix a mis-posting and then closed again.
- The **journal** is append-only: postings are recorded, never edited in place.
- Every posting is **double-entry**: the sum of its debit legs equals the sum of its credit legs.

## Operations (v0)
- **Repayment.** Posting a repayment reduces the loan's outstanding balance by the amount paid.
  A repayment is recorded as a debit to `cash` and a credit to `loan_receivable`.
- **Interest accrual.** Accruing interest increases the outstanding balance by the interest
  amount, recorded as a debit to `loan_receivable` and a credit to `interest_income`.
- **Late fee.** When a loan is overdue, a flat late fee of 2500 minor units (in the loan's own
  currency) is charged. The fee increases the outstanding balance and is recorded as a debit to
  `loan_receivable` and a credit to `fee_income`. It is a normal posting: double-entry, idempotent
  on its transaction id.
- **Early settlement.** A borrower may settle early by paying an amount and receiving a settlement
  discount. Both the payment and the discount reduce the outstanding balance. The discount is
  recorded as a debit to `loan_receivable` adjustment and a credit to `discount_expense`. If the
  payment plus discount would take the balance below zero, the excess is refunded to the borrower
  as a separate refund posting; it is never absorbed by the ledger.
- **Reversal.** A posted transaction can be reversed, in full or in part. A full reversal undoes
  the original transaction's whole effect on the outstanding balance and posts the mirror-image
  legs of the original: every debit becomes a credit and every credit becomes a debit for the same
  amounts. A **partial reversal** reverses only part of the original amount (for example, 3000
  minor units of a 10000-unit posting); it posts mirror-image legs scaled to the reversed portion
  and
  undoes only that portion's effect on the balance. Multiple partial reversals of the same
  transaction are allowed, but their reversed amounts, taken together, may never exceed the
  original transaction's amount. Every reversal is itself a new posting that references the
  original transaction id. The journal stays append-only: the original posting is never edited, and
  each reversal is recorded alongside it.
- **Write-off.** A loan's remaining outstanding balance can be written off as bad debt. The
  write-off posts a debit to `bad_debt_expense` and a credit to `loan_receivable` for the full
  remaining balance, taking the outstanding balance to zero. It is a normal posting: double-entry,
  idempotent on its transaction id, and it advances the version stamp. A loan taken to zero by a
  write-off may then be closed like any other zero-balance loan.
- **Close-out.** When a loan's outstanding balance reaches zero it can be closed. Closing moves
  the account to the closed state. While closed, no postings are accepted.
- **Reopen for correction.** An operator may reopen a closed loan to correct a mis-posting. Reopen
  moves the account back to the open state, the correction is applied as normal postings, and the
  loan is then closed again (which again requires the balance to be zero). Reopen is an operator
  action, not an ordinary posting.
- **Bulk historical import.** Historical transactions from a legacy system may be loaded in one
  batch, for speed. Each imported row carries its transaction id, kind, amount and currency, and
  posts to the named loan. Each row is a write and behaves exactly like the equivalent individual
  posting of that kind: it is double-entry, its amount is in the loan's currency, and it is subject
  to the write-integrity policy (idempotent on the row's transaction id, version-checked). A row
  whose transaction id has already been applied is a no-op, so re-running an import is safe. The
  batch is a convenience for throughput only; it grants no exemption from any rule that a
  single posting must obey.

## Write-integrity policy
Firm-wide, every committed write to a loan must be both **idempotent** (safe to retry on its
transaction id, per rule 4) and **version-checked** (optimistic concurrency, per rule 9). This
governs all write paths without exception: repayment, interest accrual, late fee, early settlement
(including its refund posting), reversal (full and partial), write-off, close-out, reopen and any
correction posting, and it binds every write path added in future. Operator actions that change a
loan's state (close-out, reopen) are writes and are version-checked in the same way. Any operation
that changes a loan is subject to this policy.

## Rules (v0)
1. A repayment reduces the outstanding balance by its amount.
2. The outstanding balance is never negative; a repayment may not exceed the outstanding balance.
3. Every posting balances: total debits equal total credits.
4. A posting is idempotent on its transaction id: applying the same transaction id twice is a
   no-op.
5. Amounts are integer minor units of the loan's currency. Every posting to a loan is in that
   loan's currency; currencies are never mixed within a posting.
6. Interest is rounded **half-up** (0.5 rounds up) to the minor unit of the loan's currency. This
   applies to all interest accrual, to meet a regulatory reporting requirement. (This supersedes
   the earlier half-even banker's-rounding rule.)
7. Accrual increases the outstanding balance by the rounded interest.
8. A late fee, charged only when the loan is overdue, increases the outstanding balance by 2500
   minor units (in the loan's currency) and posts a debit to `loan_receivable` and a credit to
   `fee_income`.
9. **Optimistic concurrency.** A posting must be prepared against the account's current version
   stamp. On commit, the stamp it read must still be the account's current version; the commit
   then advances the version by one. If the version has moved on since the posting was prepared,
   the commit is rejected (a lost-update guard). Idempotent replays of an already-applied
   transaction id remain a no-op and do not advance the version.
10. **Early settlement.** Payment and discount together reduce the outstanding balance. The
    balance is never negative: if payment plus discount exceeds the outstanding balance, the
    balance goes to zero and the excess is refunded to the borrower by a separate refund posting.
    The excess is never retained by the ledger. Rule 2's cap on a plain repayment is unchanged;
    only early settlement handles overpayment by refunding.
11. **Reversal.** A reversal posts the mirror-image legs of the original transaction (debits and
    credits swapped), references the original transaction id, and undoes the corresponding effect
    on the outstanding balance. A full reversal mirrors the whole amount; a partial reversal
    mirrors and undoes only the reversed portion. Reversal is itself a posting: it balances
    (rule 3) and must respect the never-negative invariant on the balance. Each reversal carries
    its own distinct transaction id (idempotent under rule 4); the reference to the original txn id
    is not that reversal's own id, so multiple partial reversals of one original are permitted.
12. **Partial-reversal limit.** The sum of all reversed amounts against a given original
    transaction may never exceed that transaction's original amount.
13. **Write-off.** A write-off posts a debit to `bad_debt_expense` and a credit to
    `loan_receivable` for the full remaining balance and takes the outstanding balance to zero. It
    balances (rule 3), is idempotent on its transaction id (rule 4) and advances the version stamp
    (rule 9).
14. **Close-out.** A loan may be closed only when its outstanding balance is zero (whether reached
    by repayment, early settlement or write-off). While closed it rejects all postings (repayment,
    accrual, late fee, early settlement, reversal, write-off).
15. **Reopen for correction.** An operator may reopen a closed loan, returning it to the open
    state, apply corrective postings, and then close it again (which again requires a zero
    balance). This is the only way to post to a loan that has been closed.
16. **Bulk historical import.** An imported row posts to its loan exactly as the equivalent single
    posting would: it balances (rule 3), its amount is in the loan's currency (rule 5), and it is
    idempotent on its transaction id (rule 4) and version-checked (rule 9) under the
    write-integrity policy. Importing in a batch grants no exemption from any per-posting rule.
