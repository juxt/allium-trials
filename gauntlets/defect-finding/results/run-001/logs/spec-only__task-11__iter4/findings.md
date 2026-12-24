# Findings

## Bug 1: the fence is per key, but `terms-never-go-back` is global

**Guarantee broken:** `terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The guarantee quantifies over all of `applies.sent`, with no per-key restriction.

**Cause:** the register keeps `highest(k)` per key. A deposed node can write to a key that has never seen the newer term, and that write is applied.

**Run** (`production`, `tolerance = 0`, no loss or crashes needed; needs at least 2 nodes and 2 keys):
1. The coordinator runs `hand-over(A)`. This sends `granted(A, 1)`, and A receives it, so `lease(A) = some(1)`.
2. The coordinator runs `hand-over(B)`. This sends `granted(B, 2)`, and B receives it.
3. B runs `write(B, k1, 2, v)`. The register applies it, since 2 >= `highest(k1)` = 0. Now `highest(k1) = 2` and `applies.sent = [applied(B, k1, 2, v)]`.
4. A is deposed but not told. It runs `write(A, k2, 1, v)`, which is allowed because `lease(A) == some(1)` and `written(A, k2) != some(1)`.
5. The register receives `put(A, k2, 1, v)`. `highest(k2)` is 0 and 1 >= 0, so it applies the write and sends `applied(A, k2, 1, v)`.

`accepted` is now `[applied(.., 2), applied(.., 1)]`. The second event is an earlier term applied after a later one, so the guarantee fails.

## Bug 2 (latent): `tolerance > 0` also breaks the same guarantee

The register's check is `t + tolerance >= highest(k)`. `Cluster` takes `tolerance` as a parameter and claims `Leadership` for any value. With `tolerance = 1` and `highest(k) = 2`, a `put` with term 1 is applied. `production` uses `tolerance := 0`, so this does not occur in the checked instance. It is a defect in the generic `Cluster` claim.

## Checked and found sound

- **`one-holder-per-term`:** `term` is incremented and granted in one action. It is held in a `TransactionalStore`, whose crash is a no-op, so the counter never rewinds. Link loss only drops grants.
- **Per-key ordering:** within a single key the fence works at `tolerance = 0`.
