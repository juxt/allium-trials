# Findings

## Bug 1: `terms-never-go-back` fails because the fencing high-water mark is kept in volatile memory

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps the fencing mark `highest` in `cache`, which is a `Memory` store. A restart of the cache resets it to 0 (`cache.process-restarts`, or the register machine's crash). The durable `fence` store holds only `value(k)`. After a reset, `t + tolerance >= highest` accepts any term, including a stale one from a deposed node.

**Sequence** (`allium-explore spec.allium --libraries libraries --steps 9 --size 2 --numbers 3` reports this as a shortest counterexample of 9 steps, with `tolerance := 0` as in `production`):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. n1 receives its grant, so `lease(n1) = 1`.
4. n2 receives its grant, so `lease(n2) = 2`.
5. n2 writes `put(n2, k1, 2, v)`.
6. n1, which is deposed but not told, writes `put(n1, k1, 1, v)`.
7. The register receives the term-2 write and applies it, so `highest = 2`.
8. `cache.process-restarts` resets `register.highest` from 2 to 0.
9. The register receives the term-1 write. `1 + 0 >= 0` holds, so it applies `applied(n1, k1, 1, v)` after `applied(n2, k1, 2, v)`.

**Fix:** keep `highest` in the durable `fence` store, so a restart cannot lose it.

## Bug 2 (same guarantee, a second route): `tolerance` above 0 allows stale writes

**Guarantee broken:** `terms-never-go-back`.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. For any `tolerance >= 1`, a write one term behind the highest is applied.

**Sequence:** this is the sequence above without step 8, run with `Cluster(tolerance := 1)`. After step 7, `highest = 2`. The term-1 write passes `1 + 1 >= 2` and is applied after the term-2 write.

I did not run the checker on this route. It follows from reading the guard. `production` uses `tolerance := 0`, so it is not hit there. The guarantee still does not hold for `Cluster` as a parameterised component.
