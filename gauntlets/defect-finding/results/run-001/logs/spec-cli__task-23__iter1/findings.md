# Findings

## Bug 1: `terms-never-go-back` is broken when the register loses `highest` in a restart

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** The register keeps its fence value, `highest`, in `cache`, which is `Memory`. The fence is the only thing that stops a deposed node's writes. `Memory` restarts (`cache.process-restarts`) with `highest` back at 0. After that, the check `t + tolerance >= highest` accepts a write of any term, because `tolerance` is 0 in `production` and `highest` is 0. The `fence` store is durable but holds only `value`, not `highest`.

**Trace** (`production`, 2 nodes, 1 key, 9 steps, found by `allium-explore spec.allium --libraries libraries --size 3 --numbers 2 --steps 16`):
1. `hand-over(n1)` grants term 1 to n1.
2. `hand-over(n2)` grants term 2 to n2.
3. Nodes receive `granted(n1,1)`, so n1 holds lease 1.
4. Nodes receive `granted(n2,2)`, so n2 holds lease 2.
5. n2 sends `put(n2,k1,2,0)`.
6. n1, which was deposed but has not been told, sends `put(n1,k1,1,0)`.
7. The register applies the term-2 write, so `highest` becomes 2 and `applied(n2,k1,2,0)` is emitted.
8. `cache.process-restarts` resets `register.highest` from 2 to 0.
9. The register receives the term-1 write. `1 + 0 >= 0` holds, so it is applied and `applied(n1,k1,1,0)` is emitted after `applied(n2,k1,2,0)`.

The accepted sequence is now term 2 then term 1, which violates the guarantee.

**Fix:** Keep `highest` in the durable `fence` store, not in `cache`.

## Not a bug I found
`one-holder-per-term` and the deadlock check showed no violation. At the wider scope they were cut short. At the default scope (size 2, 12 steps) they showed no violation.

## Caveat
The default scope (size 2, 12 steps) did not find Bug 1. It needs 3 as the scope size, or at least 9 steps with the larger numbers.
