# Findings

## Bug 1: `terms-never-go-back` is violated because the register fences per key, but the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. `accepted` is the single sequence `applies.sent`, which covers all keys.

**Cause:** `Register` keeps `highest(k)` separately for each key and accepts a write when `t + tolerance >= highest(k)`. A deposed node can write a key that the newer leader has not written. For that key `highest` is still 0, so the old-term write is accepted after a newer-term write to a different key.

**Run** (production settings, `tolerance = 0`; 2 nodes, 2 keys; found by `allium-explore --steps 8 --numbers 2 --size 2`; the shortest counterexample is 8 steps):
1. The coordinator runs `hand-over(n1)`, which grants term 1.
2. The coordinator runs `hand-over(n2)`, which grants term 2.
3. `nodes` receives `granted(n1,1)`, so `lease(n1) = 1`.
4. `nodes` receives `granted(n2,2)`, so `lease(n2) = 2`.
5. `n2` writes `put(n2,k2,2,v)`.
6. `n1` is deposed but has not been told. It writes `put(n1,k1,1,v)`, which its lease still allows.
7. The register receives the term-2 write. `highest(k2)` becomes 2, and `applied(n2,k2,2)` is sent.
8. The register receives the term-1 write. `1 >= highest(k1) = 0`, so it is accepted, and `applied(n1,k1,1)` is sent after `applied(n2,k2,2)`.

`accepted` now holds a term-1 entry after a term-2 entry, so `terms-never-go-back` fails.

## Related: `tolerance > 0`

With `tolerance > 0` the register also accepts older terms for the same key (`t + tolerance >= highest(k)`). This breaks the same guarantee even with a single key. `Cluster` takes `tolerance` as a parameter and satisfies `Leadership` for any value. Only `tolerance = 0` is instantiated in `production`. I did not run a `tolerance > 0` case.
