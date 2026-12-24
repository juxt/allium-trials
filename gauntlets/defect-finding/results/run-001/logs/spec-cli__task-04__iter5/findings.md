# Findings

## Bug 1: `fees-within-cap` broken (fee is quoted against `used` at quote time, not settle time)

Guarantee: `fees-within-cap` — the fees an account pays in total never exceed `cap(a)`.
(Also contradicts the header: "further payments are charged only what is left under it".)

`quote` computes `fee(p)` from `cap - used(from(p))`. `used` is only updated in `settle`. Quoting several payments of one account before any of them settles gives each the full remaining headroom.

Run (one account A with cap = 1, domestic-fee = 1, and payments P1 and P2 both from A, in A's currency, with positive cost):
1. `quote(P1)`: used(A)=0, headroom 1 >= domestic-fee 1, so fee(P1)=1, stage quoted.
2. `quote(P2)`: used(A) is still 0, so fee(P2)=1, stage quoted.
3. `settle(P1)`: sends charged(P1,A,1), used(A)=1.
4. `settle(P2)`: sends charged(P2,A,1), and settle does not re-check the cap, so used(A)=2.

Total fees for A are 2, which is more than cap(A)=1. The same thing happens when the headroom is only partly used up. The fix is to compute the fee in `settle` from the current `used`, or to reserve it at quote time by updating `used` there.
