# Findings

I found no bugs I'm confident of. I did not find a run that breaks any of the three `Broadcast` guarantees.

## Why each guarantee holds

- **`complete-only-if-handled-by-both`**
  - `Publisher` sends `complete(m)` only when `a-acked(m)` and `b-acked(m)` are both true.
  - Those flags are set only by `ack-a` and `ack-b`.
  - Only the subscribers send acks, and each sends one only after it has recorded `handled-*` for `m`, or after `done(m)` is already true.
  - An ack for a notice that was never published is ignored, because the stage check `stage(m) == open` fails.
  - A notice that has been abandoned or completed has stage `closed`. So `complete` and `abandoned` can't both be sent for one notice.
- **`a-handles-once` and `b-handles-once`**
  - Each subscriber guards `handled.send` with its `done(m)` flag.
  - The subscribers don't fail with `hub`, so `done` is never reset.
  - Resends, duplicate deliveries and late acks therefore produce at most one `handled-*` event per notice.
- **Hub crash**
  - The `Publisher` state sits in `TransactionalStore`, which keeps its contents across a crash. A crash therefore can't produce a spurious `complete`.
  - A crash does clear the `AnyTimeTimeout` armed state. A notice left `open` is then never resent or abandoned.
  - That is a liveness gap, not a safety bug. No stated guarantee promises progress, and `Machine` and `Crashable` explicitly promise none.

## Observations, not bugs

These break no stated guarantee, so I haven't counted them as bugs.

- The header comment says the publisher resends "to a subscriber that has not acknowledged". The code resends to both subscribers on every timer firing. Subscriber deduplication makes this harmless.
- Nothing in the spec guarantees a notice eventually reaches `complete` or `abandoned`. The timer lost in a hub crash, and the hub never restarting, can both leave a notice stuck.
