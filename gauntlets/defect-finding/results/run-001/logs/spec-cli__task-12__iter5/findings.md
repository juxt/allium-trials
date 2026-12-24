# Findings

Found by reading the spec. Confirmed by `allium-explore spec.allium --size 2 --numbers 3 --steps 8`: `no-bucket-overpaid` and `in-order` both fail with 2-step counterexamples. The other claims show no violation within that scope.

## Bug 1: fees are never reduced, so later repayments pay the same fees again

**Guarantees broken:** `no-bucket-overpaid`. `in-order` is also broken (see below).

**Cause:** In `Servicer.apply`, the final `match` reduces `interest-due` and `principal-due` for the loan. It never reduces `fees-due`. `fees-due(l)` therefore stays at `fees-owed(l)` for the life of the loan, and every repayment on that loan is charged the full fees again.

**Steps:**
1. Take one loan L with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 1`.
2. Make repayment r1 on L with amount 1. `apply(r1)` allocates fees 1, interest 0, principal 0, credit 0. `fees-due(L)` stays 1.
3. Make repayment r2 on L with amount 1. `apply(r2)` again allocates fees 1, because `fees-due(L)` is still 1.
4. `fees-paid(allocations, L)` is now 2, which is more than `fees-owed(L)` = 1. This breaks `no-bucket-overpaid`.

**Second consequence:** If r2 has amount 2, it gets fees 1 and interest 1. For that allocation, `fees-paid(before) + x.fees` is 1 + 1 = 2, which is not `fees-owed` = 1. So `in-order` is violated as well. Interest is paid after fees were already overpaid, so the cumulative fees never equal `fees-owed` at that point.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the final `match`.
