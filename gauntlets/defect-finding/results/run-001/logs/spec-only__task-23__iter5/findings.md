# Findings

## 1. `terms-never-go-back` is broken because the fencing high-water mark `highest` is held in volatile `Memory`

**Guarantee broken:** `Leadership.terms-never-go-back`. This says that once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** In `Register`, `highest` is declared as `state cache.highest`. In `Cluster`, `cache = Memory |> fails-with(world.register-machine)`. The durable `fence` store holds only `value(k)`. `Memory` in `libraries/store/store.allium` has an unguarded `process-restarts` action. That action clears every slot back to its start value, so `highest` returns to 0. This can happen at any step, with no crash of the register machine. The register keeps running afterwards and its fence is gone.

**Sequence** (`production`, with `tolerance := 0`; two nodes A and B, two keys k1 and k2):
1. The coordinator runs `hand-over(A)`, so term 1 is granted to A. A receives the grant and sets `lease(A) = 1`.
2. A runs `write(A, k1, 1, v)`. The register checks `1 + 0 >= 0`, so it applies the write and sets `highest = 1`. `applies` now holds `applied(A, k1, 1, v)`.
3. The coordinator runs `hand-over(B)`, so term 2 is granted to B. A is not told and keeps `lease(A) = 1`.
4. B runs `write(B, k1, 2, v')`. The register applies it and sets `highest = 2`. `applies` now holds `applied(B, k1, 2, v')`.
5. `Memory.process-restarts` fires on `cache`, and `highest` resets to 0. No loss of messages is needed.
6. The deposed A runs `write(A, k2, 1, v)`. This is allowed because `written(A, k2)` is still `none`. The register checks `1 + 0 >= 0`, which is true, so it applies the write. `applies` now holds `applied(A, k2, 1, v)` after `applied(B, k1, 2, v')`.

The term-1 write is applied after a term-2 write, which violates the guarantee.

**Why the other state doesn't help:** `fence` (the durable store) holds only `value(k)`. Nothing durable records the highest term applied, so the register can't detect the stale write.

**Fix:** Put `highest` in the durable `fence` store, as `state fence.highest`. Updating it in the same action as `value(k)` is fine, because `TransactionalStore` commits one action's writes together.
