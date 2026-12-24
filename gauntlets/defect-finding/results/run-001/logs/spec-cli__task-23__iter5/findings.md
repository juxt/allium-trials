# Findings

## Bug: `terms-never-go-back` is broken by the register's volatile high-water mark

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest`, the fence term it compares against, in `cache`. `cache` is `Memory`, which forgets its contents. Only the values (`fence.value`) are in the durable `TransactionalStore`. When `cache` restarts (`cache.process-restarts`), `highest` returns to 0, so the register forgets which terms it has already accepted. A deposed node's old-term write then passes the `t + tolerance >= highest` check. `highest` belongs in the durable `fence` store.

**Sequence** (a shortest counterexample from `allium-explore` with `--size 2 --numbers 3 --steps 9`; 2 Nodes, 1 Key, `tolerance` = 0):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. n1 receives `granted(n1, 1)`, so `lease(n1) = 1`.
4. n2 receives `granted(n2, 2)`, so `lease(n2) = 2`.
5. n2 writes `put(n2, k1, 2, v)` to the register. n2 holds the current term.
6. n1, which has been deposed but not told, writes `put(n1, k1, 1, v)`. Both writes are in the `writes` queue, n2's first.
7. The register receives n2's write and applies it: `highest` becomes 2 and `applied(n2, k1, 2)` is sent.
8. `cache.process-restarts` runs, and `highest` goes from 2 back to 0. This is a process restart of the memory store. It does not need a machine crash.
9. The register receives n1's write. The check `1 + 0 >= 0` passes, so it applies `applied(n1, k1, 1)` after `applied(n2, k1, 2)`.

`accepted` now holds term 2 followed by term 1, which violates the guarantee.

**Note:** the default-scope run (1 Node, numbers up to 1) and my `--steps 10` run at default `--numbers` missed this. They did not reach a scope with two terms. The counterexample needs numbers up to 3 and 2 Nodes.
