# Findings

## Bug 1: `complete-only-if-handled-by-both` broken. Duplicate acks from one subscriber count as both acks

**Cause.** `Publisher` keeps one counter, `acks(m)`. Both `ack-a` and `ack-b` increment it, and the notice closes when `acks(m) >= 2`. The counter doesn't record which subscriber acknowledged. Two acks from the same subscriber are therefore enough to complete the notice.

Subscribers re-ack every resend. A resend happens after any timer firing, and this needs no message loss.

**Run** (confirmed by `allium-explore`, 6 steps, 1 Notice):
1. `publisher.publish(n1)` sends `for-a` and `for-b`. The stage becomes open and `sends` is 1.
2. `timer.fires` resends. `to-a` now holds two `for-a(n1)`.
3. A receives `for-a(n1)` for the first time. It records `handled-a` and sends `ack-a`.
4. The publisher receives `ack-a`. `acks(n1)` becomes 1.
5. A receives the duplicate `for-a(n1)`. `done` is already true, so it sends `ack-a` again.
6. The publisher receives the second `ack-a`. `acks(n1)` becomes 2, the stage becomes closed, and `complete(n1)` is sent.

B never handled n1, so `b-handled` has no `handled-b(n1)`. `complete(n1)` was nonetheless emitted, which breaks the guarantee.

**Fix.** Track acknowledgement per subscriber, for example separate `acked-a(m)` and `acked-b(m)` flags. Complete only when both are set.
