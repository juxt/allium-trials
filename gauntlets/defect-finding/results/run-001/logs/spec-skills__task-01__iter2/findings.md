# Findings

## Bug 1: `complete-only-if-handled-by-both` broken — acks are counted, not tracked per subscriber

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both` (a notice is marked complete only once both subscribers have handled it).
The checker reports `fails (6 steps)` for it (`allium-explore spec.allium --libraries libraries`).

**Cause:** `Publisher` keeps a single counter `acks(m)`. Both `on from-a.receive` and `on from-b.receive` increment it, and the publisher closes the notice and sends `complete(m)` when `acks(m) >= 2`. It never records which subscriber acknowledged. Two acks from the same subscriber are enough to complete the notice. `SubscriberA` and `SubscriberB` deliberately re-ack every duplicate delivery, and the publisher's resends create those duplicates.

**Run** (the checker's shortest counterexample, 1 notice n1, `most-sends >= 2`):
1. `publisher.publish`: sends for-a(n1) and for-b(n1). stage = open, sends = 1.
2. `timer.fires`: the publisher resends, so to-a holds two for-a(n1) and to-b holds two for-b(n1). sends = 2.
3. A receives the first for-a(n1). It is not done yet, so it sets done, emits handled-a(n1), and acks with ack-a(n1).
4. The publisher receives ack-a(n1), so acks(n1) = 1.
5. A receives the duplicate for-a(n1). It is already done, so it acks again with ack-a(n1).
6. The publisher receives the second ack-a(n1). acks(n1) becomes 2, so it sets stage = closed and sends complete(n1).

B never received or handled the notice, so `b-handled` has no event for n1. `completes` contains complete(n1) while `b-handled` is empty for n1, which violates the guarantee. The symmetric run with only B's acks fails the same way.

**Fix direction:** track acks per subscriber (for example `acked-a(m)` and `acked-b(m)` booleans) and complete only when both are true.

## Not reported
`a-handles-once` and `b-handles-once` read "unknown within"/"no violation within" and were never exercised in the scope. I found no bug in them: the subscribers deduplicate through `done(m)`.
Because the publisher's `on crash` is a no-op and `progress` is never restarted, a hub crash leaves the publisher down for the rest of the run. That is a liveness limitation, not a stated guarantee, so I did not report it.
