# Findings

## 1. `complete-only-if-handled-by-both` can be broken because SubscriberA acknowledges before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `SubscriberA` on `inbox.receive` only sets `pending(m) := true` and sends `ack-a(m)` straight away. Handling is a separate action, `work`, which emits `handled-a(m)` later. `Publisher` treats an ack as proof of handling. When both acks have arrived it sets `stage := closed` and sends `complete(m)`. `SubscriberB` does not have this problem, because it emits `handled-b` before it acks.

**Run:**
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, and sets `stage(m) = open`.
2. `SubscriberA` receives `for-a(m)`. It sets `pending(m) = true` and sends `ack-a(m)`. It does not run `work(m)`.
3. `SubscriberB` receives `for-b(m)`. It emits `handled-b(m)` and sends `ack-b(m)`.
4. `Publisher` receives `ack-a(m)` and sets `a-acked`. It then receives `ack-b(m)`, sets `stage := closed`, and sends `complete(m)`.
5. `completes.sent` now contains `complete(m)`, but `a-handled.sent` has no `handled-a(m)`. `work(m)` has not run, and nothing obliges it to run first.

This happens in the ideal world, with no loss and no crash. Every ack in the run arrives, and the ordering is just a scheduling choice. In this run `complete(m)` is emitted while A has not handled `m`.

**Fix direction:** `SubscriberA` should ack only after it handles, as `SubscriberB` does. It could also send the ack from inside `work`.

## Checked and found to hold

- `a-handles-once` and `b-handles-once`. The `done` and `pending` guards stop duplicate deliveries from causing a second `handled` event.
- A timer that fires late or escapes a cancel is ignored, because `timer.fires` checks `stage == open`.
- `abandoned` and `complete` are mutually exclusive for a notice, because both move the stage out of `open`.
