# Findings

## Bug 1: `terms-never-go-back` is broken because the fencing high-water mark is kept in volatile memory

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest`, the fencing mark, in `cache`, which is a `Memory` store. A restart of `cache` resets `highest` to 0. Only the values themselves are in the durable `fence` store. After a reset, the check `t + tolerance >= highest` accepts any term. A deposed node's stale write is then applied after a newer one.

**Run:** 2 nodes, 1 key, `tolerance := 0` (the `production` design). The checker found it with `allium-explore spec.allium --libraries libraries --scope thorough`. The ledger says "fails" at 9 steps.

1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receives `granted(n1, 1)`, so n1 holds lease 1.
4. `nodes` receives `granted(n2, 2)`, so n2 holds lease 2. n1 is deposed but is not told.
5. `nodes.write(n2, k1, 2, v)` sends `put(n2, k1, 2, v)`.
6. `nodes.write(n1, k1, 1, v)` sends `put(n1, k1, 1, v)`. The deposed n1 still has lease 1.
7. `register` receives the term-2 put. `highest` goes 0→2 and `applied(n2, k1, 2)` is emitted.
8. `cache.process-restarts` resets `register.highest` 2→0.
9. `register` receives the term-1 put. Since 1 + 0 >= 0, it is applied and `applied(n1, k1, 1)` is emitted after `applied(n2, k1, 2)`. This violates the guarantee.

**Fix direction:** put `highest` in the durable `fence` store, or recover it from `fence` on restart.

**Caveat:** the default scope (1 node, 6 steps) found no violation, because the run needs 2 nodes and 9 steps. The ledger notes that `cache` has no restart path in the model. The run still uses `cache.process-restarts`, so the checker treats the reset as a possible step.

## Not reported

- `one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` were "unknown within" at the thorough scope. At the default scope they were "no violation within". I found no counterexample and do not claim a bug.
- `tolerance` is a parameter of `Register`. Any `tolerance > 0` would also let older terms be applied. `production` uses 0, so I did not report it.
