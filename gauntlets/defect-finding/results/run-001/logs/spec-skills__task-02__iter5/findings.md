# Findings

No bugs found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries` at the default scope, then at size 2 with 14 steps,
and at size 1 with 16 steps and numbers up to 2. In every run, `debited-at-most-once`, `credited-at-most-once`,
`completed-only-if-credited` and `deadlock-free` showed "no violation within" the scope. The three
`received-is-a-prefix-of-sent` claims were proved, but vacuously, because nothing triggered them.

I also read the spec by hand and found no counterexample:
- The `Sender` moves `step` out of `idle` in the same action that sends the debit, so a transfer is debited once.
- The `Receiver` dedups on a journaled `seen(seq)`, and sequence numbers are unique per transfer, so a transfer is credited once.
- An ack is sent only after the receiver's credit, so completion implies a credit.

Caveats, none of which is a broken stated guarantee:
- No component has `Recoverable`, so a crash is permanent. After a sender restart, `scratch.seq-of` would be lost and the timer handler would silently stop retrying. The spec never reaches a restart, so this cannot be exercised.
- The search is bounded, so these are "no violation within scope" verdicts and not proofs.
