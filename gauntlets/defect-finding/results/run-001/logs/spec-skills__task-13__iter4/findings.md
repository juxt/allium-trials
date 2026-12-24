# Findings

Checked with `allium-explore spec.allium --libraries libraries`. The tool printed `fails` (5 steps) for this claim.

## Bug 1: `complete-only-if-handled-by-both` is broken because SubscriberA acks before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberB` handles the notice, emits `handled-b`, and then acks, all in one step. `SubscriberA` works differently. On `for-a(m)` it sets `pending(m)` and sends `ack-a(m)` straight away. The `handled-a` event is only emitted later, by the separate `work` action. The publisher treats an ack as proof that the notice was handled. So `complete(m)` can be sent while `a` has not yet handled `m`.

**Counterexample** (the checker's shortest, 5 steps, 1 Notice `n1`):
1. `publisher.publish(n1)`. The publisher sends `for-a(n1)` and `for-b(n1)`, and `stage` becomes `open`.
2. `to-a.receive`. `a` receives `for-a(n1)`, sets `pending(n1)` and sends `ack-a(n1)`. It has not handled the notice.
3. `from-a.receive`. The publisher gets `ack-a(n1)` and sets `a-acked`.
4. `to-b.receive`. `b` sets `done(n1)`, emits `handled-b(n1)` and sends `ack-b(n1)`.
5. `from-b.receive`. The publisher gets `ack-b(n1)`. Both acks are in, so `stage` becomes `closed` and `complete(n1)` is sent.

At the end, `completes` holds `complete(n1)` and `a-handled` is empty, because `a.work` never ran. The guarantee is violated.

**Fix direction:** `a` should ack only after it has handled the notice, in the same way `SubscriberB` does. Alternatively, `a` should emit `handled-a` before or together with the ack.

## Not reported

- `a-handles-once` and `b-handles-once` read "no violation within" the default scope (1 Notice, 6 steps). That is not a proof, and I found no counterexample.
- The three `received-is-a-prefix-of-sent` provider claims are "proved, assuming ... vacuous: never triggered".
