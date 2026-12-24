# Findings

## Bug: `completed-only-if-credited` broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, the `on timer.fires` handler runs when `sends(t) >= most-sends` (the `false` branch). In that branch it sets `step(t) := done`, sends `completed(t)` on `completions`, and then sends `unresolved(t)` on `escalations`. The sender has no confirmation at that point, so it emits `completed` for a transfer it cannot confirm. The spec's own header says it "escalates a transfer it cannot confirm", so `completed` should not be sent there.

**Run (the checker finds it in 4 steps, scope `fast`):**
1. `initiate(t)`: the sender sends `debited` and `credit(t, 0)`, and sets the timer.
2. The link loses the instruction. Loss is allowed once, since `lossy` sets `at-most(1)`. The receiver never credits.
3. The timer fires and the sender retransmits. The retransmission can be lost too, or the receiver can crash. This repeats until `sends(t) == most-sends`. The checker's shortest run reaches the same state in fewer steps with a smaller scope.
4. The timer fires again. The sender sends `completed(t)` and `unresolved(t)`, and `credits.sent` is still empty.

`completions` then holds an entry for `t` with no matching credit.

**Fix:** Remove `completions.send(completed(t))` from the `false` branch. Keep only the escalation.
