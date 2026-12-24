# Findings

No bugs found that I'm confident of.

I ran `allium-explore spec.allium --libraries libraries`. I ran it again with `--size 2 --steps 14 --numbers 2`. Both runs gave the same results:

- `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once` had no violation within scope.
- `deadlock-free` had no violation within scope.
- The three `received-is-a-prefix-of-sent` claims were proved, but vacuously, because nothing in the scope triggered them.

I also read the spec. A subscriber's `done` flag makes handling idempotent. Acks are only sent after handling. The publisher closes a notice as complete only after both acks, and the abandon path closes a notice without sending `complete`. I found no run that breaks a stated guarantee.

These are bounded-search verdicts. They are not proofs for every size.
