# Findings

## Bug 1: `apply` pays interest before fees, breaking `in-order`

**Guarantee broken:** `Servicing.in-order` — interest is paid only once the fees are cleared.
(The header comment says repayments go to fees, then interest, then principal.)

**Cause:** In `Servicer.apply`, the steps run in this order:
1. `to-interest` is computed from `left`.
2. `to-fees` is computed from what remains.
3. `to-principal` is computed from what remains.

Interest therefore takes priority over fees.

**Steps that break it:**
1. Take a loan L with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`.
2. Take a repayment r for L with `amount = 1`.
3. Run `apply(r)`. Then `left(1) >= interest-due(1)`, so `to-interest = 1` and `left = 0`.
4. For fees, `left(0) >= fees-due(1)` is false, so `to-fees = 0`.
5. The servicer sends `allocated(r, L, fees=0, interest=1, principal=0, credit=0)`.
6. For this allocation, `x.interest > 0`. But `fees-paid(before) + x.fees = 0`, and that is not equal to `fees-owed = 1`. So `in-order` fails.

The fix is to compute fees first, then interest, then principal.

**Checker confirmation:** `allium-explore spec.allium --size 2 --numbers 2 --steps 4` reports `in-order` (and `servicer.in-order`) as failing with a 1-step counterexample. The other four guarantees show no violation within that scope (up to 2 loans and 2 repayments, numbers up to 2, runs up to 4 steps). I found no other bug I was confident of.
