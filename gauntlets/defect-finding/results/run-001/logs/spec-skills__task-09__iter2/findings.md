# Findings

No bugs found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries --no-cache` at the derived scope, at `--scope fast`, at `--scope thorough`, and at `--size 2 --steps 12`. In each run the ledger printed:

- `complete-only-if-handled-by-both`, `a-handles-once`, `b-handles-once` and `deadlock-free`: "no violation within" the scope. These are not proofs. The tool left 4 proof obligations open for `complete-only-if-handled-by-both`, and 1 each for `a-handles-once` and `b-handles-once`.
- The three `received-is-a-prefix-of-sent` claims: "proved, assuming, vacuous: never triggered". They cover nothing that happens in the scope.
- No counterexample appeared at any scope.

My own reading of the spec, which the tool did not check:

- The guarantees are all safety properties.
- A notice completes only after both acks. A subscriber acks only after it has recorded `done` and emitted its handled event.
- Each subscriber's `done` flag stops a second handled event. The subscribers are not on a failure domain, so they never lose `done`.
- Hub crashes never restart, so they stop progress but do not violate a guarantee.
- The spec states no liveness guarantee.
