# Findings

No bugs found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries` at the derived scope, at `fast` and `thorough`, and at `--size 2 --steps 10`.

Ledger, identical in each run:
- `complete-only-if-handled-by-both`, `a-handles-once`, `b-handles-once` and `deadlock-free`: "no violation within" the scope. These are not proofs.
- The three `received-is-a-prefix-of-sent` claims: "proved, assuming", marked "vacuous: never triggered".

Reading of the spec (my own, not a tool verdict):
- Subscribers handle a notice once, because `done` is checked before `handled` is sent.
- Complete is sent only after both acks, and each ack follows a handle.
- Abandoning closes the stage, so later acks and timer firings are ignored.
- The Broadcast guarantees are safety-only. A hub crash that is never restarted stops progress, but the guarantees do not promise progress.
