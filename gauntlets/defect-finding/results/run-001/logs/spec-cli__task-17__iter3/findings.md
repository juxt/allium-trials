# Findings

## Bug: `terms-never-go-back` broken by the register's tolerance (confirmed by `allium-explore spec.allium --libraries libraries --scope fast`, counterexample in 8 steps)

**Guarantee broken:** `terms-never-go-back` — once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. `production` sets `tolerance := 1`, so a write one term behind `highest` is accepted. The register then sets `highest := t`, which lowers the fence. It also applies the stale write.

**Run (2 nodes, 1 key):**
1. The coordinator runs `hand-over(n1)`, which grants term 1 to n1.
2. The coordinator runs `hand-over(n2)`, which grants term 2 to n2.
3. Both nodes receive their grants. n1 is deposed but is not told.
4. n2 sends `put(n2,k,2,v)`. The register applies it and sets `highest = 2`.
5. n1 sends `put(n1,k,1,v')`. Since 1+1 >= 2, the register applies it and emits `applied(n1,k,1,v')`.

A term-1 write is now applied after a term-2 write. The stale write overwrites the value, and `highest` drops back to 1.

**Fix:** Use a tolerance of 0, or never lower `highest`. For example, set `highest := max(highest, t)` and refuse when `t < highest`.
