# Findings

## Bug 1: `terms-never-go-back` is broken (tolerance of 1 plus a lowering `highest`)

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. `production` sets `tolerance := 1`, so a write from the term just below `highest` is accepted. The accept branch also runs `highest := t` unconditionally. That means an accepted older write lowers `highest`. Even with `tolerance = 0`, the register is only safe because the check is `t >= highest`. The slack of 1 makes the stale write applicable, and it applies as an `applied` event with a lower term after a higher one.

**Counterexample** (found by `allium-explore spec.allium --libraries libraries --scope fast --steps 14 --size Node=2`; 8 steps, no crashes or losses needed):
1. The coordinator runs `hand-over(n1)`, which grants term 1 to n1.
2. The coordinator runs `hand-over(n2)`, which grants term 2 to n2.
3. n1 receives `granted(n1, 1)` and sets its lease to 1.
4. n2 receives `granted(n2, 2)` and sets its lease to 2.
5. n2 runs `write(k1, 2, v)`.
6. The deposed n1 runs `write(k1, 1, v)`. It has not been told it was deposed.
7. The register receives `put(n2, k1, 2, v)`. `2+1 >= 0` holds, so it sets `highest := 2` and sends `applied(.., term 2)`.
8. The register receives `put(n1, k1, 1, v)`. `1+1 >= 2` holds, so it applies the write, sets `highest := 1` and sends `applied(.., term 1)`.

`applies.sent` is now `[term 2, term 1]`, so `terms-never-go-back` is violated. The write of term 1 is applied after the write of term 2, which the stated purpose of the register forbids ("refuses writes from an earlier term than one it has accepted").

**Fix:** refuse any write with `t < highest`, so `tolerance` has no effect on this check. Also set `highest := max(highest, t)`.

## Not found
`one-holder-per-term` and `deadlock-free` showed no violation within the scope searched (`fast`, 2 nodes, 14 steps). The proof of `one-holder-per-term` is open, so this is bounded evidence only. I report no bug for them.
