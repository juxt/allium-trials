# Findings

No bugs found that I am confident of.

## Guarantees checked (for `production`, tolerance := 0)

- **one-holder-per-term**: The term counter lives in a `TransactionalStore`, so it survives a coordinator crash. `hand-over` increments it and sends the grant in one action. A crash wipes the in-memory `holder`, which can cause a fresh grant to the same node. That grant still gets a new term, so no term is granted twice. The coordinator has no `recovers-with`, so it never restarts after a crash anyway.
- **terms-never-go-back**: With `tolerance = 0` the register accepts a write only if `t >= highest`, then sets `highest := t`. `highest` is in a transactional store on the register's machine. `highest` and the applied value are updated in the same action, and `highest` never decreases. Applied terms are therefore non-decreasing in the order they are applied. Reordered or lost writes and grants only lead to refusals.

## Not a bug in the checked configuration

The `Register` check `t + tolerance >= highest` would break `terms-never-go-back` if `tolerance > 0`. For example, with tolerance 1, applying a term-2 write and then a term-1 write would break it. `Cluster` takes `tolerance` as a parameter but claims `Leadership` unconditionally. The only instantiation, `production`, uses `tolerance := 0`, so no run breaks the guarantee as written.
