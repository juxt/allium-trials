# Findings

No bugs found that I'm confident of.

The spec states three guarantees, in `Broadcast`. I checked each against `Publisher`, `SubscriberA`, `SubscriberB` and the `Fanout` wiring.

- **complete-only-if-handled-by-both**: `Publisher` sends `complete(m)` only after it has recorded both `ack-a(m)` and `ack-b(m)`. A subscriber sends an ack only after it has either sent `handled` for `m` or already done so (`done(m)` is true). Loss, duplicate resends, timer escapes and publisher crashes can't produce a completion without both handled events. Abandoning sets `stage` to `closed` without sending `complete`, and later acks are ignored once the stage is no longer `open`.
- **a-handles-once / b-handles-once**: each subscriber sets `done(m)` in the same action that sends `handled`. Resends only produce another ack. The subscribers are not placed `fails-with` anything and are not `Crashable`, so `done` can't be reset.

The remaining failure modes affect progress, not these safety guarantees. Examples are loss exhausting `most-sends` and abandoning a notice, the timer losing its armed state on a hub crash, and the publisher never restarting because it is not `Recoverable`. The spec makes no stated promise about progress.
