# Findings

## 1. `completed-only-if-credited` is broken by the retry-exhaustion branch

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** When the timer fires, `sends(t)` has reached `most-sends` and the step is still `waiting`. The `false` branch of `Sender.on timer.fires` (spec.allium:91-93) then does all three of these:
- sets `step(t) := done`
- sends `completed(t)`
- sends `unresolved(t)`

That `completed(t)` is sent whether or not the receiver ever credited the transfer. The escalation is meant to flag a transfer that couldn't be confirmed. Reporting it as completed contradicts the guarantee.

**Concrete run** (`production`: `lossy(ideal)`, `most-sends := 3`):
1. `initiate(t)` runs. The sender sends `debited(t, m)` and `credit(t, 0)`, sets the timer, and sets `step(t) = waiting` and `sends(t) = 1`.
2. The receiver machine crashes (the dial allows 1 crash, with `how == stopped`). `Receiver` is only `Crashable`. Nothing uses `recovers-with`, and `restart := unknown` allows never restarting. The receiver never processes `credit(t, 0)`, so `credits` stays empty.
3. The timer fires. `sends` is 1, below 3, so the sender resends `credit(t, 0)` and `sends` becomes 2.
4. The timer fires again. The sender resends and `sends` becomes 3.
5. The timer fires a third time. `sends(t) < most-sends` is false, so the sender sets `step(t) := done` and sends `completed(t)` and `unresolved(t)`.

Result: `completions.sent` contains `completed(t)` and `credits.sent` has no credit for `t`. The guarantee is violated.

A loss-only variant doesn't work. The loss budget is 1 per link, so with 3 sends the credit always gets through. The receiver crash is what makes the exhaustion branch reachable. Link loss alone can't reach it, and the same applies to an ack-path loss combined with a receiver crash.

**Fix direction:** Remove `completions.send(completed(t))` from the exhaustion branch and only escalate there.
