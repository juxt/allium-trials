# Findings

## 1. `terms-never-go-back` broken: the Register keeps its high-water mark in volatile memory

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps the fence value per key in `fence`, which is a `TransactionalStore` and durable. It keeps `highest`, the only thing the refusal check reads, in `cache`. `cache` is a `Memory` (`spec.allium:79-80`, `spec.allium:121`). `Memory` loses everything on `crash`. It also has an unguarded `process-restarts` action that empties `held` (`store.allium:72-86`). So `highest` can fall back to 0 while the register carries on accepting writes. `Register.on crash` is `() -> ()`, so it does nothing to repair this. `production` uses `tolerance := 0`, so the check is `t >= highest`, and with `highest = 0` every term passes.

**Sequence (production, `fast` bounds: 2 nodes, 1 key):**
1. The coordinator runs `hand-over(n1)`, which sets term = 1 and sends `granted(n1, 1)`.
2. The coordinator runs `hand-over(n2)`, which sets term = 2 and sends `granted(n2, 2)`. Both grants are delivered, so `lease(n1) = some(1)` and `lease(n2) = some(2)`. Nothing revokes n1's lease, because a deposed node is not told.
3. n2 takes `write(n2, k, 2, v)`, and the register receives `put(n2, k, 2, v)`. It checks 2 >= 0, sets `highest := 2` and emits `applied(n2, k, 2, v)`.
4. The cache's `process-restarts` fires, or the register machine crashes. `highest` goes back to 0. (The `fence` store is untouched, so nothing records that term 2 was accepted.)
5. n1 takes `write(n1, k, 1, v')`. This is enabled because `lease(n1) = some(1)` and `written(n1, k) != some(1)`. The register receives `put(n1, k, 1, v')`, checks 1 + 0 >= 0, which is true, and applies it.
6. `applies.sent` is now `[applied(.., 2, ..), applied(.., 1, ..)]`. For the second event `a`, the earlier event `b` has `b.term = 2 > a.term = 1`, so the guarantee is violated. The deposed node's write also overwrites `value(k)`.

**Fix direction:** keep `highest` in the durable `fence` store, and update it in the same action as `value(k)`. A transaction lands both together.

## No other bugs found with confidence

- `one-holder-per-term` holds. `term` and `holder` live in a `TransactionalStore` that survives a coordinator crash and is updated in the same action as the grant. The term is never reused.
- Duplicate or lost grants and writes do not break either guarantee on their own. Loss only removes events.
