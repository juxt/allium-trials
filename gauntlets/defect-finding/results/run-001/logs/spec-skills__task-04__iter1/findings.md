# Findings

## 1. Fee cap can be exceeded: fee is fixed at `quote`, but `used` is only updated at `settle`

**Guarantee broken:** `fees-within-cap` (`Charging`; stated for `Pricing`, and for `Bank` as `production.fees-within-cap`): the fees an account pays never exceed `cap(a)`.

**Cause:** `quote` computes `fee(p)` from `cap - used`, but `used` only grows in `settle`. Several payments from one account can be quoted while `used` is still 0. Each then gets a full fee. `settle` adds the stored `fee(p)` to `used` without re-checking it against the remaining cap.

**Run** (confirmed by `allium-explore`, shortest counterexample, 4 steps):
Account a1 has cap 1, domestic-fee 1 and foreign-fee 1. Payments p1 and p2 are both from a1, in a1's own currency, with cost 1.
1. `quote(p1)`: used = 0, so fee(p1) = 1, stage quoted.
2. `quote(p2)`: used is still 0, so fee(p2) = 1, stage quoted.
3. `settle(p2)`: sends fee 1 and debit 2; used = 1.
4. `settle(p1)`: sends fee 1 and debit 2; used = 2.

a1 has paid fees of 2 against a cap of 1. The same run breaks the spec's own statement that further payments are charged only what is left under the cap.

**Fix:** compute the fee at `settle` from the current `used`, or reserve the fee in `used` at `quote`.

## Other guarantees
`one-fee-per-payment`, both fee-ceiling guarantees (domestic and foreign) and `debit-is-cost-and-fee` showed no violation within the scope searched (2 of each type, numbers up to 3, 8 steps). They were not proved for every size.
