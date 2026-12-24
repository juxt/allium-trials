# Findings

## Bug 1: `complete-only-if-handled-by-both` is violated (SubscriberA acks before handling)

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberA` handles a notice in two steps. On `inbox.receive` it sets `pending(m)` and sends `ack-a(m)` straight away. It emits `handled-a(m)` only later, in the separate `work` action. `Publisher` treats `ack-a` as proof that A has handled the notice. When `ack-b` arrives, the publisher sends `complete(m)` even though A has not yet handled `m`. `SubscriberB` handles a notice and acks it in the same step, so B does not have this problem.

**Counterexample.** `allium-explore` found this in 5 steps with no message loss and no crash. The instance has one Notice, `n1`.
1. `publisher.publish(n1)`. Both `for-a(n1)` and `for-b(n1)` are sent, and the stage becomes `open`.
2. `to-a.receive`. A sets `pending(n1)` and sends `ack-a(n1)`. A has not handled `n1`, and `a-handled` is still empty.
3. `from-a.receive`. The publisher sets `a-acked(n1)`. B has not acked yet, so the stage stays `open`.
4. `to-b.receive`. B sets `done(n1)`, emits `handled-b(n1)` and sends `ack-b(n1)`.
5. `from-b.receive`. The publisher sees `a-acked` already set, so it sets the stage to `closed` and sends `complete(n1)`.

At this point `completes` holds `complete(n1)`, but `a-handled` has no `handled-a(n1)`. The guarantee requires at least one. The `a.work` action can only run later.

**Fix:** Have A emit `handled-a` before it acks, as B does. Alternatively, send the ack from `work`.

## Not found
The search found no violation within its scope of 2 Notice and 10 steps of `a-handles-once` or `b-handles-once`. Those two are not proved for every size.
