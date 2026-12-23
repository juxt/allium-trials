# Findings

## 1. `b-handles-once` is broken: SubscriberB's dedup remembers only the last notice

Guarantee broken: `Broadcast.b-handles-once`. Each notice should be handled by B at most once.

`SubscriberB` remembers only `last : Notice?`, the most recent notice it handled. `SubscriberA` keeps a per-notice `done(m)` flag, so it does not have this problem. A resend of an older notice therefore looks new to B once B has handled another notice in between.

Steps (2 Notices, `production` design). The checker reports this as "fails (6 steps)":
1. `publisher.publish(n1)` sends `for-b(n1)`.
2. `publisher.publish(n2)` sends `for-b(n2)`.
3. `timer.fires` for n1. n1 is still open and neither ack has arrived, so the publisher resends `for-b(n1)`. `to-b` now holds [n1, n2, n1].
4. B receives `for-b(n1)`. `last` is none, so B handles n1 and sets `last = n1`.
5. B receives `for-b(n2)`. B handles n2 and sets `last = n2`.
6. B receives the resent `for-b(n1)`. `last == some(n2)`, so B handles n1 a second time and emits a second `handled-b(n1)`.

`b-handled` now holds [n1, n2, n1], so `b-handles-once` fails for n1. No message loss or crash is needed. At scope size 1 the search found no violation, because duplicates are only visible with at least 2 notices.

Fix: give B a per-notice `done(m)` flag, as A has.

Checker evidence: `allium-explore spec.allium --libraries libraries --size Notice=2 --steps 14` reports `b-handles-once  fails  6`. The other claims showed "no violation within" or "proved, assuming, vacuous: never triggered". These are not proofs.
