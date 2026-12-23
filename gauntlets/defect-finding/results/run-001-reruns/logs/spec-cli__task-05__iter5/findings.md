# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** "The sender reports a transfer complete only once the receiving bank has credited it" (`Remittance.completed-only-if-credited`).

**Cause:** in `Sender`, `on timer.fires`, when `sends(t) < most-sends` is false, the sender sets `step(t) := done` and sends `completed(t)`. It then sends `unresolved(t)` to `escalations`. A transfer it could not confirm is therefore reported as completed. Nothing in this branch shows that the receiver credited it.

**Run** (found by `allium-explore`, 4 steps, 1 Transfer, `most-sends = 3`):
1. `sender.initiate`: sends `debited(t1, 1)` and `credit(t1, 0)`, sets the timer, and sets `sends = 1`.
2. `timer.fires`: the sender resends `credit(t1, 0)`, so `sends = 2`.
3. `timer.fires`: the sender resends again, so `sends = 3`.
4. `timer.fires`: `sends < most-sends` is false, so the sender sends `completed(t1)` and `unresolved(t1)`.

The receiver never took a step, so `credits` is empty while `completions` holds `completed(t1)`.

The timer is `AnyTimeTimeout`, so it can fire at any time. The run therefore needs no message loss and no crash. A lost or slow message or a receiver crash gives the same result.

**Fix:** drop the `completions.send(completed(t))` from the give-up branch. Only the escalation should be sent there.

## Not reported
`debited-at-most-once` and `credited-at-most-once` found no violation within the scope, and I found no bug in them.
