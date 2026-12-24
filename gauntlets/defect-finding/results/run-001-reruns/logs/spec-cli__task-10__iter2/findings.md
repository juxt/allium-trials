# Findings

## Bug: `b-handles-once` violated (SubscriberB dedups only on the last notice)

Guarantee broken: `Broadcast.b-handles-once` (no notice is handled by B more than once). `allium-explore` reports it failing (shortest run 6 steps, 2 Notices, `production`); `a-handles-once` holds.

`SubscriberB` keeps `last : Notice?` and treats a delivery as a duplicate only if it equals the most recent notice. `SubscriberA` keeps a per-notice `done`.

Sequence (n1, n2 are Notices):
1. Publisher publishes n1 and n2. `for-b(n1)` and `for-b(n2)` are sent, and `sends` is 1 for each.
2. B receives `for-b(n1)`. `last` = n1, it emits `handled-b(n1)` and sends `ack-b(n1)`.
3. The link `back-b` loses `ack-b(n1)`. It may lose one message, and `lossy` allows this.
4. B receives `for-b(n2)`. `last` = n2, it emits `handled-b(n2)` and acks.
5. The timer fires for n1. B has not acked, so the publisher resends `for-b(n1)`.
6. B receives `for-b(n1)`. `last` (n2) is not n1, so B emits `handled-b(n1)` a second time.

Fix: B should keep per-notice state, like A's `done(m)`, in place of a single `last`.
