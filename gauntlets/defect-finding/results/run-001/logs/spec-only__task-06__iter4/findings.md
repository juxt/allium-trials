# Findings

## Bug 1: `quote` charges the whole cap, not the remaining headroom, when the fee doesn't fit

The spec says that once the cap is reached, further payments are charged only what is left under it. In `quote` (spec.allium lines 74-82), the fallback branch sets `fee(p) := cap(from(p))`. It should set `cap(from(p)) - used(from(p))`.

This breaks two guarantees:
- `fees-within-cap`
- `domestic-pays-at-most-domestic-fee`, and `foreign-pays-at-most-foreign-fee` in the same way

### Trace 1 (breaks `fees-within-cap`)
1. Account A is in the home currency, with cap = 5 and domestic-fee = 4. Payments p1 and p2 are both from A, in A's currency, with cost > 0.
2. `quote(p1)`: stage is new and cap 5 >= used 0. Remaining is 5 >= 4, so fee(p1) = 4 and used = 4.
3. `quote(p2)`: cap 5 >= used 4, so the guard passes. Remaining is 1, which is less than 4, so fee(p2) := cap = 5. Used becomes 9.
4. `settle(p1)` and `settle(p2)` send charged(p1, A, 4) and charged(p2, A, 5).
5. `fees-paid(fees, A)` = 9, which is more than cap(A) = 5. The guarantee is violated. The correct fee for p2 is 1.

### Trace 2 (breaks the per-fee bound, even when the cap isn't exceeded)
1. Account A has cap = 10 and domestic-fee = 4. Payments are domestic.
2. Quote two payments so that used = 8. For example, p1 and p2 each get fee 4.
3. `quote(p3)`: remaining is 2, which is less than 4, so fee(p3) := 10.
4. `charged(p3, A, 10)` has m = 10, which is more than domestic-fee(A) = 4. This violates `domestic-pays-at-most-domestic-fee`. The foreign case is the same.

### Trace 3 (same cause: a fee is charged when the cap is already reached)
1. cap = used, so remaining is 0.
2. The next quote charges `cap`, not 0.
3. The account is charged a fee after its cap was reached.
