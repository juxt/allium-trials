# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires`, the `false` branch (retries exhausted, `sends(t) >= most-sends`) does the following:

```
step(t) := done
completions.send(completed(t))
escalations.send(unresolved(t))
```

It sends `completed(t)` even though no ack has arrived and nothing shows the receiver credited the transfer. Escalating an unconfirmed transfer is correct. Emitting `completed` for it is not. Only the `acks.receive` path should emit `completed`.

**Counterexample.** The checker found it in 4 steps (`production`: 1 Transfer, `most-sends` = 3):
1. `sender.initiate` for t1. It sends `debited(t1, 1)` and `credit(t1, 0)`, sets `sends(t1)` to 1, arms the timer, and sets step to `waiting`.
2. `timer.fires`. `sends` is 1, which is below 3, so the sender resends `credit(t1, 0)` and `sends` becomes 2.
3. `timer.fires` again. The sender resends and `sends` becomes 3.
4. `timer.fires` again. `sends` is not below 3, so the sender sets step to `done`. It emits `completed(t1)` and `unresolved(t1)`.

After step 4, `completions` holds `completed(t1)`. No `credited(t1, _)` has been sent, because the receiver has not processed any instruction. The timer is `AnyTimeTimeout`, so it may fire at any time, even before the receiver acts. The same happens if the link loses the messages, or if the receiver is crashed or slow.

**Fix:** Drop `completions.send(completed(t))` from the exhausted-retries branch and keep only the escalation. Alternatively, keep a separate "failed" outcome that is not a completion.

## Not reported
`debited-at-most-once` and `credited-at-most-once` show no violation within the searched scope. The search for these two was shallow: it was vacuous at 1 Transfer and 6 steps, and the proofs are incomplete. I have no counterexample for either, so I am not claiming a bug.
