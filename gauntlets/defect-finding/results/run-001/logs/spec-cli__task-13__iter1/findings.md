# Findings

## Bug 1: `complete-only-if-handled-by-both` is violated (confirmed by `allium-explore`, 5-step counterexample)

**Guarantee broken:** a notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberA` acknowledges on receipt (`pending(m) := true; acks.send(ack-a(m))`). It emits `handled-a` later, in the separate `work` action. The publisher treats the ack as proof of handling, so it can send `complete(m)` before A has handled `m`. `SubscriberB` handles the notice before it acks, so it doesn't have this problem.

**Sequence (one notice n1, no loss or crash needed):**
1. `publisher.publish(n1)` sends `for-a` and `for-b`.
2. A receives `for-a(n1)`. It sets `pending(n1)` and sends `ack-a(n1)`. It does not run `work`.
3. The publisher receives `ack-a(n1)` and sets `a-acked`.
4. B receives `for-b(n1)`, handles it, and sends `ack-b(n1)`.
5. The publisher receives `ack-b(n1)`. Both acks are in, so it closes the stage and sends `complete(n1)`.

`a-handled` is still empty, but `completes` contains `complete(n1)`.

**Fix:** have A send the ack only after it has handled the notice, or have it handle the notice in the receive step.

## Other claims
`a-handles-once` and `b-handles-once` showed no violation within the search scope (2 notices, 10 steps). I'm not reporting any bug for them.
