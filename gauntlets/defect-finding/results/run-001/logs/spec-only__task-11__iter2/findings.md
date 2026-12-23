# Findings

## 1. `terms-never-go-back` is broken because the fence is per key but the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The guarantee quantifies over the whole `accepted` sequence, which holds applies for all keys.

**Cause:** `Register` keeps its fence per key, in `fence.highest(k)`. A write is applied when `t + tolerance >= highest(k)`, and `production` has `tolerance := 0`. A write with an old term is therefore refused only if the same key has already seen a newer term. A key that has never been written has `highest = 0`, so any term passes. A deposed node can write to such a key after a newer term has been applied to a different key.

**Sequence** (needs 2 nodes and 2 keys; the `thorough` check sizes allow it):
1. The coordinator runs `hand-over(n1)`. This sets term to 1 and sends `granted(n1, 1)`. The node component delivers it, so `lease(n1) = some(1)`.
2. The coordinator runs `hand-over(n2)`. This sets term to 2 and sends `granted(n2, 2)`, so `lease(n2) = some(2)`. Nobody tells n1 that it was deposed, so `lease(n1)` stays `some(1)`.
3. n2 runs `write(n2, k1, 2, v)` and the register applies it. `highest(k1) = 2`, and `applied(n2, k1, 2, v)` is appended to `applies`.
4. n1 runs `write(n1, k2, 1, v')`. Its guard holds: `lease(n1) == some(1)` and `written(n1, k2)` is none.
5. The register receives `put(n1, k2, 1, v')`. `1 + 0 >= highest(k2) = 0` is true, so it applies the write and sends `applied(n1, k2, 1, v')`.

`accepted` now holds `applied(.., 2, ..)` followed by `applied(.., 1, ..)`. For the second entry, `take-before` includes a term-2 entry with `2 <= 1` false. The guarantee is violated.

No loss, crash or reordering is needed. The fence enforces the property only per key, and the contract states it across all keys. Either the fence must be a single register-wide highest term, or the guarantee must be restricted to writes of the same key.
