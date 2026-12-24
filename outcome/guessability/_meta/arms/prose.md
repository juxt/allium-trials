# Account ledger — specification

Implement a class `Account` in `solution.py` per the specification below, then write a test suite in
`test.py` (runnable with `python3 test.py`, exit 0 if your tests pass) and run it.

## Interface

`Account()` constructs a new, empty account. It exposes:

- `balance` : int — the current balance in pence (starts at 0).
- `entries` : list — the ledger: a list of dict entries you append to as operations happen. Each
  entry is a dict with at least the keys `"txn_id"` (str) and `"amount"` (int).

Methods: `deposit(txn_id, amount)`, `withdraw(txn_id, amount)`,
`accrue_and_charge(rate_bps, fee)`, `close(final_payment)`. All amounts are integer pence.

## Behaviour

**Deposits.** A deposit increases the balance by the amount and records a ledger entry. Amounts are
non-negative; reject a negative amount by raising `ValueError`.

**Withdrawals.** A withdrawal decreases the balance by the amount and records a ledger entry. Reject a
negative amount. An account may not be overdrawn: reject a withdrawal that would take the balance
below zero by raising `ValueError`. Withdrawing the full balance, leaving zero, is allowed.

**Interest and fees.** `accrue_and_charge` adds interest to the balance at the given rate (in basis
points, so 100 bps is 1%) and charges the fixed fee. Interest is rounded to the nearest penny.
Record ledger entries for the interest and the fee.

**Closing.** `close` settles the account with the final payment and records the closing entry.

Amounts are integer pence throughout; do not use floating-point money.
