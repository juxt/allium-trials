# Findings

## Bug 1: `terms-never-go-back` is broken by the Register's tolerance check

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` on `writes.receive` accepts a write when `t + tolerance >= highest`. `production` uses `tolerance := 1`. A write whose term is one below `highest` is therefore accepted, and `highest := t` then lowers the fence. The check should be `t >= highest`. The fence should also only ever rise, for example `highest := max(highest, t)`.

**Run** (2 nodes, 1 key, numbers up to 2):
1. The coordinator runs `hand-over(n1)` and grants term 1 to n1. It then runs `hand-over(n2)` and grants term 2 to n2.
2. Both nodes receive their grants, so `lease(n1) = 1` and `lease(n2) = 2`. The deposed n1 is not told.
3. n2 writes `put(n2, k, 2, v)`, which the register accepts. `highest` becomes 2 and `applied(term 2)` is sent.
4. n1 writes `put(n1, k, 1, v')`. This passes the check because 1 + 1 >= 2. The register applies it, sets `highest := 1`, and sends `applied(term 1)`.
5. `applies.sent` now holds term 2 followed by term 1, so `terms-never-go-back` is violated.

`allium-explore spec.allium --libraries libraries --size 2 --steps 12 --numbers 2` reports `terms-never-go-back  fails` at 8 steps. The default scope (1 node) does not reach this.
