# Findings

## Bug 1: `complete-only-if-handled-by-both` is broken (duplicate acks from one subscriber are counted as acks from both)

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`: a notice is marked complete only once both subscribers have handled it.

**Cause:** `Publisher` keeps a single counter `acks(m)` and closes the notice when `acks(m) >= 2`. It counts acks from `from-a` and `from-b` together and doesn't check which subscriber sent them. `SubscriberA` also acks every `for-a(m)` it receives, including duplicates it has already handled. A resend (`timer.fires`) therefore makes A send two acks, and the publisher reads those two acks as one from each subscriber.

**Counterexample** (found by `allium-explore`, 6 steps, one notice `n1`):
1. `publisher.publish`: sends `for-a(n1)` and `for-b(n1)`, stage `open`, sends = 1.
2. `timer.fires`: resends `for-a(n1)` and `for-b(n1)`, sends = 2.
3. A receives the first `for-a(n1)`, handles it, and acks. `a-handled` now holds `handled-a(n1)`.
4. The publisher receives `ack-a(n1)`, so acks = 1.
5. A receives the duplicate `for-a(n1)`, which is already done, and sends `ack-a(n1)` again.
6. The publisher receives the second `ack-a(n1)`, so acks = 2. It sets stage to `closed` and sends `complete(n1)`.

B has never handled `n1` (`b-handled` is empty), yet `complete(n1)` was sent. The guarantee is violated.

**Fix direction:** track acks per subscriber, for example with `acked-a(m)` and `acked-b(m)` booleans, and complete only when both are set.

## Not found
`a-handles-once` and `b-handles-once` had no violation within the searched scope: 2 Notice, 12 steps. They were not proved for every size. The subscribers' `done` flags appear to protect them.
