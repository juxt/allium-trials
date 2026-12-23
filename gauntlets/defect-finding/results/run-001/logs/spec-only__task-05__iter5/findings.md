# Findings

## 1. `completed-only-if-credited` is broken by the retry-exhaustion path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires`, when `sends(t) < most-sends` is false, the sender sets `step(t) := done` and then runs `completions.send(completed(t))` followed by `escalations.send(unresolved(t))`. It emits `completed` without any ack, so it never checks that a credit exists. The escalation is meant to be the only output on this path. `Banks` binds `completions := completions.sent` in the contract, so that `completed` event is checked against `credits.sent`.

**Run (receiver crashes):**
1. `production` uses `most-sends := 3`. The receiver machine may crash once, and `restart := unknown` allows it never to run again. Nothing uses `recovers-with`, so a crashed receiver never restarts.
2. The receiver machine crashes before it handles any instruction.
3. The sender runs `initiate(t)`. It debits, sends `credit(t, 0)`, sets the timer and sets `sends(t) = 1`.
4. The timer fires, and the sender resends with `sends = 2`. It fires again, and the sender resends with `sends = 3`.
5. The timer fires a third time. `sends(t) < 3` is false, so the sender emits `completed(t)` and `unresolved(t)`.
6. `completions.sent` contains `completed(t)`, but `credits.sent` is empty. The guarantee fails.

**Run (no crash or loss):** `AnyTimeTimeout.fires` is enabled at any time after `set`, with no tie to message delivery. The timer can fire three times before the receiver handles the first instruction. The sender then emits `completed(t)` before any `credited(t, _)` exists. Even if the credit appears later, the completion came first and the sender had no basis for it.

**Fix direction:** On exhaustion, send only `unresolved(t)`, not `completed(t)`. Alternatively, weaken the guarantee to allow completion with escalation.
