# Findings

## 1. `terms-never-go-back` is global, but the register's fence is per key

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The contract is checked over `accepted := applies.sent`, which holds every applied write across all keys.

**Cause:** `Register` keeps `fence.highest(k)` separately for each key `k`. A write is refused only when its term is below the highest term already applied to that same key. A deposed node can therefore write to a key that has not yet seen the newer term, and the register applies the write. The contract compares `b.term <= a.term` across all keys, so this violates it. This happens in `production` with `tolerance := 0`, and no message loss or crash is needed.

**Steps** (two `Node`s n1 and n2, two `Key`s k1 and k2, which the check bounds allow):
1. `Coordinator.hand-over(n1)` sends `granted(n1, 1)`. `Coordinator.hand-over(n2)` sends `granted(n2, 2)`. The nodes receive both, so `lease(n1) = 1` and `lease(n2) = 2`. n1 is deposed but has not been told.
2. n2 does `write(n2, k1, 2, v)`. The register checks `2 + 0 >= highest(k1) = 0`. It sets `highest(k1) = 2` and sends `applied(n2, k1, 2, v)`.
3. n1 does `write(n1, k2, 1, v)`. Its guard holds because `lease(n1) == some(1)` and `written(n1, k2)` is none. The register checks `1 + 0 >= highest(k2) = 0`, which is true. It applies the write and sends `applied(n1, k2, 1, v)`.
4. `accepted` is now `[applied(.., k1, 2, ..), applied(.., k2, 1, ..)]`. For the second element `a`, `b = applied(.., k1, 2, ..)` comes before it and has `b.term = 2 > a.term = 1`. The guarantee is violated.

**Fix:** keep one global highest applied term in the register, not one per key. Alternatively, weaken the guarantee to say per key.
