# Findings

No bugs found that I am confident of.

## What was checked
- `allium-explore spec.allium --libraries libraries` (default scope): `debited-at-most-once`, `credited-at-most-once`, `completed-only-if-credited` and deadlock-freedom report no violation within scope.
- Wider scope (Transfer=2, numbers 2, 14 steps): the same result. One re-check without the "together" assumption on `sender-machine` was cut short, with no violation found.
- Widest scope (Transfer=3, numbers 3, 18 steps): inconclusive ("unknown within"). That is a limit of the search, not a finding.

## Reasoning from the spec
- Crashes are permanent in this model. No component is wired with `recovers-with` or `Recoverable`, so a crashed sender or receiver never restarts.
- The sender keeps `seq-of` in volatile `Memory`. If the sender could restart, `seq-of` would be `none` after the restart. A waiting transfer would then never be retried or escalated. That would be a liveness problem, not one of the stated guarantees, and no run of the spec as written reaches it.
- The receiver deduplicates by sequence number in a transactional ledger. Marking a sequence as seen, sending the credit and sending the ack happen in one step, so at-most-once credit holds. An ack is only sent after the credit, so `completed-only-if-credited` holds.
- The sender can escalate as `unresolved` while a late credit still lands. No stated guarantee forbids that.

## Caveats
- Three prefix claims are vacuous: nothing in scope triggers them.
- The search is bounded, so this is not a proof for all sizes.
