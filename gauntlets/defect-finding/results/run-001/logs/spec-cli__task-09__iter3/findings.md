# Findings

No bugs found that I am confident of.

The three guarantees of `Broadcast` are `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once`. I checked each with `allium-explore` at the default scope, at the spec's `thorough` scope, and at `--size 2 --numbers 2 --steps 14`. None produced a counterexample, and `deadlock-free` also had no violation. The three prefix claims were proved, but vacuously, because nothing in the scope triggered them.

Why the guarantees hold:
- A subscriber sends its ack and its handled event in the same step. The publisher can only complete a notice after it has received both acks, so both handled events must already exist.
- Each subscriber keeps a `done` flag. A resent notice is only re-acked and never handled a second time.

Limits of this check: the search is bounded, so this is not a proof for every size. The re-check without the "together" failure assumption on `hub` was cut short at the wider scope. No run it did explore broke a verdict.
