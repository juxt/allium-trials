# Findings

## Bug 1: `complete-only-if-handled-by-both` is broken by counting acks instead of tracking who acked

**Guarantee broken:** `complete-only-if-handled-by-both`. A `Complete` is emitted only after both subscribers have handled the notice.

**Cause:** `Publisher` keeps one counter, `acks(m)`. Both `ack-a` and `ack-b` increment it, and the notice closes at `acks(m) >= 2`. Nothing records which subscriber sent the ack. A subscriber re-acks every duplicate `for-X` it receives, and the publisher resends on timer fire, so two acks from the same subscriber can close the notice.

**Counterexample.** The checker found it in 6 steps (the shortest, with the default scope of 1 notice). The link loss budget isn't used.
1. `publisher.publish` sends `for-a(n1)` and `for-b(n1)`. `stage` is open and `sends` is 1.
2. `timer.fires` resends. `to-a` now holds two `for-a(n1)`.
3. A receives the first `for-a(n1)`. It handles it (`handled-a(n1)`) and sends `ack-a(n1)`.
4. The publisher receives `ack-a(n1)`. `acks` is 1.
5. A receives the second `for-a(n1)`. It is already done, so it sends `ack-a(n1)` again.
6. The publisher receives the second `ack-a(n1)`. `acks` is 2, so `stage` becomes closed and `complete(n1)` is sent.

B never received `for-b(n1)`, so `b-handled` is empty. `complete(n1)` has no matching `handled-b`.

**Fix:** track acks per subscriber, with separate `acked-a(m)` and `acked-b(m)` booleans. Close only when both are true.

## Not found
`a-handles-once` and `b-handles-once` showed no violation within scope. The three prefix claims were proved, but vacuously. I report no other bugs.
