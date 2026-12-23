# Findings

## 1. `complete-only-if-handled-by-both` broken: SubscriberA acks before it has handled the notice

Checker verdict (`allium-explore spec.allium --libraries libraries`): `complete-only-if-handled-by-both` **fails (5 steps)**.

Cause: `SubscriberA` on `for-a(m)` sets `pending(m) := true` and sends `ack-a(m)` straight away. It sends `handled-a(m)` only later, in the separate `work` action. `SubscriberB` records `handled-b` before it acks, so B is fine. `Publisher` treats any ack as proof of handling and completes once both acks are in.

Run (no loss or crash needed):
1. `publisher.publish(m)` sends `for-a(m)` and `for-b(m)`.
2. `to-a` delivers to `a`. `a` sets `pending(m)` and sends `ack-a(m)`. `a-handled` is still empty.
3. `to-b` delivers to `b`. `b` sends `handled-b(m)` and `ack-b(m)`.
4. `from-a` delivers `ack-a(m)` to the publisher. `a-acked` is true and `b-acked` is false, so nothing completes yet.
5. `from-b` delivers `ack-b(m)`. Both acks are in, so the publisher sends `complete(m)`.

`completes` now holds `complete(m)` while `a-handled` has no `handled-a(m)`, because `a.work(m)` has not run. The guarantee is broken.

Fix: have A send the ack only when it handles the notice, as B does. Alternatively, have the guarantee and the publisher's completion rule rely on a handled signal rather than on the ack.

## Not reported
`a-handles-once` and `b-handles-once` show "no violation within" the scope. I found no bug there. The three prefix claims were vacuous.
