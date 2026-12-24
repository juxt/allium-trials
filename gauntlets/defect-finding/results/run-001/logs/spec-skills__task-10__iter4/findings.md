# Findings

## Bug 1: `b-handles-once` broken — SubscriberB dedups only against the last notice

**Guarantee broken:** `Broadcast.b-handles-once` (no notice is handled by B more than once).
`SubscriberA` keeps a per-notice `done(m)` flag. `SubscriberB` keeps only `last : Notice?`, so it recognises a
duplicate only if it is of the most recently handled notice. The publisher resends, and links are FIFO but a
resend can arrive after a later notice.

**Run** (confirmed by `allium-explore spec.allium --libraries libraries --size Notice=2 --steps 14`; shortest counterexample, 6 steps, no loss needed):
1. `publish(n1)`: to-b = [for-b(n1)]
2. `publish(n2)`: to-b = [for-b(n1), for-b(n2)]
3. `timer.fires` for n1 (not yet acked): to-b = [n1, n2, n1] (resend)
4. B receives for-b(n1): last := n1, handled-b(n1) emitted
5. B receives for-b(n2): last := n2, handled-b(n2) emitted
6. B receives the resent for-b(n1): last (n2) != n1, so B handles n1 again, giving a second handled-b(n1).

**Fix:** make B track a per-notice `done(m)` like A.

## Not found
`complete-only-if-handled-by-both` and `a-handles-once` showed no violation within the scope searched (2 notices, 14 steps). That is a bounded search, not a proof.
