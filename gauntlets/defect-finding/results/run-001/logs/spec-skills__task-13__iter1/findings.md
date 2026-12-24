# Findings

## 1. `complete-only-if-handled-by-both` is violated (confirmed by `allium-explore`, counterexample of 5 steps)

**Guarantee broken:** a notice is marked complete only once both subscribers have handled it (`Broadcast.complete-only-if-handled-by-both`).

**Cause:** `SubscriberA` acknowledges on receipt. It sets `pending(m) := true` and sends `ack-a(m)` at once. The handling happens later in the separate `work` action, and that is when `handled-a(m)` is emitted. The publisher treats an ack as proof of handling. When both acks have arrived, it sends `complete(m)`. `SubscriberB` does not have this problem, because it handles the notice and acks in the same step.

**Run:**
1. `publisher.publish(m)` sends `for-a(m)` and `for-b(m)`.
2. A receives `for-a(m)`. It sets `pending(m)` and sends `ack-a(m)`. It has not run `work`, so no `handled-a(m)` exists.
3. B receives `for-b(m)`. It emits `handled-b(m)` and `ack-b(m)`.
4. The publisher receives `ack-a(m)`, so `a-acked` becomes true.
5. The publisher receives `ack-b(m)`, so `b-acked` is true too. It closes the stage and sends `complete(m)`.

At this point `completes` contains `complete(m)` while `a-handled` has no event for `m`. The guarantee fails. `a.work(m)` may never run at all.

**Fix:** have A emit its ack only after `work`, or make A handle and ack in one step as B does.

No other bugs found. `a-handles-once`, `b-handles-once` and `deadlock-free` showed no violation within the default scope, and I am not claiming more than that.
