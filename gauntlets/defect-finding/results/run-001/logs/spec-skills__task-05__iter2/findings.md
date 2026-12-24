# Findings

## 1. `completed-only-if-credited` broken by the escalation path (checker: fails, 4 steps)

Guarantee: `completed-only-if-credited` — the sender reports a transfer complete only once the receiving bank has credited it.

Cause: in `Sender`, `on timer.fires`, when `sends(t) >= most-sends` the sender sets `step(t) := done` and sends `completed(t)` together with `unresolved(t)`. A transfer it could not confirm is therefore reported as completed without any credit.

Run (most-sends = 3, `production` design, 1 Transfer; the checker's shortest counterexample):
1. `sender.initiate` for t1: debit sent, `credit(t1,0)` sent, timer set, sends = 1.
2. The timer fires. `sends < 3`, so the instruction is resent and sends = 2. The instruction is never delivered to the receiver (the receiver takes no step).
3. The timer fires again, the instruction is resent, sends = 3.
4. The timer fires. `sends` is no longer below `most-sends`, so the sender sends `completed(t1)` and `unresolved(t1)`.

The `credits` queue is empty at the end, so `completed(t1)` has no matching credit.

Fix: drop `completions.send` from the escalation branch. Escalate only.

The other claims (`debited-at-most-once`, `credited-at-most-once`, `deadlock-free`) show only "no violation within" the default scope. They are not proved.
