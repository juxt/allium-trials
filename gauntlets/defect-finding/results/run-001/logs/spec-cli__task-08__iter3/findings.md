# Findings

No bugs found that I am confident of.

I ran `allium-explore` on `production` (tolerance 0, lossy links, one crash per machine) at the default scope and at `--size 2 --numbers 3 --steps 10`. Both runs gave "no violation within" for `one-holder-per-term`, `terms-never-go-back`, `grants.received-is-a-prefix-of-sent` and `deadlock-free`. `applies.received-is-a-prefix-of-sent` was proved, but it never triggered.

I also reasoned through the spec by hand and found no counterexample:
- `terms` is a TransactionalStore, so the term counter survives a crash. A restart of `cache` only clears `holder`, so the same node can be granted again, but under a new term.
- `fence` survives a register crash, and with tolerance 0 a write is applied only if its term is at least `highest`.

Limits on this result:
- Two runs were cut short: `--size 3 --numbers 3 --steps 14` and `--size 3 --numbers 2 --steps 12 --por` produced no ledger. I don't know whether they timed out or hit the time cap. Treat the deeper scopes as unchecked.
- Only `production` (tolerance 0) is defined. A positive tolerance would break `terms-never-go-back`, but the spec doesn't instantiate one, so I did not report it.
