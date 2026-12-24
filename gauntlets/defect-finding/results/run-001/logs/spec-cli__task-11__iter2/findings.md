# Findings

## Bug 1: `terms-never-go-back` is broken because the fence is kept per key, not per register

**Guarantee broken:** `Leadership.terms-never-go-back`: once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest(k)` per key and checks `t + tolerance >= highest(k)` only against the key being written. A write of an old term to a key that has never seen a newer term is accepted, even though a newer term has already been applied to a different key. The contract's guarantee covers the whole `accepted` sequence and is not scoped to a key.

**Run** (found by `allium-explore --size 2 --numbers 2 --steps 10`; the shortest counterexample is 8 steps; `tolerance = 0`, so this is the `production` configuration):
1. The coordinator runs `hand-over(n1)`, which grants term 1 to n1.
2. The coordinator runs `hand-over(n2)`, which grants term 2 to n2. n1 is now deposed but has not been told.
3. `nodes` receives `granted(n1, 1)`, so `lease(n1) = 1`.
4. `nodes` receives `granted(n2, 2)`, so `lease(n2) = 2`.
5. n2 writes `put(n2, k2, 2, v)`.
6. The deposed n1 writes `put(n1, k1, 1, v)`.
7. `Register` receives the term-2 write. `highest(k2)` becomes 2, and `applied(n2, k2, 2)` is emitted.
8. `Register` receives the term-1 write. `highest(k1)` is 0, so `1 + 0 >= 0` holds and it is applied. `applied(n1, k1, 1)` is emitted after `applied(n2, k2, 2)`.

`accepted` now contains a term-1 apply after a term-2 apply, so the guarantee fails.

**Fix:** keep a single register-wide highest term, or restate the guarantee per key.

## Not found
`one-holder-per-term` has no violation within the scope searched (up to 2 nodes, 2 keys, numbers up to 2, 10 steps). It is not proved: the proof obligation for `coordinator.hand-over` is still open, so this is not a bug report.
