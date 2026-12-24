# Findings

## Bug 1: `complete-only-if-handled-by-both` can be broken (SubscriberA acks before handling)

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberA` handles `inbox.receive` by setting `pending(m) := true` and sending `ack-a(m)` straight away. The `handled-a` event is sent later, in the separate `work` action. The publisher counts an ack as proof of handling, so it can complete a notice before A has handled it.

**Run** (the checker found this in 5 steps with the default scope):
1. The publisher runs `publish(n1)`. It sends `for-a` and `for-b`, and `stage` becomes `open`.
2. A receives `for-a(n1)`. `pending(n1)` becomes true and `ack-a(n1)` is sent. `work` has not run, so there is no `handled-a` event.
3. B receives `for-b(n1)`. It handles the notice and sends `handled-b` and `ack-b`.
4. The publisher receives both acks. `stage(n1)` becomes `closed` and `complete(n1)` is sent.
5. The `completes` sequence now holds `complete(n1)`, but `a-handled` is empty.

**Fix:** A should send its ack only after it has handled the notice, in the same step as `handled.send`. Alternatively, handle the notice directly on receipt, as B does.

## Checked, no bug found
`a-handles-once` and `b-handles-once` showed no violation within the scope. The `work` action is guarded by `pending`, so A handles each notice at most once.
