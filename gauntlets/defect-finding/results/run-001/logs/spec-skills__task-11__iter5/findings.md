# Findings

## 1. `terms-never-go-back` is broken: the fence is per key, the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier
term is applied after it. The guarantee covers all of `applies.sent`, whatever the key. The spec's own header says the
register "refuses writes from an earlier term than one it has accepted".

**Cause:** `Register` keeps `fence.highest(k : Key)` per key. It refuses a write only if its term is below the highest
term accepted *for that same key*. A deposed node that writes to a different key than the new leader passes the check.
`Nodes.write` allows this, because `written(n, k)` is also per key and nothing stops a deposed node from writing.
Nothing in the spec tells a node it has been deposed.

**Run:** this is the checker's shortest counterexample, 8 steps, on the spec as written (`production`, tolerance 0, with
`--numbers 3 --steps 14 --size Node=2`). The instance has nodes n1 and n2 and keys k1 and k2.
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2. n1 has been deposed but is not told.
3. n1 receives `granted(n1, 1)`, so its lease is 1.
4. n2 receives `granted(n2, 2)`, so its lease is 2.
5. n2 runs `write(k2, term 2, v0)`.
6. The deposed n1 runs `write(k1, term 1, v0)`. Its lease is still 1 and `written(n1, k1)` is unset, so the guard passes.
7. The register receives `put(n2, k2, 2, 0)`. `highest(k2)` goes from 0 to 2 and `applied(n2, k2, 2, 0)` is sent.
8. The register receives `put(n1, k1, 1, 0)`. `highest(k1)` is 0, so 1 >= 0 passes. `applied(n1, k1, 1, 0)` is sent.

`applies.sent` is now [term 2, term 1], so a term-1 write was applied after a term-2 write.

**Why only one key is not enough:** the search at the default scope (1 Key, tolerance 0) reports no violation. The bug
needs two keys.

**Fix directions:**
- Fence on a single register-wide highest term, or
- narrow the guarantee to "per key".

## Note: `tolerance`

`Cluster` takes a `tolerance` parameter, and `Register` accepts a write when `t + tolerance >= highest(k)`. Any
tolerance above 0 lets a write of an earlier term through even on one key. The only instance, `production`, uses 0, so
this is not a bug in the instantiated design. The guarantee would be false for every `tolerance > 0`.

## Not confirmed

`one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` showed no violation. The searches at
the wider scope were cut short, so this is not a proof.
