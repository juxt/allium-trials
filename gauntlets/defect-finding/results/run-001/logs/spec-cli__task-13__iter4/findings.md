# Findings

## Bug: `complete-only-if-handled-by-both` can be violated (confirmed by allium-explore, 5-step counterexample)

**Cause:** SubscriberA acknowledges a notice on receipt (`inbox.receive` sets `pending(m)` and sends `ack-a(m)`), but only emits `handled-a(m)` later, in the separate `work` action. SubscriberB handles before it acks. The publisher treats an ack as proof of handling, so it can close and send `complete(m)` while A has not handled the notice.

**Run:**
1. `publish(n1)`: the publisher sends `for-a` and `for-b`, and sets stage open.
2. A receives `for-a(n1)`: `pending(n1) := true`, sends `ack-a`. `work` does not run.
3. B receives `for-b(n1)`: handles it, sends `handled-b` and `ack-b`.
4. The publisher receives `ack-a`, then `ack-b`: stage becomes closed, and it sends `complete(n1)`.

`completes` now holds `complete(n1)` but `a-handled` is empty, so the guarantee is broken.

**Fix:** have A send the ack only after handling, as B does, or have `work` send the ack.

The other claims (`a-handles-once`, `b-handles-once`, deadlock-free) showed no violation within the default scope. I report no other bug.
