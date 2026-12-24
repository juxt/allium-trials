# Findings

## Bug 1: `terms-never-go-back` is broken by a register crash (highest term lives in volatile memory)

**Guarantee broken:** `Leadership.terms-never-go-back`: once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps its fence (`highest`) in `cache`, which is `Memory |> fails-with(register-machine)`. A register-machine crash resets `highest` to 0. Only `fence.value` is in a `TransactionalStore`. After the crash the register accepts a deposed node's older-term write, because the check `t + tolerance >= highest` compares against 0. The `production` cell has `tolerance := 0`, so the check is strict until the crash wipes it.

**Counterexample** (the checker found it in 9 steps, with 2 Nodes, 1 Key and the `production` cell):
1. The coordinator hands over to n1 and grants term 1.
2. The coordinator hands over to n2 and grants term 2.
3. n1 receives its grant and holds lease 1.
4. n2 receives its grant and holds lease 2.
5. n2 sends `put(n2, k1, 2, v)`.
6. n1, deposed but not told, sends `put(n1, k1, 1, v)`.
7. The register receives n2's put. `highest` becomes 2 and `applied(n2, k1, 2)` is emitted.
8. The register machine crashes. `cache.process-restarts` sets `highest` back to 0.
9. The register receives n1's put. `1 + 0 >= 0` holds, so it emits `applied(n1, k1, 1)` after `applied(n2, k1, 2)`. The term goes backwards.

**Fix direction:** keep `highest` in the durable `fence` store, and update it in the same transaction as `value`.

## Not found
`one-holder-per-term` showed no violation within the scope I searched: 2 Nodes, 1 Key, numbers up to 2, 11 steps. This is not a proof, because the proof obligation stayed open.
