# Findings

## Bug: `terms-never-go-back` is violated (fence regresses with tolerance 1)

**Guarantee broken:** `Leadership.terms-never-go-back` — once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`, then sets `highest := t` unconditionally. With `tolerance = 1` (`production`):
- A write with a term one below `highest` is accepted, which is already an earlier term applied after a later one.
- `highest` is lowered by that write. The fence can drift downward, so even older terms can be accepted later.

The fix is to refuse `t < highest` (tolerance 0) and to set `highest := max(highest, t)`.

**Sequence** (`allium-explore spec.allium --libraries libraries --size 2 --steps 14 --numbers 2` reports `fails` in 8 steps):
1. The coordinator runs `hand-over(n1)`, which grants term 1 to n1. It then runs `hand-over(n2)`, which grants term 2 to n2.
2. Both grants are delivered, so n1 holds lease 1 and n2 holds lease 2.
3. n2 writes `put(n2,k,2,v)`. The register accepts it (2+1 >= 0), sets highest=2 and emits `applied(term 2)`.
4. The deposed n1 writes `put(n1,k,1,v')`. The register checks 1+1 >= 2, which is true, so it accepts the write, sets highest=1 and emits `applied(term 1)`.
5. `applies.sent` now has term 2 followed by term 1, so `terms-never-go-back` fails.

With the default small scope (1 Node, 6 steps) the checker reports no violation. The bug needs 2 nodes and about 8 steps.

`one-holder-per-term`, the grants prefix claim and `deadlock-free` showed no violation within the scope I ran.
