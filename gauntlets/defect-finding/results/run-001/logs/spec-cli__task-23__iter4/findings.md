# Findings

No bugs found that I am confident of.

`allium-explore` found no violation of `one-holder-per-term`, `terms-never-go-back`, `grants.received-is-a-prefix-of-sent` or `deadlock-free`. That was at the default scope and at `--size 2 --numbers 1 --steps 12`. The `applies` prefix claim was proved, but it is vacuous because nothing in scope triggered it. A wider run (`--size 3 --numbers 2 --steps 14`) did not finish within the time limit, so it settled nothing.

Things I looked at and did not count as bugs:
- `Register` keeps `highest` in `Memory`, so a register crash resets it to 0, and an old-term write could then be accepted. The ledger says a crashed `register` is never started again, so this cannot happen in the modelled runs.
- With `tolerance > 0`, `Register` sets `highest := t` even when `t < highest`. That would break `terms-never-go-back`. The only configuration, `production`, uses `tolerance := 0`, so it does not occur.
