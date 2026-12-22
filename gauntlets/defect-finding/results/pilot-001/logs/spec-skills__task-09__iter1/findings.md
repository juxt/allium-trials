# Findings

No bugs found. `allium-explore spec.allium --libraries libraries` (default scope, then --size 2 --numbers 2 --steps 14) gave no counterexample for `complete-only-if-handled-by-both`, `a-handles-once`, `b-handles-once` or `deadlock-free`. Verdicts are "no violation within scope", not proofs. The three queue-prefix claims were proved but vacuous (never triggered).

Not a bug: after a hub crash the publisher is never restarted, so a notice may never complete. The spec states no liveness guarantee, so nothing is broken.
