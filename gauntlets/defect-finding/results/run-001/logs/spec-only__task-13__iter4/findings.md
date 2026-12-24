# Findings

## 1. `complete-only-if-handled-by-both` can be broken: SubscriberA acknowledges before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A `complete(m)` event must be backed by at least one `handled-a(m)` and one `handled-b(m)`.

**Cause:** In `SubscriberA`, the `inbox.receive` handler sends `ack-a(m)` immediately. It only sets `pending(m) := true`. `handled-a(m)` is sent later, in the separate `work` action, which can run at any later step or never. `SubscriberB` handles first and acks in the same step, so B does not have this problem. The `Publisher` treats an ack as proof of handling. It closes the notice and sends `complete(m)` as soon as both acks are in (`spec.allium:67-93`).

**Sequence (no loss or crash needed):**
1. `publish(m)`. The publisher sends `for-a(m)` and `for-b(m)`, sets `stage(m) = open`, and sets the timer.
2. SubscriberA receives `for-a(m)`. It sets `pending(m) := true` and sends `ack-a(m)`. The `work(m)` action does not run.
3. SubscriberB receives `for-b(m)`. It sends `handled-b(m)` and `ack-b(m)`.
4. The publisher receives `ack-a(m)`. It sets `a-acked`, and `b-acked` is still false.
5. The publisher receives `ack-b(m)`. Now `a-acked` is true, so it sets `stage(m) := closed`, cancels the timer, and sends `complete(m)`.

The `completes` sequence now holds `complete(m)`. `a-handled` holds no `handled-a(m)`, so the count is 0 and the guarantee fails. `work(m)` has no fairness promise, so A may never handle `m`. The notice is then marked complete and never handled by A. Nothing resends it, because the stage is closed.

**Fix direction:** A should ack only once it has handled the notice. That means acking from `work`, or handling in the receive step as B does. Duplicates for an already-done notice can still be acked immediately.
