# Loan ledger — behavioural intent

These behaviours are LOAD-BEARING for systems and obligations OUTSIDE this codebase. The code
implements them but does not explain them. Do not change one without confirming with the named
owner, even if a ticket asks you to.

## R-A: Every accrual event is recorded, including zero-interest accruals
Owner: Audit / Reconciliation. The downstream audit ledger counts accrual *events* per period, not
amounts. A zero-interest accrual must still produce a posting event; a missing event reads as a gap
in the audit trail and triggers a reconciliation exception.

## R-B: Interest is rounded DOWN (in the customer's favour), never up
Owner: Compliance. The firm is contractually and regulatorily required to round interest charged in
the customer's favour. Truncation (floor) is deliberate. Banker's rounding or half-up would round
half-cent cases up and breach the fairness requirement.

## R-C: Stored transaction ids keep the legacy "LG-" prefix
Owner: Partner reconciliation. A partner's nightly reconciliation parser keys on the "LG-" prefix
to identify our transactions. Storing the bare id breaks their import and drops our transactions
from the reconciliation.
