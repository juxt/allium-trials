# Findings

## 1. `completed-only-if-credited` breaks when the sender gives up (`spec.allium:91-93`)

**Guarantee broken:** "The sender reports a transfer complete only once the receiving bank has credited it." This is `completed-only-if-credited`.

**Cause:** When the timer fires and `sends(t) < most-sends` is false, the sender takes the `false` branch. That branch sets `step(t) := done` and sends `completed(t)` before it sends `unresolved(t)`. Escalating a transfer it could not confirm is not the same as confirming it, but the sender also emits `completed`. Nothing on that path shows a credit happened.

**Run that breaks it** (this fits the `production` configuration, which has `most-sends := 3`, one allowed loss per link, and one allowed crash per machine):
1. `initiate(t)` runs. It sends `debited(t, m)`, sends `credit(t, 0)`, and sets `sends(t) = 1` and `step(t) = waiting`. It also calls `timer.set(t)`.
2. The receiver machine crashes with `stopped`. This is within its `at-most(1, whole-run)` dial. The receiver is placed with `fails-with` only, not `recovers-with`, so it never restarts. `Receiver` has no `Recoverable` contract. The instruction waits in the queue and is never processed.
3. `AnyTimeTimeout` fires. The sender resends, so `sends(t) = 2`. It fires again, so `sends(t) = 3`. It fires a third time. Now `sends(t) < 3` is false.
4. The sender sets `step(t) := done`, then sends `completed(t)` and `unresolved(t)`.

`credits.sent` contains no credit for `t`, but `completions.sent` contains `completed(t)`. The guarantee is violated.

The same thing happens with no crash if every send is lost. The `production` loss dial of at most 1 per link rules that out there, but the guarantee still depends on the dial rather than on the logic. The crash scenario above works under the stated dials.

**Fix:** Do not send `completed(t)` on the give-up path. Send only `unresolved(t)`.
