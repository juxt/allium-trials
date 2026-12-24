# Findings

## 1. `terms-never-go-back` is broken by the Register's tolerance check (`spec.allium:83-86`)

**Guarantee broken:** `terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. `production` sets `tolerance := 1`, so a write one term behind `highest` is accepted. The accept branch also runs `highest := t`, which can lower `highest`. The register therefore applies stale writes. It also forgets the higher term it had already accepted.

**Sequence** (two Nodes, one Key, no crashes or losses needed):
1. `Coordinator.hand-over(n1)` gives term 1 and sends `granted(n1, 1)`.
2. `Coordinator.hand-over(n2)` gives term 2 and sends `granted(n2, 2)`.
3. Nodes receives both grants, so `lease(n1) = 1` and `lease(n2) = 2`.
4. `write(n2, k, 2, v)` sends `put(n2, k, 2, v)`. The Register checks `2+1 >= 0`, so it sets `highest := 2` and sends `applied(.., term 2, ..)`.
5. The deposed n1 is not told, so `write(n1, k, 1, v')` is still enabled. It sends `put(n1, k, 1, v')`.
6. The Register checks `1+1 >= 2`, which is true. It applies the write, sets `highest := 1` and overwrites `value(k)`.

`applies.sent` is now `[term 2, term 1]`. For `a` = the term-1 applied event, `take-before(a)` contains a term-2 event, and `2 <= 1` is false. The guarantee fails.

A later term-2 or term-3 write is also accepted, because `highest` has been lowered. Stale writes can keep being accepted.

**Fix direction:** Compare `t >= highest` with no tolerance, and set `highest := max(highest, t)`.

## Checked, no bug found
`one-holder-per-term` appears to hold. `term` and `holder` are in a `TransactionalStore` whose `on crash` is `()`, and the term is incremented and granted in one action. Loss of grants does not cause a term to be reused.
