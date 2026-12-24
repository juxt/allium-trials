# Findings

## 1. `terms-never-go-back` broken: the register's fencing high-water mark lives in `Memory`, which can reset without a crash

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest` in `cache`, and `production` builds `cache` as `Memory |> fails-with(register-machine)`. `Memory` (store.allium) declares an unconditional action `process-restarts`. It sets every slot back to its start value, so `highest` returns to 0. Nothing in `Cluster` or `production` forbids this action. The spec has `SteadyMemory` with `never(m.process-restarts)` for exactly this case, but it isn't used. The action doesn't depend on a machine crash or the dial `crashes := at-most(1, ...)`. It can fire at any step, even with no crash and no loss.

**Sequence** (production: tolerance 0, nodes N1 and N2, key K, values V):
1. The coordinator runs `hand-over(N1)`, which grants N1 term t1. N1 receives it, so `lease(N1) = some(t1)`.
2. The coordinator runs `hand-over(N2)`, which grants N2 term t2 > t1. N2 receives it, so `lease(N2) = some(t2)`. N1 is not told it was deposed and keeps its lease.
3. N2 runs `write(N2, K, t2, V)`. The register checks `t2 + 0 >= 0`, sets `highest := t2`, and emits `applied(N2, K, t2, V)`.
4. `cache` (Memory) takes `process-restarts`, so `highest` reads 0 again.
5. N1 runs `write(N1, K, t1, V)`. Its guard holds: `lease(N1) == some(t1)` and `written(N1, K) != some(t1)`. The register checks `t1 + 0 >= 0`, which is true. It applies the write and emits `applied(N1, K, t1, V)`.

`applies.sent` is now `[applied(.., t2), applied(.., t1)]` with t1 < t2. `accepted |> take-before(a)` contains a term greater than `a.term`, so the guarantee fails. The fence is meant to refuse this write, but its state is volatile.

**Fix:** keep `highest` in the durable `fence` store, which is transactional, or use `SteadyMemory`. Using `SteadyMemory` would cover only `process-restarts`, not a register crash.
