# Findings

## 1. `terms-never-go-back` broken: the fencing high-water mark sits in `Memory`, which can restart at any time

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Cluster` builds `cache = Memory |> fails-with(world.register-machine)`. `Register` keeps `highest` in `cache`. The library's `Memory` has an unguarded action, `process-restarts`. It can fire at any step, and it resets every slot to its start value. The `Register` and its machine don't have to crash for this to happen. Making the store a `TransactionalStore` fails with the machine only on crash, and that was not done here. The register has no `Recoverable` and no `recovers-with`. So the crash path is harmless, because a crashed register never runs again. The `process-restarts` path is not harmless, because the register keeps running.

**Run** (`production`, tolerance 0; no crash and no message loss are needed):
1. `hand-over(n1)` runs. The coordinator grants n1 a term. Call it t1.
2. `hand-over(n2)` runs. The coordinator grants n2 a later term, t2 > t1. This is the deposed-leader scenario. n1 is not told, and its `lease(n1)` stays t1.
3. Both grants are delivered. n2 runs `write(n2,k,t2,v)`.
4. The register receives `put(n2,k,t2,v)`. `t2 + 0 >= highest` holds. It sets `highest := t2` and sends `applied(n2,k,t2,v)`.
5. `cache.process-restarts` fires. `highest` goes back to 0.
6. n1, still holding the old lease, runs `write(n1,k,t1,v')`. The guard `lease(n1) == some(t1) and written(n1,k) != some(t1)` holds, because n1 has not written yet.
7. The register receives `put(n1,k,t1,v')`. `t1 + 0 >= 0` holds, so it applies the write and sends `applied(n1,k,t1,v')`.

`applies.sent` is now `[applied(..,t2,..), applied(..,t1,..)]` with t1 < t2. That violates `terms-never-go-back`, and the stale leader's write overwrites `fence.value(k)`.

**Fix direction:** keep `highest` in the durable `fence` store, which is a `TransactionalStore`. Another option is to use `SteadyMemory`, but that would be unsafe if the register could ever recover.
