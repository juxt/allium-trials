# Findings

No bugs found that I am confident of.

Checked against the `production` configuration (tolerance 0):

- **one-holder-per-term**: The term counter lives in `terms`, a `TransactionalStore`. It survives crashes and process restarts, and each `hand-over` increments it. The coordinator is `Crashable` but not `Recoverable`, so it never restarts after a crash. Losing `holder` (in `Memory`) can only cause an extra grant with a new term, never a repeated term.
- **terms-never-go-back**: The register applies a write only when `t >= highest`, and sets `highest := t`. `highest` is in a `TransactionalStore` that fails with the register's own machine, and the register never restarts. Network loss, reordering, and stale nodes cannot make it apply an earlier term after a later one.

Caveat: if `tolerance` were greater than 0, `terms-never-go-back` would fail. A write with `t + tolerance >= highest` lowers `highest`, and a later write with an even lower term is then applied. `production` uses `tolerance := 0`, so this is not a bug in the stated system.
