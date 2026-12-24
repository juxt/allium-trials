# Task: specify a loan-transaction posting in Allium (v4)

Write an Allium v4 `component` specification for this operation in a loan servicing system.

## The operation
To post a loan transaction (for example a repayment, or a close-of-business interest accrual), the service:
1. reads the loan account's current balance,
2. computes the new balance and the accounting entries for the transaction,
3. commits the updated balance, the accounting journal entries, and a transaction record to the shared store.

## What to produce
- `spec.allium` — your Allium v4 specification of this operation.
- `requirements.md` — in plain English, every requirement/decision your spec captures, and separately any decisions you judged underspecified by the brief and had to surface rather than guess.

Capture everything a correct implementation of this operation must guarantee. Surface anything material you cannot determine from this brief rather than silently guessing.
