# Findings

## 1. `b-handles-once` is broken: SubscriberB only remembers the last notice

**Guarantee broken:** `Broadcast.b-handles-once`. For every notice, `b-handled` has at most one event.

**Cause:** `SubscriberA` keeps `done(m)` per notice. `SubscriberB` keeps a single `last : Notice?`
(spec.allium:137-146). It treats a `for-b(m)` as a duplicate only if `m` is the most recently handled notice. Once
any other notice has been handled, a resend of an earlier one is handled again.

**Run** (two notices, `m1` and `m2`; `Notice` is checked with 2 under `thorough`; the spec allows one loss per link):
1. The publisher runs `publish` for `m1`, then for `m2`. Each publish sends to both subscribers, and `sends` is 1 for each notice.
2. B receives `for-b(m1)`. `last` is `none`, so B sets `last := some(m1)`, emits `handled-b(m1)` and sends `ack-b(m1)`.
3. The link `back-b` uses its one allowed loss and drops `ack-b(m1)`.
4. B receives `for-b(m2)`. It sets `last := some(m2)`, emits `handled-b(m2)` and sends `ack-b(m2)`. The publisher records `b-acked(m2)`.
5. The timer for `m1` fires. `stage(m1)` is open, `sends(m1)` is 1 and below `most-sends` (3), and `b-acked(m1)` is false. The publisher resends `for-b(m1)`.
6. B receives `for-b(m1)`. `last == some(m2)`, which is not `some(m1)`, so B takes the `false` branch. It emits `handled-b(m1)` a second time.

`b-handled` now holds two `handled-b(m1)` events, so `b-handles-once` is violated. The `ideal` world doesn't need the loss to cause this. A timer firing that races an ack is enough, because `AnyTimeTimeout` may fire at any time. The `lossy` world in `production` can force it.

**Fix:** Have B keep per-notice state, as A does with `done(m)`.
