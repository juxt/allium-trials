# Findings

## Bug: `b-handles-once` is broken (SubscriberB deduplicates on only the last notice)

**Guarantee broken:** `b-handles-once`: for every notice, `b-handled` contains at most one event.

**Cause:** `SubscriberA` remembers every notice it has handled (`done(m)`). `SubscriberB` keeps a single `last : Notice?`. A resend of an earlier notice is treated as new if any other notice reached B after it. B then emits `handled-b(m)` a second time.

**Run:** (two notices, n1 and n2; no message loss is needed. `allium-explore spec.allium --libraries libraries --size 2 --steps 14` reports the failure at 6 steps.)
1. `publish(n1)`: `for-b(n1)` goes into `to-b`, and the timer is set for n1.
2. `publish(n2)`: `for-b(n2)` goes into `to-b`, and the timer is set for n2.
3. `timer.fires(n1)` before any ack arrives. The timer can fire at any time. n1 is still `open` and `sends(n1) < 3`, so the publisher resends `for-b(n1)`. `to-b` now holds n1, n2, n1.
4. B receives `for-b(n1)`. `last` is none, so it sets `last := n1` and emits `handled-b(n1)`.
5. B receives `for-b(n2)`. It sets `last := n2` and emits `handled-b(n2)`.
6. B receives the resent `for-b(n1)`. `last == some(n2)` is not `some(n1)`, so B emits `handled-b(n1)` again.

`b-handled` now holds two events for n1. The same run can happen after a real loss of an ack followed by a resend.

**Fix:** keep a per-notice `done(m)` set in SubscriberB, as SubscriberA does.

## Checked, no bug found
- `a-handles-once` and `complete-only-if-handled-by-both`: no violation within the scope searched (2 notices, 14 steps). Neither claim is proved for every size.
- `deadlock-free`: no violation within the same scope.
