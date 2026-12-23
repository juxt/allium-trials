# Findings

## Bug 1: `complete-only-if-handled-by-both` broken — acks are counted, not tracked per subscriber

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`: a notice is marked complete only once both subscribers have handled it.

**Cause:** The Publisher keeps a single counter `acks(m)` and closes the notice (sending `complete`) when `acks(m) >= 2`. Both `from-a.receive` and `from-b.receive` increment this one counter. They don't record which subscriber acked. Subscribers re-ack every duplicate delivery, and the publisher resends on timeout. So two acks from the same subscriber reach the count of 2, and B never needs to have handled the notice.

**Run** (found by `allium-explore`; 6 steps, one notice, no message loss or crash needed):
1. `publisher.publish(n1)`: sends `for-a(n1)` and `for-b(n1)`. Stage is `open`, `sends` is 1.
2. `timer.fires`: resend. `to-a` now holds two `for-a(n1)`.
3. A receives the first `for-a(n1)`. It handles the notice (`handled-a(n1)`) and sends `ack-a(n1)`.
4. The publisher receives `ack-a(n1)`. `acks(n1)` becomes 1.
5. A receives the duplicate `for-a(n1)`. It is already done, so it sends `ack-a(n1)` again.
6. The publisher receives the second `ack-a(n1)`. `acks(n1)` becomes 2, so the stage becomes `closed` and `complete(n1)` is sent.

At the end, `completes` holds `complete(n1)` but `b-handled` is empty. B never received or handled the notice, so the guarantee fails.

**Fix:** Track acks per subscriber, for example with `acked-a(m)` and `acked-b(m)` booleans, and close only when both are true.

## Not found
`a-handles-once` and `b-handles-once` showed no violation within the explored scope (up to 10 steps). `deadlock-free` also showed none. These are search results, not proofs.
