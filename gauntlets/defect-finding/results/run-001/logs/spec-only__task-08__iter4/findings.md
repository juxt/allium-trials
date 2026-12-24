# Findings

No bugs found that I am confident of.

I checked the two `Leadership` guarantees against the one configuration the spec instantiates, `production` (`tolerance := 0`, with each link allowed to lose at most one message).

- **`one-holder-per-term`** holds. The term counter lives in `terms`, a `TransactionalStore` that survives a coordinator crash. Only the `holder` cache is lost in a crash. After a crash the coordinator may hand the lease over again, but it does so with a fresh, larger term. The coordinator never restarts, because it is `Crashable` but not `Recoverable`.
- **`terms-never-go-back`** holds. The register accepts a write only if `t >= highest`, and it then sets `highest := t`. `highest` lives in `fence`, a `TransactionalStore` that survives a register crash. A deposed node's write carries a lower term, so it is refused. Reordering or loss of grants can only leave a node holding an older lease, and the register refuses the writes that lease produces.

One thing is not a bug in `production`, but I'm noting it. `Cluster` declares that it satisfies `Leadership` for any `tolerance`. For `tolerance > 0` the register's check `t + tolerance >= highest` accepts a term below `highest`. It then lowers `highest := t`, so `terms-never-go-back` would break. No configuration in the spec uses `tolerance > 0`, so I'm not reporting this as a run of the system.
