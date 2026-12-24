# Findings

## 1. `terms-never-go-back` is broken: the register's high-water mark lives in `Memory`, which can restart on its own

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest` in `cache`, which is a `Memory` component. The library's `Memory` has its own action `process-restarts`. That action sets every slot back to `none`, so `highest` returns to 0. The action is independent of the machine crash. It can fire while `register` is up. The fence check `t + tolerance >= highest` then accepts a write from a deposed term. `fence` is a durable store, but it holds only `value(k)`, not the term.

**Run (found by `allium-explore`, 9 steps; Node=2, Key=1, numbers up to 2):**
1. `coordinator.hand-over(n1)` grants term 1.
2. `coordinator.hand-over(n2)` grants term 2.
3. `nodes` receives `granted(n1, 1)`, so `lease(n1) = 1`.
4. `nodes` receives `granted(n2, 2)`, so `lease(n2) = 2`.
5. `nodes.write(n2, k1, 2, v)` sends `put(n2, k1, 2, v)`.
6. `nodes.write(n1, k1, 1, v)` sends `put(n1, k1, 1, v)`. The deposed n1 is not told, so it still writes.
7. The register receives the term-2 put. `highest` becomes 2 and `applied(n2, k1, 2, v)` is sent.
8. `cache.process-restarts` sets `register.highest` from 2 back to 0.
9. The register receives the term-1 put. The check `1 + 0 >= 0` passes, so `applied(n1, k1, 1, v)` is sent after `applied(n2, k1, 2, v)`.

**Scope note:** the default scope (numbers up to 1) and the 6-step default miss this, because term 2 is out of range. Run it with `--size Node=2 --size Key=1 --size Value=1 --numbers 2 --steps 12`.

**Fix direction:** keep `highest` in the durable `fence` store, or use `SteadyMemory`. Even with `SteadyMemory`, a crash followed by a restart would reset `highest`, so durable storage is the safer fix.

## Not reported
A separate weakness, not a bug in the shipped `production` definition: the guarantee also fails for any `tolerance > 0`, since `Cluster` takes `tolerance` as a parameter and `production` fixes it at 0. I did not run it.
