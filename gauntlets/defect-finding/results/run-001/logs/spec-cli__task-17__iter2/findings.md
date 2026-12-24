# Findings

## Bug: `tolerance` lets the register accept an earlier term, breaking `terms-never-go-back`

**Guarantee broken:** `terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The register is also described as refusing writes from an earlier term than one it has accepted.

**Cause:** `Register` on `writes.receive` accepts a write when `t + tolerance >= highest`. With `production` (`tolerance := 1`), a write one term behind `highest` is accepted. The register then sets `highest := t`, which also lowers the fence.

**Steps to reproduce** (the `fast` scope, 2 nodes, 1 key):
1. The coordinator runs `hand-over(n1)`. That grants term 1 to n1, and n1's lease becomes 1.
2. The coordinator runs `hand-over(n2)`. That grants term 2 to n2, and n2's lease becomes 2. n1 is not told and keeps lease 1.
3. n2 sends `put(n2, k, 2, v)`. The register accepts it (2+1 >= 0), sets `highest = 2`, and emits `applied(term 2)`.
4. n1, the deposed node, sends `put(n1, k, 1, v')`. This is allowed because `lease(n1) == some(1)`.
5. The register checks 1+1 >= 2, which is true. It accepts the write, sets `highest := 1` and emits `applied(term 1)` after `applied(term 2)`.

`accepted` now has a term-2 entry followed by a term-1 entry, so `terms-never-go-back` is violated. Because `highest` has dropped to 1, a term-0 write would also be accepted.

`allium-explore spec.allium --libraries libraries --scope fast` reports `terms-never-go-back` as **fails**, with a counterexample of 8 steps.

**Fix:** require `t >= highest`, which means no tolerance. Alternatively, keep `highest := max(highest, t)` and refuse writes with `t < highest`.

## Not found
`one-holder-per-term` and the other claims show no violation within the default and `fast` scopes. I did not look for further bugs beyond these scopes.
