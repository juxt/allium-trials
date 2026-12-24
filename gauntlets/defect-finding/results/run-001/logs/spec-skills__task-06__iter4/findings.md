# Findings

Checked with `allium-explore spec.allium --no-cache --scope thorough --steps 10 --numbers 3`. The default derived scope (1 payment) shows nothing. The `thorough` scope gives counterexamples for four claims, all in `Pricing.quote`.

## Root cause
When the remaining allowance (`cap - used`) is below the applicable fee, `quote` sets `fee(p) := cap(from(p))`. That is the whole cap, not the remainder `cap - used`. The `else` branch is wrong in both the domestic and the foreign case. `used` is then increased by that over-large fee.

## Bugs

1. **`fees-within-cap`** (fails, 4 steps). Instance: account a1 with cap 1, domestic-fee 1, foreign-fee 1; payments p1 and p2 are both domestic.
   1. quote(p1): remaining 1 >= 1, so fee 1 and used 1.
   2. quote(p2): remaining 0 < 1, so fee := cap = 1 and used 2.
   3. settle(p2) and settle(p1) each send a fee of 1.

   Total fees on a1 are 2, which is more than the cap of 1. The spec says further payments are charged only what is left under the cap, which here is 0.

2. **`domestic-pays-at-most-domestic-fee`** (fails, 3 steps). Instance: cap 3, domestic-fee 2, both payments domestic.
   1. quote(p1): fee 2 and used 2.
   2. quote(p2): remaining 1 < 2, so fee := cap = 3.
   3. settle(p2) sends `charged(p2, a1, 3)`.

   A domestic payment is charged 3, which is more than the domestic fee of 2.

3. **`foreign-pays-at-most-foreign-fee`** (fails, 3 steps). Instance: cap 2, domestic-fee 2, foreign-fee 1; p1 is domestic and p2 is foreign.
   1. quote(p1): fee 2 and used 2.
   2. quote(p2): remaining 0 < 1, so fee := cap = 2.
   3. settle(p2) charges a foreign payment 2, which is more than the foreign fee of 1.

4. The same fault breaks the `production.*` copies of claims 1–3 on `Bank`, which satisfies `Charging` through `Pricing`.

## Not found
`one-fee-per-payment` and `debit-is-cost-and-fee` show "no violation within" the scope. That is not a proof. The tool left proof obligations open for both.
