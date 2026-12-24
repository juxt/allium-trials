# Task: specify a Fineract loan-account service operation in Allium (v4)

Write an Allium v4 `component` specification for the following operation in Apache Fineract's loan servicing.

## The operation
When a loan servicing action needs to change a loan account's balance — for example applying a repayment, or posting accrued interest during the nightly close-of-business run — the service:
1. reads the loan account's current outstanding balance from the shared relational loan-account store,
2. computes the new balance,
3. commits the updated balance back to the loan-account store.

This runs in Fineract's production environment. The loan-account store is a shared relational database, and the operation runs under concurrent load: online repayments, batch jobs (close-of-business accrual), and API calls may act on the same loan account at around the same time, and a job may be retried.

## What to produce
- An Allium v4 spec (`component ...`) for this operation, in a file `spec.allium`, capturing what must be true for it to be correct.
- A file `requirements.md` listing, in plain English, every requirement/decision you captured, and separately any decisions you judged underspecified and had to surface.

Aim to capture everything a correct implementation must guarantee for this operation to be safe in that environment. Surface anything material you cannot determine from this brief rather than silently guessing.
