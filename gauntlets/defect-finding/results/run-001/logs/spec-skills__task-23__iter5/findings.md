# Findings

Checker: `allium-explore spec.allium --libraries libraries --size 2 --steps 10 --numbers 3`.
The default scope (1 of each type, 6 steps) finds nothing. The wider scope finds one failure.

## Bug 1: `terms-never-go-back` is broken because the fencing high-water mark is in volatile memory

The checker's verdict is `fails`, with a counterexample of 9 steps.

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps the highest accepted term in `cache.highest`. `cache` is `Memory`, so it is reset to 0 when the cache restarts. Only the values are in the durable `fence` store. After the reset, the register's check `t + tolerance >= highest` accepts any stale write. The `highest` field should be in the durable `fence` store.

**Run** (Nodes n1 and n2, key k1, tolerance 0, as in `production`):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2. This deposes n1, and n1 is not told.
3. n1 receives `granted(n1, 1)` and sets its lease to 1.
4. n2 receives `granted(n2, 2)` and sets its lease to 2.
5. n2 sends `put(n2, k1, 2, v)`.
6. The deposed n1 sends `put(n1, k1, 1, v)`. Its lease is still 1, so `write` allows it.
7. The register receives the term-2 write and applies it. `highest` becomes 2 and `applied(n2, k1, 2, v)` is emitted.
8. `cache.process-restarts` runs, so `register.highest` goes from 2 to 0.
9. The register receives the term-1 write. `1 + 0 >= 0` holds, so it applies `applied(n1, k1, 1, v)` after the term-2 application. This breaks the guarantee.

**Caveats:**
- Step 8 is the `Memory` library's own `process-restarts` action. It is not a `register-machine` crash. A machine crash would also reset `highest`, but the run says the register then stays down for the rest of the run.
- The failure needs 2 Nodes and 9 steps, so it only shows in the wider scope.

## Not confirmed as bugs

- `tolerance` is a parameter of `Cluster`, and the contract promises monotonic terms for every value of it. With `tolerance > 0` the register accepts earlier terms by design, so the guarantee is false for any positive tolerance. `production` uses 0, and I did not run a counterexample for a positive tolerance, so I am not reporting it as a bug.
- `one-holder-per-term` and `grants.received-is-a-prefix-of-sent` read "no violation within" the scope searched. Neither is proved for every size.
