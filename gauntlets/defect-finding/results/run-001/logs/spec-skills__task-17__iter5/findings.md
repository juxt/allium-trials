# Findings

## 1. `terms-never-go-back` broken by the register's tolerance check (confirmed by allium-explore, 8 steps)

**Guarantee broken:** `Leadership.terms-never-go-back` — once a write of some term is applied, no write of an earlier term is applied after it. It is also the header's promise that the register refuses writes from an earlier term than one it has accepted.

**Cause:** `Register` accepts a write when `t + tolerance >= highest` (`tolerance = 1` in `production`). Any term within `tolerance` below `highest` is accepted. On acceptance it sets `highest := t`, so the fence also moves backwards. A stale node can therefore get a write applied after a newer term's write.

**Run** (2 Nodes, 1 Key, `production`, `tolerance` = 1; the search finds it in 8 steps):
1. The coordinator runs `hand-over(n1)`: term 1, grant to n1.
2. The coordinator runs `hand-over(n2)`: term 2, grant to n2.
3. n1 receives `granted(n1,1)`, so lease(n1) = 1.
4. n2 receives `granted(n2,2)`, so lease(n2) = 2.
5. n2 writes: `put(n2,k1,2,v)` is queued.
6. The deposed n1 writes: `put(n1,k1,1,v)` is queued. Nothing tells n1 it was deposed.
7. The register receives the term-2 write. 2+1 >= 0, so it is applied and highest = 2.
8. The register receives the term-1 write. 1+1 >= 2 holds, so it is applied and highest drops 2→1. `applied(term 2)` is followed by `applied(term 1)`, which violates the guarantee.

**Fix:** require `t >= highest` (tolerance 0), and use `highest := max(highest, t)`. The same check run with `tolerance = 0` would pass.

## Not reported
`one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` showed no violation within the scope I searched (up to 2 Nodes, numbers up to 2, 10 steps). That is not a proof.
