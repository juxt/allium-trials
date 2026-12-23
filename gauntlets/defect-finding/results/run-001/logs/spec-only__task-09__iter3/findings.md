# Findings

I found no bugs I'm confident of.

The spec states three guarantees in `Broadcast`. I checked each against the design, including lossy links, a hub crash and late timer firings.

- **`complete-only-if-handled-by-both`** holds.
  - `complete` is sent only when `a-acked` and `b-acked` are both true while the stage is `open`.
  - Each flag is set only on receipt of an ack.
  - A subscriber sends an ack only in the same action that records the notice as handled, or after it was already handled.
  - Abandoning closes the stage without sending `complete`. A late ack or a timer that escaped cancel then does nothing, because the stage is no longer `open`.
- **`a-handles-once` and `b-handles-once`** hold. Each subscriber guards `handled.send` with its `done(m)` flag. Subscribers are not `Crashable` and are not placed on the hub, so `done` is never lost. Resends and duplicate deliveries only produce repeat acks.
- **The hub crash** doesn't break any of these. The publisher's state is in a `TransactionalStore`, which keeps its contents across a crash, and each action is atomic. The crash does arm-state loss in the timer, which can stop resends and so stall a notice. The spec states no liveness guarantee, so that isn't a violation.
