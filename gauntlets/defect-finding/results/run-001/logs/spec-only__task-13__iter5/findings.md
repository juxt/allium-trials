# Findings

## 1. `complete-only-if-handled-by-both` can be broken: SubscriberA acknowledges before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** In `SubscriberA`, the `inbox.receive` rule sends `ack-a(m)` as soon as the notice arrives. It only sets `pending(m) := true`. It does not send `handled-a(m)` at that point. The `handled-a` event comes later, from the separate `work` action. `SubscriberB` does the opposite and sends `handled-b` before `ack-b`. The Publisher treats an ack as proof of handling.

**Sequence:**
1. `publish(m)` sends `for-a(m)` and `for-b(m)`.
2. A receives `for-a(m)`. It sets `pending(m)` and sends `ack-a(m)`. `work(m)` has not run, so `a-handled` is empty.
3. B receives `for-b(m)`. It sends `handled-b(m)` and then `ack-b(m)`.
4. The Publisher receives both acks. `stage(m)` is `open`, so it sets `stage(m) := closed` and sends `complete(m)`.
5. `complete(m)` is now in `completes`, but there is no `handled-a(m)` in `a-handled`. The guarantee requires at least one.

`work(m)` is an ordinary action with no promise that it runs. If it never runs, A never handles `m` and the notice is still marked complete. If it runs later, the completion still came before the handling.

**Fix direction:** A should acknowledge only after, or in the same step as, handling. For example, `handled-a` could be sent in the receive rule, as B does.
