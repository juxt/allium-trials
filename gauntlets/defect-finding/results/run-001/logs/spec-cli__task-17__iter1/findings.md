# Findings

## Bug 1: `terms-never-go-back` is broken by `tolerance := 1` in the Register

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` applies a write when `t + tolerance >= highest`. With `tolerance = 1` (the `production` configuration), a write whose term is one less than `highest` is applied. Worse, `highest := t` then *lowers* the fence to that older term. The register should refuse `t < highest`, and `highest` should be `max(highest, t)`.

**Run** (found by `allium-explore spec.allium --libraries libraries --scope fast`, shortest counterexample, 8 steps, 2 Nodes, 1 Key, no loss or crash needed):
1. The coordinator runs `hand-over(n1)`. This sends `granted(n1,1)`.
2. The coordinator runs `hand-over(n2)`. This sends `granted(n2,2)`.
3. `nodes` receives `granted(n1,1)`, so `lease(n1)=1`.
4. `nodes` receives `granted(n2,2)`, so `lease(n2)=2`.
5. n2 writes `put(n2,k1,2,v)`.
6. The deposed n1 writes `put(n1,k1,1,v)`. It is not told it was deposed.
7. The register receives the term-2 write. It checks 2+1>=0, applies it, and sets `highest=2`. It emits `applied(n2,k1,2,v)`.
8. The register receives the term-1 write. It checks 1+1>=2, which is true. It applies it, sets `highest := 1`, and emits `applied(n1,k1,1,v)`.

The `accepted` sequence is now `[term 2, term 1]`, which violates the guarantee. The stale leader's value also overwrites the newer one.

The default derived scope (1 Node, 6 steps) reports no violation. The bug needs 2 Nodes and 8 steps, so it shows only under `--scope fast` or wider.

No other claim failed. `one-holder-per-term` and `deadlock-free` showed no violation within the `fast` scope. They are not proved for every size.
