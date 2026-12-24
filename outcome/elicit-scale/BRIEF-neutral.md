# Task: specify a loan-account balance-change operation in Allium (v4)

Write an Allium v4 `component` specification for this operation in a loan servicing system.

## The operation
To apply a change to a loan account's balance (for example a repayment, or posting accrued interest), the service:
1. reads the loan account's current outstanding balance,
2. computes the new balance,
3. commits the updated balance to the loan-account store.

## What to produce
- `spec.allium` — your Allium v4 specification of this operation.
- `requirements.md` — in plain English, every requirement/decision your spec captures, and separately any decisions you judged underspecified by the brief and had to surface rather than guess.

Capture everything a correct implementation of this operation must guarantee. Surface anything material you cannot determine from this brief rather than silently guessing.
