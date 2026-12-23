# Findings

## Bug: `b-handles-once` violated (SubscriberB dedups only the last notice)

**Guarantee broken:** `Broadcast.b-handles-once` — each notice is handled by B at most once.

**Cause:** `SubscriberB` remembers only `last : Notice?`. A duplicate delivery of an older notice, after a different notice has been handled, is treated as new. `SubscriberA` keeps a per-notice `done(m)` and is unaffected.

**Trace** (2 notices, found by `allium-explore`, 6 steps, no losses or crashes needed):
1. Publisher publishes n1: `for-a(n1)` and `for-b(n1)` are sent, the timer is set.
2. Publisher publishes n2: `for-b(n2)` is queued behind `for-b(n1)`.
3. The timer for n1 fires before any ack: `for-b(n1)` is resent. Queue to B: `[n1, n2, n1]`.
4. B receives n1: handles it and sets `last = n1`.
5. B receives n2: handles it and sets `last = n2`.
6. B receives the resent n1: `last != n1`, so B handles n1 a second time, and `handled-b(n1)` is emitted twice.

**Fix:** make B keep a per-notice `done(m)` set, as A does.
