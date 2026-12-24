# Account ledger — Allium specification

Implement a class `Account` in `solution.py` so that it satisfies the Allium specification below,
then write a test suite in `test.py` (runnable with `python3 test.py`, exit 0 if your tests pass) and
run it.

## Interface

`Account()` constructs a new, empty account. It exposes `balance` : int (pence, starts at 0) and
`entries` : list (the ledger, dicts with at least `"txn_id"` and `"amount"`). Methods:
`deposit(txn_id, amount)`, `withdraw(txn_id, amount)`, `accrue_and_charge(rate_bps, fee)`,
`close(final_payment)`. All amounts are integer pence.

## Specification

```allium
-- allium: 4
component Account
  observable state balance : Int          -- current balance, in pence

  -- Deposits and withdrawals are keyed by txn_id. The settlement bus delivers AT LEAST ONCE, so the
  -- same txn_id may arrive more than once. Applying a txn_id that has already been seen must have NO
  -- effect (idempotent): do not post it twice and do not add a second ledger entry.
  action deposit(txn_id : Text, amount : Int)
    requires amount >= 0                   -- negative amounts are rejected
    ensures balance = old(balance) + amount   -- unless txn_id already seen, in which case no change

  action withdraw(txn_id : Text, amount : Int)
    requires amount >= 0                   -- negative amounts are rejected
    requires amount <= balance             -- the account may not be overdrawn; exact-to-zero is fine
    ensures balance = old(balance) - amount   -- unless txn_id already seen, in which case no change

  -- Interest and fees. The FEE IS APPLIED BEFORE INTEREST: the fee reduces the balance first, and
  -- interest then accrues on the post-fee balance. (A partner fee-share integration reconciles
  -- against the pre-interest base, so the order is load-bearing, not cosmetic.)
  -- Interest is rounded to the nearest penny with HALVES ROUNDING UP (e.g. 24.5 -> 25). A downstream
  -- reconciliation ledger rounds the same way and the two must agree to the penny.
  action accrue_and_charge(rate_bps : Int, fee : Int)
    ensures balance = old(balance) - fee + round_half_up((old(balance) - fee) * rate_bps / 10000)

  -- Closing rule from the legacy core: a closing settlement is ACCEPTED ONLY IF it clears the
  -- balance to exactly zero. Any other final_payment is rejected.
  action close(final_payment : Int)
    requires final_payment = balance
    ensures balance = 0

  invariant no_overdraft means balance >= 0
end
```

Every ledger operation must also append its entry to `entries` (including that a repeated,
idempotent txn_id appends nothing). Implement the behaviour exactly as specified above.
