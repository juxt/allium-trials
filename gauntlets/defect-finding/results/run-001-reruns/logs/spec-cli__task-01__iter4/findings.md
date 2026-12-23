# Findings

## Bug 1: `complete-only-if-handled-by-both` is broken (a notice completes without B ever handling it)

**Cause.** `Publisher` keeps a single counter `acks(m)` and completes at `acks >= 2`. It doesn't record which subscriber acknowledged. The `from-a` and `from-b` handlers both just add 1. Subscribers re-ack every duplicate delivery, and the publisher resends to both subscribers on each timer fire. So two acks from A alone reach the threshold.

**Run** (confirmed by `allium-explore`, 6 steps, 1 Notice n1):
1. `publisher.publish`: n1 goes out to A and B. stage is open, sends is 1, and the timer is set.
2. `timer.fires`: n1 is resent to A and B. sends is 2.
3. A receives the first `for-a(n1)`, handles it (`handled-a(n1)`) and sends `ack-a(n1)`.
4. The publisher receives `ack-a(n1)`, so acks is 1.
5. A receives the duplicate `for-a(n1)`, finds it already done, and sends `ack-a(n1)` again.
6. The publisher receives the second `ack-a(n1)`. acks is 2, so stage becomes closed and `complete(n1)` is sent.

B has not handled n1 at all, because its messages are still in flight or lost. `completes` now holds `complete(n1)` but `b-handled` has no entry for n1.

**Fix.** Track acks per subscriber, for example with separate `acked-a(m)` and `acked-b(m)` booleans. Complete only when both are true.

## Not bugs
- `a-handles-once` and `b-handles-once`: no violation within scope. Subscribers dedupe with `done`.
- Not examined further: the timer-giveup path closes the notice and sends `abandoned`. Nothing stated forbids it.
