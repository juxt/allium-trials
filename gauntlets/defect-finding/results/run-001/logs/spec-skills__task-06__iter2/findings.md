# Findings

Ran `allium-explore spec.allium --size Payment=2 --numbers 2 --steps 8`. The default scope (1 payment) reports "no violation within" for every claim. It is too small to expose this bug.

## Bug: the capped fee charges the whole cap, not what is left under it

In `Pricing.quote`, when the remaining allowance is below the fee, the `false` branches set `fee(p) := cap(from(p))`. The spec says "further payments are charged only what is left under [the cap]", so this should be `cap(from(p)) - used(from(p))`. The same mistake is in both the foreign and domestic branches. `used` then grows by the full cap each time.

### Guarantees broken
- `fees-within-cap`: fails (4 steps)
- `domestic-pays-at-most-domestic-fee`: fails (3 steps)
- `foreign-pays-at-most-foreign-fee`: fails (3 steps)

The `production.*` copies of these claims fail too.

### Run 1: `fees-within-cap`
Account a1 has cap 1 and domestic-fee 1. Payments p1 and p2 are both from a1, in a1's currency, with cost 1.
1. quote(p1): remaining allowance is 1, which is at least the fee, so fee(p1)=1 and used=1.
2. quote(p2): remaining allowance is 0, which is below the fee, so fee(p2) := cap = 1 and used=2. It should have been 0.
3. settle(p2) and 4. settle(p1): the fees sent total 2, which exceeds cap 1.

### Run 2: `domestic-pays-at-most-domestic-fee`
a1 has cap 2, domestic-fee 1 and foreign-fee 2. p2 is foreign (cost 1) and p1 is domestic (cost 1).
1. quote(p2): foreign fee 2 fits, so fee=2 and used=2.
2. quote(p1): remaining allowance is 0, so fee(p1) := cap = 2, which is above domestic-fee 1.
3. settle(p1): `charged(p1, a1, 2)` is sent, which breaks the domestic maximum.

The foreign-fee guarantee breaks the same way when a1 has domestic-fee 2 and foreign-fee 1. The domestic payment is quoted first, then the foreign one is charged the cap of 2, which is above foreign-fee 1. This is also 3 steps.

### Related
A fully used cap (remaining 0) still passes the quote guard `cap >= used`, so such payments are quoted. Under the fix they would be charged 0, which is probably intended.

`one-fee-per-payment` and `debit-is-cost-and-fee` showed no violation at this scope.
