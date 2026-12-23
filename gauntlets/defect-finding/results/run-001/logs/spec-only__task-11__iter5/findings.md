# Findings

## 1. `terms-never-go-back` is broken because the fence is per key but the guarantee is global

**Guarantee broken** (`Leadership.terms-never-go-back`): for every applied write `a`, every earlier applied write `b` has `b.term <= a.term`. This is checked over the whole `applies.sent` sequence, across all keys. The header comment says the same: the register refuses writes from an earlier term than one it has accepted.

**Cause:** `Register` keeps `fence.highest(k)` per key `k`. A write is accepted when `t + tolerance >= highest(k)`, and it is compared only against the highest term seen for its own key. A deposed node's write to a key that no newer term has touched passes the check.

**Run** (`production`, tolerance 0, no crashes or losses needed; the spec has 2 keys and 2–3 nodes):
1. The coordinator runs `hand-over(A)`. It sends `granted(A, 1)`, and A's `lease(A)` becomes `some(1)`.
2. The coordinator runs `hand-over(B)`. It sends `granted(B, 2)`, and B's `lease(B)` becomes `some(2)`.
3. B runs `write(B, k1, 2, v)`. The register has `highest(k1) = 0`, so it accepts the write, sets `highest(k1) = 2`, and sends `applied(B, k1, 2, v)`.
4. A has not been told it was deposed, and `lease(A) = some(1)` still holds. A runs `write(A, k2, 1, v')`.
5. The register has `highest(k2) = 0`, and `1 + 0 >= 0`, so it accepts the write and sends `applied(A, k2, 1, v')`.

`accepted` is now `[applied(B,k1,2), applied(A,k2,1)]`. For `a` = the second event and `b` = the first, `b.term = 2 > 1 = a.term`. The guarantee fails.

**Fix direction:** keep a single register-wide highest term. Alternatively, weaken the guarantee to "per key".

## Related, not counted as a separate finding

`Cluster` takes `tolerance` as a parameter and claims `Leadership` for any value. With `tolerance > 0` the register accepts `t + tolerance >= highest(k)` and then sets `highest(k) := t`, so the fence can move backwards. The guarantee then fails even for a single key. The only instance checked, `production`, uses tolerance 0, so this bug does not appear there.
