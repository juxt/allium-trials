# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires`, the branch where `sends(t) >= most-sends` does this:

    step(t) := done
    completions.send(completed(t))
    escalations.send(unresolved(t))

It sends `completed(t)` to `completions` even though no ack has arrived. An unconfirmed transfer is escalated, but it is also reported as completed.

**Run** (confirmed by `allium-explore`, 4 steps, one Transfer `t1`, `most-sends = 3`). The same trace appears when the message is lost, because it never needs the receiver to act.
1. `sender.initiate(t1)`. This sends `debited(t1)` and `credit(t1, 0)`, sets `sends = 1` and arms the timer.
2. `timer.fires`. The sender resends `credit(t1, 0)` and sets `sends = 2`.
3. `timer.fires`. The sender resends again and sets `sends = 3`.
4. `timer.fires`. Now `sends(t1) < most-sends` is false, so the sender sets `step = done` and emits `completed(t1)` and `unresolved(t1)`.

At the end, `completions` holds `completed(t1)` and `credits` is empty. The guarantee needs at least one credit for `t1`. In a real run the instructions could all be lost or delayed, or the receiver could be down. The customer's debit is taken and the transfer is reported complete, but the credit never happened.

**Fix:** Remove `completions.send(completed(t))` from the escalation branch. Only the ack path should send it.

## Other claims
`debited-at-most-once` and `credited-at-most-once` show no violation within the searched scope. They are not proved.
