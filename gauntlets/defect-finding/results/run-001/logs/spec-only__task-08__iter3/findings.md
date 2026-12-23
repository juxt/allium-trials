# Findings

I found no bugs I'm confident of in `spec.allium` as instantiated by `production`.

## Guarantees checked

- **one-holder-per-term**: This holds. `Coordinator.term` lives in `terms`, a `TransactionalStore` whose `on crash` is `() -> ()`, so it survives crashes and process restarts. The only volatile state is `cache.holder`, which is a `Memory`. Losing it, whether by a spontaneous `process-restarts` or a crash, can only cause a redundant re-grant to the same node. That re-grant still gets a fresh term. `Coordinator` is only `Crashable`, never `Recoverable`, so it never restarts with stale state.
- **terms-never-go-back**: This holds for `production`, which uses `tolerance := 0`. `Register` accepts a write only when `t >= highest` and then sets `highest := t`. `highest` is therefore monotone, and the sequence of `applies` has non-decreasing terms. `highest` and `value(k)` are both in `fence`, a `TransactionalStore`, so a register crash does not tear them. Message loss on the links only drops writes. It cannot reorder or duplicate them.

## Caveat (not a bug in `production`)

`Register` accepts a write when `t + tolerance >= highest`. With `tolerance > 0` a lower term can be applied after a higher one, which breaks terms-never-go-back. The only instantiation, `production`, sets `tolerance := 0`, so I'm not reporting this as a bug.
