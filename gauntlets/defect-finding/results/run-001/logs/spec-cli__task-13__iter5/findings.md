# Findings

## 1. `complete-only-if-handled-by-both` broken: SubscriberA acks before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberA` sends `ack-a(m)` as soon as it receives `for-a(m)`. At that point it only sets `pending(m) := true`. The `handled-a(m)` event is emitted later, by the separate `work` action. `Publisher` treats the ack as proof of handling and sends `complete(m)` once it holds both acks. `SubscriberB` does not have this problem. It emits `handled-b` before it acks, in the same step.

**Counterexample.** `allium-explore` found it in 5 steps with one Notice, `n1`, in the `production` configuration:
1. `publisher.publish(n1)`. `for-a(n1)` and `for-b(n1)` are queued, and the stage becomes `open`.
2. `a` receives `for-a(n1)`. It sets `pending(n1)` and sends `ack-a(n1)`. It has not handled the notice, so `a-handled` is still empty.
3. The publisher receives `ack-a(n1)` and sets `a-acked(n1)`.
4. `b` receives `for-b(n1)`. It sets `done`, emits `handled-b(n1)` and sends `ack-b(n1)`.
5. The publisher receives `ack-b(n1)`. Both acks are now set, so it closes the notice and emits `complete(n1)`.

`a.work(n1)` has never run. `completes` holds `complete(n1)`, but `a-handled` has no `handled-a(n1)`, so the guarantee is violated.

**Fix:** have A ack only after it handles. Alternatively, handle in the receive step, as B does.

## Not reported
- `a-handles-once` and `b-handles-once`: no violation within the scope searched (up to 14 steps, 2 Notices). I did not find a bug in them.
- The proof-obligation residues the checker lists are not counterexamples. The only claim the search refuted is #1.
