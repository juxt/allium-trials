# Findings

## 1. `no-empty-instalment` is broken when the principal is an exact multiple of the payment

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`). The header comment says the last instalment is "whatever principal remains", and that is zero here.

**Cause:** The guards of `issue` and `issue-last` overlap when `outstanding(l) == payment(l)`.

- `issue` requires `outstanding >= payment`.
- `issue-last` requires `outstanding <= payment`.
- `issue` does not close the loan, so the stage stays `open` after it fires.

**Steps:**
1. Take a loan with `principal = 2` and `payment = 2`.
2. `issue(l)` fires, because `outstanding 2 >= payment 2`. It sends `due(l, 1, 2)` and sets `outstanding = 0`. The stage stays `open`.
3. `issue-last(l)` is still enabled, because `stage == open` and `0 <= 2`. It sends `due(l, 2, 0)`, an instalment with `m = 0`, then closes the loan.

The instalment with `m = 0` violates `no-empty-instalment`. The closing is `scheduled(l, 2)`. The totals still add up to the principal, so `closes-at-principal` holds. The count is inflated by a phantom instalment.

A second form of the same bug is a loan with `principal = payment`. `issue` can fire first and then `issue-last` sends 0. If `issue-last` fires first it is correct.

**Fix:** Make `issue` require `outstanding > payment`. Then `issue-last` alone handles `outstanding == payment`.
