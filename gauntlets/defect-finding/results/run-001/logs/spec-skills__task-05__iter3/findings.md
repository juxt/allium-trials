# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The spec says "The sender reports a transfer complete only once the receiving bank has credited it."

**Checker verdict:** `fails (4 steps)` on `allium-explore spec.allium --libraries libraries`. The other claims were `no violation within` the scope, or `proved, assuming` (vacuous) for the queue laws. I checked nothing beyond that ledger.

**Cause:** In `Sender`, `on timer.fires`, the branch where `sends(t) < most-sends` is false does this:

    false -> step(t) := done
             completions.send(completed(t))
             escalations.send(unresolved(t))

The sender has run out of retries and never got an ack. It still emits `completed(t)`, as well as the `unresolved(t)` escalation. Nothing shows the receiver credited the transfer. Completion is only correct on the ack path. On the give-up path the sender should send only the escalation.

**Counterexample** (the checker's shortest run; `most-sends = 3`, one transfer `t1`):
1. `sender.initiate` debits `t1` and sends `credit(t1, 0)`. The step becomes `waiting` and `sends` is 1.
2. `timer.fires`. The sender resends `credit(t1, 0)` and `sends` becomes 2.
3. `timer.fires`. The sender resends and `sends` becomes 3.
4. `timer.fires`. `sends(t) < most-sends` is false. The step becomes `done`, and the sender emits `completed(t1)` and `unresolved(t1)`.

No `credits` event exists for `t1`, because the receiver never processed any instruction. So `completions` has an entry with zero matching credits.

The same break happens in the real configuration. When the lossy link drops messages, or the receiver is down, the sender reaches this branch. The run above needs no loss, only that the receiver has not yet processed the instructions, because the timer can fire at any time (`AnyTimeTimeout`).

**Fix direction:** remove `completions.send(completed(t))` from the give-up branch. Keep `escalations.send(unresolved(t))`, and perhaps use a distinct terminal step.
