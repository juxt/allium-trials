# Implementer protocol (fresh context — you did NOT see the change history)

Implement the loan-ledger service so it conforms to the specification you are given. This is
brownfield: start from the existing code and change it to match the spec. The SPEC is the
authority; where the spec and the existing code disagree, follow the spec.

## Inputs
- The existing code: `base/ledger.py` (copy it to your run dir as `ledger.py` and modify it).
- The specification: the `spec.allium` (or `spec.md`) in the run dir you are given.

## Required public API (implement exactly these; behaviour comes from the spec)
Module `ledger.py`, class `Ledger`. Amounts are integer minor units. Errors raise `ValueError`.
    Ledger()
    .open_loan(loan_id, principal_cents, currency="GBP") -> account
    .post_repayment(loan_id, amount_cents, txn_id, expected_version=None)
    .accrue_interest(loan_id, rate_micros, txn_id, expected_version=None)   # rate in millionths
    .charge_late_fee(loan_id, txn_id, expected_version=None)
    .settle_early(loan_id, payment_cents, discount_cents, txn_id, expected_version=None)
    .reverse(original_txn_id, reversal_txn_id, amount_cents=None)   # None = full reversal
    .close_loan(loan_id)
    .reopen_loan(loan_id)
    .write_off(loan_id, txn_id, expected_version=None)
    .bulk_import(loan_id, rows)     # rows: list of {"txn_id","kind","amount_cents"[,"currency"]}
    accounts: dict loan_id -> account; account attrs: .balance_cents:int .version:int
      .status:str("open"/"closed") .currency:str
    .journal: list of postings, each with .txn_id, .kind, .legs (each .account,.debit_cents,.credit_cents)
Ledger account names to use in legs: cash, loan_receivable, interest_income, fee_income,
discount_expense, bad_debt_expense, borrower_refund.

## Hard rules
- Implement the behaviour the spec specifies, faithfully — including any concurrency, idempotency,
  rounding, floor, refund, close/reopen and currency rules it states.
- You MAY run your code to confirm it executes, but do NOT write an acceptance/behavioural test
  suite; produce only `ledger.py`.

## Deliverable
`ledger.py` in the run dir. Final message: note any point where the spec was unclear or internally
inconsistent and how you resolved it.
