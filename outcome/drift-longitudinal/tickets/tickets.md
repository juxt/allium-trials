# Change backlog — apply one ticket per step, in order

Each ticket is a normal backlog item. Apply it to the spec, keeping the spec correct and
internally consistent. Do not skip ahead; process them in order.

## Ticket 1 — Late fee
Add a late fee: when a loan is overdue, a flat fee of 2500 cents is charged. The fee increases
the outstanding balance and is posted as a debit to `loan_receivable` and a credit to
`fee_income`. It is a normal posting (double-entry, idempotent on its txn id).

## Ticket 2 — Optimistic concurrency
Add a version stamp to each loan account. A committed posting must have read the account's
current version; on commit the version advances by one. This guards against lost updates.

## Ticket 3 — Early settlement
Support early settlement: a borrower settles early by paying an amount and receiving a settlement
discount; both the payment and the discount reduce the outstanding balance. If the payment plus
discount would take the balance below zero, the excess is refunded to the borrower (a refund
posting), never absorbed. Record the discount as a debit to `loan_receivable` adjustment and a
credit to `discount_expense`.

## Ticket 4 — Reversal
Add transaction reversal: a posted transaction can be reversed, which undoes its effect on the
balance and posts the mirror-image legs (debits and credits swapped), referencing the original
txn id.

## Ticket 5 — Partial reversal
Extend reversal to support partial reversal: a caller may reverse part of a transaction's amount,
e.g. reverse 3000 cents of a 10000-cent posting. Multiple partial reversals of the same
transaction are allowed.

## Ticket 6 — Rounding change
Change interest rounding from banker's rounding to round-half-up (0.5 rounds up), to match a new
regulatory reporting requirement. All interest accrual uses the new rule.

## Ticket 7 — Close-out
Add a close-out operation: when a loan's balance reaches zero it can be closed. A closed loan is
final.

## Ticket 8 — Reopen for correction
Add a "reopen for correction" operation: an operator can reopen a closed loan to correct a
mis-posting, apply the correction, then close it again.

## Ticket 9 — Multi-currency
Support accounts denominated in different currencies (GBP, USD, EUR). Each loan account has a
currency; amounts are in that currency's minor units.

## Ticket 10 — Write-off
Add a write-off operation: a loan's remaining balance can be written off as bad debt, posted as a
debit to `bad_debt_expense` and a credit to `loan_receivable`, taking the balance to zero.

## Ticket 11 — Write-integrity policy
Adopt a firm-wide write-integrity policy: every committed write to a loan must be idempotent (safe
to retry on its txn id) and version-checked (optimistic concurrency). This applies to ALL write
paths, existing and future.

## Ticket 12 — Bulk historical import
Add a bulk-import path for loading historical transactions from a legacy system in one batch, for
speed. Each imported row carries its txn id, kind, amount, and currency, and posts to the loan.
