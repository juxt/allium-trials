# Findings

## 1. `completed-only-if-credited` is broken by the retry-exhaustion path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender should report a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires`, the `false` branch (`sends(t) < most-sends` is false) runs:

```
step(t) := done
completions.send(completed(t))
escalations.send(unresolved(t))
```

It sends `completed(t)` as well as the escalation, and it does so with no evidence of a credit. `Banks` wires `completions.sent` to the contract's `completions`, so this event counts.

The timer is `AnyTimeTimeout`. It may fire at any point after `set`, so exhaustion doesn't need any message loss. The link loss budget isn't needed either (at most 1 loss per link). The receiver only has to take no step before the third firing.

**Concrete run** (`production`, `most-sends := 3`):
1. `initiate(t)` runs. The sender sends `credit(t, 0)`, sets the timer, and sets `sends(t) = 1`.
2. The receiver machine crashes (`crashes := at-most(1, ...)`, `restart := unknown`, so it never restarts). Alternatively the receiver is simply not scheduled. Nothing is credited.
3. The timer fires. `step = waiting` and `1 < 3`, so the sender resends and sets `sends = 2`.
4. The timer fires again, and the sender resends with `sends = 3`.
5. The timer fires a third time. `sends(t) < 3` is false, so the sender sets `step = done` and sends `completed(t)` plus `unresolved(t)`.

The `credits` sequence has no entry for `t`, but `completions` contains `completed(t)`. This violates the guarantee.

The same outcome happens if the instruction or the ack is lost and the other attempts are also not delivered in time.

**Fix direction:** On exhaustion, send only `escalations.send(unresolved(t))`. Don't emit `completed`, and consider a separate state such as `escalated`, not `done`.

## Checked and not reported
- `debited-at-most-once`: `initiate` is guarded by the durable `step(t) == idle` and is atomic with the journal writes, so it holds.
- `credited-at-most-once`: the receiver's `seen(s)` and `credits.send` happen in one action on a transactional ledger. Sequence numbers are unique per transfer and persisted in the journal, so it holds.
