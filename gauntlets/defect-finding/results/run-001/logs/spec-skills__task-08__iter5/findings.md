# Findings

No bug found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries --no-cache` (default scope: 1 of each type, runs up to 6 steps):
- `one-holder-per-term`: no violation within
- `terms-never-go-back`: no violation within
- `grants.received-is-a-prefix-of-sent`: no violation within
- `deadlock-free`: no violation within
- `applies.received-is-a-prefix-of-sent`: proved, assuming, vacuous: never triggered

A wider run (`--scope thorough`, and `--size 2 --steps 10`) came back "unknown within" for the four searched claims. It was cut short, so it gives no evidence either way. No claim has a counterexample.

My own reading found nothing either. The term counter is in a transactional store, so it survives a coordinator crash. The `holder` cache is lost on a crash, but that only costs a fresh, higher term. The register's fence is also transactional. With `tolerance := 0`, a stale node's write is refused once a later term has been applied.

Not verified: the `production` design only uses `tolerance := 0`. The spec accepts any `tolerance` for `Cluster`, and a nonzero value would let writes from an earlier term through, which would break `terms-never-go-back`. I did not run that, and the spec never instantiates it, so I am not reporting it as a bug.
