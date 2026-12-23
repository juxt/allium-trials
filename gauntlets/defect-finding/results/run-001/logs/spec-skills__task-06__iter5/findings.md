# Findings

## Bug: partial-cap fee charges the whole cap, not the remainder (`Pricing.quote`)

In `quote`, when `cap - used < fee`, the code sets `fee(p) := cap(from(p))`. The spec says the payment is "charged only what is left under" the cap, so it should be `cap - used`. This breaks three guarantees:

- `fees-within-cap`
- `domestic-pays-at-most-domestic-fee`
- `foreign-pays-at-most-foreign-fee`

**Run for `fees-within-cap`** (the checker found it in 4 steps with Payment=2, numbers up to 3):
1. Account a with cap 3, domestic-fee 2 and ccy c. Payments p1 and p2 are both from a, both in currency c.
2. `quote(p1)`: remaining is 3 and the fee is 2, so fee(p1)=2 and used=2.
3. `quote(p2)`: remaining is 1, which is less than 2, so fee(p2) := cap = 3.
4. `settle(p1)` and `settle(p2)`: the fees sent total 5, which is more than cap 3.

**Run for the fee-maximum guarantees** (3 steps): use the same setup as above. `quote(p1)`, `quote(p2)`, then `settle(p2)` sends a fee of 3 against a domestic maximum of 2. The foreign case is the same with a payment in a currency other than the account's.

**Checker output:** with `--size Payment=2 --numbers 3 --steps 8` it printed `fails` for these three claims and for their `production.*` copies. The default scope (one payment) printed only "no violation within", which is too small to reach this.

**Suggested fix:** `fee(p) := cap - used` in both false branches.
