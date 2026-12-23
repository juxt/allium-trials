# Findings

## Bug 1: `terms-never-go-back` is broken by the register's `tolerance`

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. `production` sets `tolerance := 1`, so a write one term behind `highest` is accepted. Accepting it also sets `highest := t`, which lowers the fence.

**Run (`allium-explore spec.allium --libraries libraries --scope fast --steps 10`: "fails", 8 steps):**
1. The coordinator runs `hand-over(n1)`. Term 1 is granted to n1.
2. The coordinator runs `hand-over(n2)`. Term 2 is granted to n2.
3. n1 receives its grant, so `lease(n1) = 1`.
4. n2 receives its grant, so `lease(n2) = 2`.
5. n2 runs `write(k1, 2, v)`.
6. n1 runs `write(k1, 1, v)`. This is the deposed node, which is not told.
7. The register receives the term-2 write. `2+1 >= 0`, so it applies it and sets `highest = 2`.
8. The register receives the term-1 write. `1+1 >= 2`, so it applies it and sets `highest = 1`.

`applies.sent` is now `[applied(.., 2), applied(.., 1)]`. An earlier-term write was applied after a later-term one.

**Fix:** use a strict fence. Accept only when `t >= highest`, and never lower `highest`.

The default one-node scope does not reach this run, because it needs two nodes. The `fast` scope finds it.

## Not found
- `one-holder-per-term`: "no violation within" (`fast`, 10 steps). I found no run that breaks it.
- `grants.received-is-a-prefix-of-sent`: "no violation within".
- `deadlock-free`: "no violation within".
- `applies.received-is-a-prefix-of-sent`: "proved, assuming, vacuous: never triggered". It covers nothing that happens.

These are searched within scope, not proved. The run is not clean: it used a stored failed-proof cache, and 6 placeholders could not be read.
