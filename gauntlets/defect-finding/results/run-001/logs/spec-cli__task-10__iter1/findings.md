# Findings

## Bug: `b-handles-once` is violated (SubscriberB deduplicates only against the last notice)

**Guarantee broken:** `Broadcast.b-handles-once`: no notice is handled by B more than once.

**Cause:** `SubscriberA` records `done(m)` per notice. `SubscriberB` keeps only `last : Notice?`. It treats a `for-b(m)` as a duplicate only if `m` is the most recent notice it handled. Once B has handled a different notice, a resend of an earlier one is handled again.

**Run** (the `production` configuration: each link loses at most 1 message, `most-sends` is 3):
1. The publisher publishes notices n1 and n2. `to-b` holds `for-b(n1)` and `for-b(n2)`, and the timers are set.
2. B receives `for-b(n1)`. It sets `last = n1`, emits `handled-b(n1)` and sends `ack-b(n1)`. `back-b` loses that ack. This is the link's one allowed loss.
3. B receives `for-b(n2)`. It sets `last = n2`, emits `handled-b(n2)` and sends `ack-b(n2)`.
4. The timer for n1 fires. `b-acked(n1)` is false, so the publisher resends `for-b(n1)`.
5. B receives `for-b(n1)`. Now `last == n2`, so it is not seen as a duplicate. B emits `handled-b(n1)` a second time.

`b-handled` now holds two `handled-b(n1)` events. `allium-explore` reports `b-handles-once` as failing in 6 steps, with 2 Notices.

**Fix:** keep per-notice state in B, as A does with `done(m : Notice) : Boolean`.

## Other claims
`complete-only-if-handled-by-both` and `a-handles-once` had no violation within the scope I searched. The tool searched 2 Notices to depth 14 and reported no violation in that scope. I did not look into any other bugs beyond that scope.
