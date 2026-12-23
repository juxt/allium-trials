# Findings

No bugs found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries`, at the derived scope and again with `--scope thorough --size Notice=2`.

- `complete-only-if-handled-by-both`, `a-handles-once`, `b-handles-once` and `deadlock-free`: "no violation within" the scope. These are searched, not proved. The proof attempts left open obligations.
- The three `received-is-a-prefix-of-sent` claims: "proved, assuming", but vacuous (never triggered). They cover nothing that happens.
- The run is not clean. Four library guarantees are placeholders the tool cannot read. Some failed-proof results were reused from a cache.

My own reading of the spec, which the tool did not check, found no counterexample either.

- Subscribers deduplicate through `done`, which the tool keeps across restarts. So each handles a notice at most once, even when the publisher resends.
- Completion needs both acks, and each ack follows a handled event.

Observations that do not break a stated guarantee:

- After `hub.crashes`, `publisher`, `timer` and `progress` never restart, so nothing resends or completes after a crash. No guarantee states liveness, so I report this as a note and not a bug.
- `a.done` and `b.done` are not stored in a store, so a real subscriber crash would lose them. The spec assumes subscribers never fail.
