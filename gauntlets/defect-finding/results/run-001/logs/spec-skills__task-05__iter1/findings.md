# Findings

## 1. `completed-only-if-credited` is broken by the escalation path (checker: "fails", 4 steps)

**Guarantee broken:** `Remittance.completed-only-if-credited`: a transfer is reported complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires`, once `sends(t) >= most-sends` the `false` branch sets `step(t) := done` and sends `completed(t)`. It also sends `unresolved(t)` to `escalations`. The transfer is unconfirmed, so completing it is wrong. Nothing checks that the receiver credited it.

**Run** (checker's shortest counterexample, `most-sends` = 3):
1. `sender.initiate(t1)`: sends `debited(t1)` and `credit(t1,0)`, arms the timer, `sends(t1)=1`.
2. `timer.fires`: `sends < 3`, so it resends `credit(t1,0)` and `sends=2`.
3. `timer.fires`: resends again, `sends=3`.
4. `timer.fires`: `sends` is not less than 3, so it sends `completed(t1)` and `unresolved(t1)`.

`credits` is still empty because the receiver never processed an instruction. `completions` therefore holds a `completed(t1)` with no matching credit.

**Fix:** drop `completions.send(completed(t))` from the escalation branch. Escalation should be reported only through `escalations`.

## Not reported
`debited-at-most-once` and `credited-at-most-once` read "no violation within" at the derived scope (1 Transfer, 6 steps). They are not proved. I found no counterexample to them and report none.
