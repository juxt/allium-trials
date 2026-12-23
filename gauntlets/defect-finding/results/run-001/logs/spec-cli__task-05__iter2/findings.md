# Findings

## Bug 1: `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, the `timer.fires` branch for `sends(t) >= most-sends` runs `step(t) := done`, then `completions.send(completed(t))`, then `escalations.send(unresolved(t))`. The sender never got an ack in this branch. It cannot know whether the receiver credited the transfer. The completion is sent unconditionally, so a transfer is reported complete without any credit. The same event also goes out as an escalation, so the `unresolved` transfer is also announced as `completed`.

**Counterexample.** The checker found this one, and it is the shortest. It uses 1 transfer and `most-sends := 3`.
1. `initiate(t1)`: the sender debits t1, sends `credit(t1, 0)`, arms the timer, and sets `sends = 1`.
2. The timer fires. `sends(t1)` is 1, which is below 3, so the sender resends and `sends` becomes 2. The instruction is never received, because the receiver takes no step. Equivalently, the outbound link loses it, or the receiver is crashed.
3. The timer fires again. The sender resends and `sends` becomes 3.
4. The timer fires again. `sends` is not below `most-sends`, so the sender sets `step = done` and sends `completed(t1)` and `unresolved(t1)`.

The `completions` sequence now holds `completed(t1)`, but `credits` is empty. The guarantee fails.

A loss-based variant also breaks it. The link may lose at most 1 message over the whole run, so three sends cannot all be lost on the link alone. The receiver can crash (`at-most(1)`) and never restart, which has the same effect. With the receiver crashed, the instructions and acks are never processed, and the sender escalates and "completes" a transfer that was never credited.

**Fix:** Remove `completions.send(completed(t))` from the escalation branch and send only `escalations.send(unresolved(t))`.
