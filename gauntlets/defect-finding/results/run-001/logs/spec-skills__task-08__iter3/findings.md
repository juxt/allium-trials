# Findings

No bugs found that I am confident of.

`allium-explore` on `spec.allium` as written (`production`: tolerance 0, lossy links, one crash per machine) gave no violation for `one-holder-per-term`, `terms-never-go-back` and `deadlock-free`. I ran it at the default scope and at `--size 2 --numbers 2 --steps 9`. A wider run (`--size 3 --numbers 3 --steps 12`) printed no ledger, so I can't count it as a result. The checker also notes that the spec's guarantees hold only within these bounds. The model has no restart, so recovery after a crash isn't explored.

Not a reported bug, but worth knowing: `Register` accepts a write when `t + tolerance >= highest` and then sets `highest := t`. With `tolerance > 0`, `terms-never-go-back` would break, because a stale write is accepted and `highest` moves backwards. `production` fixes `tolerance := 0`, so the spec as instantiated is not affected. I did not run a `tolerance > 0` instance.
