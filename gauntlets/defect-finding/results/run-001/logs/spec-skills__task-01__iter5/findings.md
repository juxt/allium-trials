# Findings

## 1. A notice can be marked complete before subscriber B has handled it
Guarantee broken: `Broadcast.complete-only-if-handled-by-both`. `allium-explore` reports `fails` with a 6-step counterexample.

Cause: the publisher keeps one counter, `acks(m)`, shared by `from-a.receive` and `from-b.receive`. It closes the notice and sends `complete(m)` once the counter reaches 2. It never records which subscriber acked. Two acks from the same subscriber therefore count as "both". Subscriber A re-acks every `for-a(m)` it receives, including duplicates, so this happens easily.

Run (no message loss is needed):
1. `publish(m)`. The publisher sends `for-a(m)` and `for-b(m)`, sets `sends(m) = 1`, and sets the timer.
2. `timer.fires(m)`. The notice is still open and `sends < 3`, so the publisher resends `for-a(m)` and `for-b(m)`. Now `sends(m) = 2`.
3. A receives the first `for-a(m)`. It sets `done`, emits `handled-a(m)` and sends `ack-a(m)`.
4. A receives the second `for-a(m)`. `done` is already true, so it sends `ack-a(m)` again.
5. The publisher receives the first `ack-a(m)`. `acks(m)` becomes 1.
6. The publisher receives the second `ack-a(m)`. `acks(m)` becomes 2, `stage(m)` becomes closed, and the publisher emits `complete(m)`.

B has not handled `m` at this point: `b-handled` is empty and `for-b(m)` is still queued. This breaks the guarantee.

The same failure occurs with B's duplicate acks.

Fix: track per-subscriber acks (for example `acked-a(m)` and `acked-b(m)` booleans) and complete only when both are set.

Not reported: `a-handles-once` and `b-handles-once` show "no violation within" the scope. The other three claims, the `received-is-a-prefix-of-sent` ones, are "proved, assuming, vacuous", so they cover nothing that happens in the scope. I make no claim about them.
