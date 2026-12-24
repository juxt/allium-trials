# Findings

## 1. `no-empty-instalment` broken: a zero-value final instalment when the principal is an exact multiple of the payment

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`). The header comment says the last instalment is "whatever principal remains", which implies it should be positive.

**Cause:** The guards of `issue` (`outstanding >= payment`) and `issue-last` (`outstanding <= payment`) overlap when `outstanding == payment`. Also, `issue-last` has no `outstanding > 0` guard.

**Steps:**
1. Take a loan with principal 4 and payment 2.
2. `issue` fires. outstanding is 4 and 4 >= 2. It sends `due(l,1,2)` and outstanding becomes 2.
3. `issue` fires again. outstanding is 2 and 2 >= 2. It sends `due(l,2,2)` and outstanding becomes 0. The stage is still `open`.
4. `issue-last` fires. The stage is open and 0 <= 2. It sends `due(l,3,0)`, then closes and sends `scheduled(l,3)`.

The instalment with `m = 0` violates `no-empty-instalment`. The other guarantees still hold in this run: the total is 4, the count is 3, and every instalment is at most the payment.

**Fix:** Make the guards disjoint. Use `outstanding > payment` in `issue`, and add `outstanding > 0` to `issue-last`. Alternatively, keep `>=` in `issue` and require `outstanding < payment` in `issue-last`, with extra handling for the case where `issue` exhausts the balance.
