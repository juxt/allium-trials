# Findings

## 1. `terms-never-go-back` is broken by `tolerance := 1` in `production`

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` on `writes.receive` (spec.allium:83) accepts a write when `t + tolerance >= highest`. With `tolerance := 1` (spec.allium:140), a write whose term is exactly one below `highest` is accepted. It is then applied and sent on `applies`, which is the `accepted` sequence the guarantee reads. The check is meant to refuse writes from an earlier term. Any `tolerance > 0` makes it let some of them through.

**Sequence (no crashes or losses needed):**
1. `hand-over(n1)` sets term 1 and sends `granted(n1, 1)`.
2. `hand-over(n2)` sets term 2 and sends `granted(n2, 2)`. This is a different node, so the guard `holder != some(n2)` holds.
3. Both grants are delivered. `lease(n1) = some(1)` and `lease(n2) = some(2)`.
4. `n2` writes `put(n2, k, 2, v)`. The register checks `2 + 1 >= 0`, so it applies the write and sets `highest := 2`. `applied(..., term 2)` is sent.
5. The deposed `n1` is not told, and its lease is still 1. It writes `put(n1, k, 1, v')`.
6. The register checks `1 + 1 >= 2`, which is true, so it applies the write. `applied(..., term 1)` comes after `applied(..., term 2)` in `applies.sent`.

For that `a` (term 1), `take-before(a)` contains a `b` with `b.term = 2 > 1`, so the guarantee fails.

**Related defect:** the accept branch also sets `highest := t` (spec.allium:84) unconditionally. After step 6, `highest` drops from 2 to 1. A later write of term 0 would then be accepted as well, and the drift keeps going. A `max` would stop `highest` from going down, but it would not fix the tolerance hole above.
