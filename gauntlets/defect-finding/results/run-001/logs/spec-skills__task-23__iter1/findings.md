# Findings

## 1. `terms-never-go-back` breaks: the register's high-water mark lives in volatile memory

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest` in `cache`, which is a `Memory` store. The component states `cache.highest` and fences on `t + tolerance >= highest`. The fenced data, `fence.value`, is durable, but the fence threshold is not. When `cache` restarts, `highest` goes back to 0. The register then accepts any old term.

**Run** (found by `allium-explore spec.allium --libraries libraries --numbers 3 --steps 10 --size 2`; 9 steps, production design with `tolerance := 0`):
1. `coordinator.hand-over(n1)` grants term 1.
2. `coordinator.hand-over(n2)` grants term 2.
3. `nodes` receives `granted(n1, 1)`, so `lease(n1) = 1`.
4. `nodes` receives `granted(n2, 2)`, so `lease(n2) = 2`. Node n1 is deposed but is not told.
5. `nodes.write(n2, k1, 2, v)` sends `put(n2, k1, 2, 0)`.
6. `nodes.write(n1, k1, 1, v)` sends `put(n1, k1, 1, 0)`. The deposed node still holds its stale lease, as the spec intends.
7. `register` receives the term-2 put. `highest` becomes 2 and `applied(n2, k1, 2, 0)` is emitted.
8. `cache.process-restarts` resets `register.highest` from 2 to 0.
9. `register` receives the term-1 put. `1 + 0 >= 0` holds, so it is applied and `applied(n1, k1, 1, 0)` is emitted *after* `applied(..., 2, ...)`.

The accepted sequence is term 2, then term 1, which violates the guarantee.

**Fix:** keep `highest` in `fence`, the durable `TransactionalStore`, and update it in the same transaction as `value(k)`.

**Caveat:** the default scope (`--numbers 1`, 6 steps) misses this run. It needs term numbers of 2 or more.

## 2. Secondary observation: `tolerance` weakens the same guarantee

Any `tolerance > 0` in `Cluster` lets a write with term `t >= highest - tolerance` through, and then sets `highest := t`, which lowers the mark. The same guarantee then fails without any crash. The checked `production` design uses `tolerance := 0`, so this is not a violation there. I did not get a counterexample for it: a `tolerance := 1` variant was clean at the default scope, and I did not rerun it with `--numbers 2` or more. Treat it as a design hazard, not a confirmed bug.
