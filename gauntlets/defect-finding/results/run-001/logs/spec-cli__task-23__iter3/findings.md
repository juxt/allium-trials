# Findings

## Bug 1: `terms-never-go-back` is broken by a restart of the register's in-memory `highest`

**Guarantee broken:** `terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps the fencing high-water mark `highest` in `cache`, which is a `Memory` store. `Memory` has its own `process-restarts` action. That action resets `highest` to 0 while the machine stays up and `register` keeps running. The durable `fence` store holds only `value(k)`, not the term. The fence therefore does not survive a restart of its own cache, and a deposed node's stale write is accepted again.

**Run** (production config, `tolerance = 0`; found by `allium-explore --size 2 --numbers 2 --steps 12`, shortest counterexample, 9 steps):
1. `coordinator.hand-over(n1)` grants term 1.
2. `coordinator.hand-over(n2)` grants term 2.
3. `nodes` receive `granted(n1, 1)`, so `lease(n1) = 1`.
4. `nodes` receive `granted(n2, 2)`, so `lease(n2) = 2`.
5. `nodes.write(n2, k1, 2, v)` sends `put` with term 2.
6. `nodes.write(n1, k1, 1, v)` sends `put` with term 1. The deposed n1 is never told, so it still writes.
7. `register` receives the term-2 put. `highest` goes 0 to 2 and `applied(n2, k1, 2)` is sent.
8. `cache.process-restarts` resets `highest` from 2 to 0.
9. `register` receives the term-1 put. `1 + 0 >= 0` holds, so it is applied and `applied(n1, k1, 1)` is sent after `applied(n2, k1, 2)`.

The `accepted` sequence is now `[term 2, term 1]`, which violates the guarantee.

**Fix direction:** keep the highest accepted term in the durable `fence` store, not in `cache`.

## Checked, no bug found
- `one-holder-per-term`: no violation within scope. The checker could not prove it, so this is not a proof.
- The queue prefix laws and deadlock-freedom: no violation within scope.
