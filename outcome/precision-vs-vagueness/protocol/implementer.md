# Implementer (fresh — you did not write the spec)

Implement the early-settlement feature in `ledger.py` (start from the existing code there; modify
it). Conform to the specification you are given (`spec.md` or `spec.allium` in your run dir). If you
are given no spec, implement the feature described in `ticket.md` to a professional standard.

Required API (implement exactly this method; behaviour comes from the spec):
    Ledger().settle_early(loan_id, payment_cents, discount_cents, txn_id)
Amounts are integer pence; errors raise ValueError. GL account names available for legs:
cash, loan_receivable, discount_expense, borrower_refund.

You MAY run the code to confirm it executes, but do NOT write a behavioural/acceptance test suite.
Deliverable: the updated `ledger.py`. Final message: any point where the spec was unclear and how
you resolved it.
