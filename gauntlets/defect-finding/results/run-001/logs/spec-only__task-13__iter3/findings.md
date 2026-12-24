# Findings

## 1. `complete-only-if-handled-by-both` can be broken: SubscriberA acknowledges before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A `complete(m)` event must be preceded by a `handled-a(m)` and a `handled-b(m)`.

**Cause:** `SubscriberA` acknowledges a notice when it receives it (`spec.allium:126-133`). In that step it sets `pending(m) := true` and sends `ack-a(m)`. It emits `handled-a(m)` only later, in the separate `work` action (`spec.allium:135-141`). `SubscriberB` handles and acknowledges in the same step, so only A is affected. The publisher treats an ack as proof of handling. It closes the notice and sends `complete(m)` once both acks have arrived (`spec.allium:67-93`).

**Run** (this needs no loss and no crash):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`.
2. SubscriberA receives `for-a(m)`. It sets `pending(m) := true` and sends `ack-a(m)`. `work(m)` does not run, which is allowed because nothing forces it to run promptly.
3. SubscriberB receives `for-b(m)`. It emits `handled-b(m)` and sends `ack-b(m)`.
4. The publisher receives `ack-a(m)` and sets `a-acked`. It then receives `ack-b(m)`, sets `stage := closed` and sends `complete(m)`.
5. `completes.sent` now contains `complete(m)`, but `a-handled.sent` has no `handled-a(m)`. The guarantee is violated at this point, and it stays violated until `work(m)` runs, if it ever does.

**Fix direction:** have SubscriberA emit `handled-a` before it acknowledges, as SubscriberB does. Alternatively, have it acknowledge only from `work`.

I found no other bug I am confident of. In particular, `a-handles-once` and `b-handles-once` hold, because `done` and `pending` guard every handling path.
