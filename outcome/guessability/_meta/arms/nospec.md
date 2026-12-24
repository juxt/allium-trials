# Build a small account ledger

Implement a class `Account` in `solution.py` with the interface below, then write a test suite in
`test.py` (runnable with `python3 test.py`, exit 0 if your tests pass) and run it.

## Interface

`Account()` constructs a new, empty account. It exposes:

- `balance` : int — the current balance in pence (starts at 0).
- `entries` : list — the ledger: a list of dict entries you append to as operations happen. Each
  entry is a dict with at least the keys `"txn_id"` (str) and `"amount"` (int).

Methods:

- `deposit(txn_id: str, amount: int)` — record a deposit into the account.
- `withdraw(txn_id: str, amount: int)` — record a withdrawal from the account.
- `accrue_and_charge(rate_bps: int, fee: int)` — accrue interest at `rate_bps` basis points
  (100 bps = 1%) and charge a fixed `fee` (in pence).
- `close(final_payment: int)` — close the account with a final settlement payment.

All amounts are integer pence. Use whatever behaviour you judge sensible for a bank account ledger.
