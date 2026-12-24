# Findings

No bugs found that I am confident of.

`allium-explore spec.allium --libraries libraries` was run at the default scope. It was run again with `--size 2 --numbers 2 --steps 14`.

- `debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`: no violation within scope.
- `deadlock-free`: no violation within scope.
- The three `received-is-a-prefix-of-sent` claims were proved. They were vacuous, because nothing in scope triggered them.

These are bounded searches, not proofs. The three stated guarantees have not been proved for every size.

Observation, not a confirmed bug: `seq-of` lives in volatile `scratch`. If the sender crashes, `timer.fires` finds `seq-of` is `none` and does nothing. The transfer then stays `waiting` and is never escalated. The spec declares no guarantee about this, and the spec's wiring never restarts the sender. None of the three guarantees is broken.
