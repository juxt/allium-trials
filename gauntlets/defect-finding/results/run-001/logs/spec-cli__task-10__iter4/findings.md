# Findings

## Bug 1: `b-handles-once` broken — SubscriberB deduplicates only against the last notice

**Guarantee broken:** `Broadcast.b-handles-once` (no notice is handled by B more than once). Confirmed by `allium-explore`, which found a 6-step counterexample.

**Cause:** `SubscriberB` keeps only `last : Notice?` and treats a delivery as a duplicate only if it equals the most recent notice. `SubscriberA` keeps a per-notice `done(m)` flag, so it does not have this problem. Publisher retransmission and queue ordering let an old notice arrive again after a different notice.

**Run** (two notices n1, n2, `most-sends >= 2`, no losses needed):
1. `publish(n1)`: for-b(n1) is queued to B.
2. `publish(n2)`: for-b(n2) is queued to B.
3. `timer.fires` for n1: the publisher resends, so to-b holds [for-b(n1), for-b(n2), for-b(n1)].
4. B receives for-b(n1). `last` is none, so B handles n1 and sets `last = n1`.
5. B receives for-b(n2). It is not equal to `last`, so B handles n2 and sets `last = n2`.
6. B receives the retransmitted for-b(n1). `last = n2`, so B handles n1 a second time and emits `handled-b(n1)` twice.

**Fix:** track handled notices per notice (`done(m)`), as `SubscriberA` does.

## Other guarantees
`complete-only-if-handled-by-both` and `a-handles-once` showed no violation within the scope searched (2 notices, 14 steps). That is not a proof.
