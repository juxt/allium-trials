# Findings

## 1. `complete-only-if-handled-by-both` is broken: SubscriberA acks before it handles

Guarantee (contract `Broadcast`): a notice is marked complete only once both subscribers have handled it.

Cause: `SubscriberA` acks on receipt. Its `on inbox.receive` handler sets `pending(m)` and sends `ack-a(m)` at once. The `handled-a` event is only sent later, by the separate `work` action. The publisher treats an ack as proof of handling, so it can close the notice and send `complete` before A has handled it.

The checker reports `fails (5 steps)`. Steps of the shortest run, with one Notice `n1`:
1. `publisher.publish(n1)`. `for-a` and `for-b` are sent, and the stage becomes open.
2. A receives `for-a(n1)`. A sets `pending(n1)` and sends `ack-a(n1)`. `work` has not run, so there is no `handled-a`.
3. The publisher receives `ack-a(n1)` and sets `a-acked`.
4. B receives `for-b(n1)`. B handles it and sends `handled-b` and `ack-b`.
5. The publisher receives `ack-b(n1)`. `a-acked` is already set, so it closes the notice and sends `complete(n1)`.

At the end `completes` holds `complete(n1)` while `a-handled` is empty, which violates the guarantee.

Fix: A should send its ack only after it has handled the notice. For example, move the ack into `work`.

## Not reported

`a-handles-once` and `b-handles-once` show only "no violation within" the default scope (1 Notice, 6 steps). I found no counterexample for either, so I report no bug for them.
