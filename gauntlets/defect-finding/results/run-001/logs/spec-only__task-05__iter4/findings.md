# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. This says the sender reports a transfer complete only once the receiver has credited it.

**Cause:** In `Sender`'s `on timer.fires`, when `sends(t) < most-sends` is false, the sender sets `step(t) := done`. It then sends `completed(t)` and also `unresolved(t)`. The `completed` message goes out even though no ack has arrived and nothing shows the receiver credited the transfer. Escalation should not emit a `Completion`.

**Concrete run** (`production`: `most-sends := 3`, one loss allowed per link, receiver machine may crash once and `restart := unknown`):
1. `initiate(t)`. The sender sends `debited`, sends `credit(t, 0)` (`sends = 1`) and arms the timer.
2. The receiver machine crashes (`stopped`, within its dial of 1). It never restarts, which `restart := unknown` allows. The instruction waits in the queue and is never credited. Alternatively, the receiver is merely slow and has not yet handled the instruction.
3. `AnyTimeTimeout` may fire at any point. It fires, so the sender resends (`sends = 2`) and re-arms. It fires again, so the sender resends (`sends = 3`) and re-arms.
4. The timer fires a third time. `sends(t) < 3` is false, so the sender sets `step := done`, then sends `completed(t)` and `unresolved(t)`.
5. `credits.sent` contains no `credited(t, _)`, yet `completions.sent` contains `completed(t)`. The guarantee is violated.

The same run works without any crash or loss. Timer firings are not tied to elapsed time, so the three firings can happen before the receiver handles the first instruction.
