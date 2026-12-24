# Findings

I found no bugs I'm confident of in `spec.allium`.

## Guarantees checked (contract `Broadcast`)

- **complete-only-if-handled-by-both**: holds.
  - `Publisher` sends `complete(m)` only after it has received both `ack-a(m)` and `ack-b(m)`.
  - A subscriber sends an ack in the same action that does `handled.send`, or after it has already done so.
  - Acks can't be invented. The links only lose messages.
  - A publisher crash only stops the publisher. `Publisher` is `Crashable` but not `Recoverable`, so it never restarts.
  - The abandon path sets `stage := closed` without sending `complete`. Any later ack fails the `stage == open` guard.
- **a-handles-once / b-handles-once**: hold.
  - Each subscriber guards its `handled.send` with `done(m)`.
  - The subscribers aren't placed `fails-with` the hub, so their `done` state is never reset. The world has no power cuts (`no-cuts`).
  - Resends and duplicate deliveries only produce repeat acks.

## Not treated as bugs

- A notice can be abandoned, or never completed. That happens if the hub crashes, if the `AnyTimeTimeout` loses or never fires, or if losses use up the `most-sends := 2` budget. The spec states no liveness guarantee, so none is broken.
- The library placeholders (`<placeholder: ...>`) are unspecified. I made no claims that depend on them.
