# Findings

## 1. `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender should report a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, `on timer.fires` runs when the retry budget is spent (`sends(t) < most-sends` is false). It does this:

    step(t) := done
    completions.send(completed(t))
    escalations.send(unresolved(t))

It emits `completed(t)` together with `unresolved(t)`, so the sender reports a transfer it could not confirm as complete. No credit is needed for this path. The guarantee only holds on the ack path.

**Counterexample.** `allium-explore` found it in 4 steps with `most-sends = 3` and one transfer `t1`. No messages are lost and nobody crashes:
1. `initiate(t1)`: the sender sends `debited(t1)` and `credit(t1, 0)`, sets `sends = 1`, and arms the timer.
2. The timer fires. The sender resends `credit(t1, 0)` and sets `sends = 2`.
3. The timer fires again. The sender resends and sets `sends = 3`.
4. The timer fires a third time. `sends < most-sends` is false, so the sender sets `step = done` and emits `completed(t1)` and `unresolved(t1)`.

The receiver has taken no step, so `credits.sent` is empty. A `completed(t1)` now exists with zero credits.

The same thing happens if the messages are lost or the receiver has crashed. The receiver does not even need to be slow: the timer is an arbitrary-time timeout and can fire before the receiver acts.

**Fix:** Remove `completions.send(completed(t))` from the give-up branch, and only send `unresolved(t)` there. Alternatively, weaken the guarantee so it excludes escalated transfers.

## Checked, no bug found

- `debited-at-most-once` and `credited-at-most-once`: no violation within the scope (2 transfers, 14 steps).
  - The receiver deduplicates on the sequence number `seq`.
  - The sender allocates `seq` from the journalled `next-seq`.
