# Findings

No bugs found that I am confident of in `production`, the only configuration the spec instantiates.

## Why the two guarantees hold in `production`

- **one-holder-per-term**: the coordinator's `term` is in `terms`, a `TransactionalStore`. Its `on crash` is `()`, so it survives a coordinator crash. Every `hand-over` increments it, so grants never reuse a term. The `holder` cache is a `Memory` and is lost on a crash. The only effect is that a node may get a fresh, higher term, which does not break the guarantee.
- **terms-never-go-back**: `highest` is in `fence`, also a `TransactionalStore`, and survives a register crash. With `tolerance := 0` a write is applied only if `t >= highest`, and applying it sets `highest := t`. So the applied terms never decrease. Stale writes from deposed nodes are refused.

## Observation (not reported as a bug)

`Cluster` takes `tolerance` as a parameter but claims `Leadership` for any value. With `tolerance >= 1` the register can apply a write of term `t` when `highest` is `t + tolerance`, and then set `highest := t`. That lowers `highest`, so terms-never-go-back can break. For example, with tolerance 1, apply term 2, then apply term 1 from a deposed node. `production` fixes `tolerance := 0`, so I did not report it.
