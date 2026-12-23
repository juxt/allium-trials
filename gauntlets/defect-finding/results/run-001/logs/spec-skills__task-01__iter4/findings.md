# Findings

## 1. `complete-only-if-handled-by-both` is broken: acks are counted, not tracked per subscriber

**Guarantee:** a notice is marked complete only once both subscribers have handled it (`Broadcast.complete-only-if-handled-by-both`).

**Cause:** `Publisher` keeps one counter `acks(m)` and closes the notice at `acks(m) >= 2`. Both the `ack-a` handler and the `ack-b` handler increment it. Nothing records which subscriber acked. `SubscriberA` re-acks every duplicate `for-a`, and the publisher resends on timer fires, so two acks from A are enough to complete the notice.

**Trace** (confirmed by `allium-explore`, 6 steps, 1 Notice, no message loss needed):
1. `publisher.publish(n1)` sends `for-a(n1)` and `for-b(n1)`. The stage is `open` and `sends` is 1.
2. `timer.fires` resends `for-a(n1)` and `for-b(n1)`. `sends` is 2.
3. A receives `for-a(n1)`. It sets `done`, emits `handled-a(n1)` and sends `ack-a(n1)`.
4. The publisher receives `ack-a(n1)`. `acks` becomes 1.
5. A receives the duplicate `for-a(n1)`. `done` is already true, so it sends `ack-a(n1)` again.
6. The publisher receives the second `ack-a(n1)`. `acks` becomes 2, the stage becomes `closed`, and it emits `complete(n1)`.

B has never received or handled `n1`, so `b-handled` is empty. `complete(n1)` is in `completes` anyway, which violates the guarantee.

**Fix:** track acks per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans. Complete only when both are true.

## Checked, no bug found
- `a-handles-once` and `b-handles-once`: no violation within the scope (1 Notice, 6 steps). They are not proved.
- Possible issue, not claimed: the timeout path closes the notice and sends `abandoned`. It has no stated guarantee, so I did not report it.
