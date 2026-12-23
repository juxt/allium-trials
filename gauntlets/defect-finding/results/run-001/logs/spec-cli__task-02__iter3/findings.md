# Findings

`allium-explore` found no violation of the three formal guarantees: debited-at-most-once, credited-at-most-once and completed-only-if-credited. I ran it at the default scope. I also ran it at Transfer=2, numbers 2 and 14 steps. By my reading, the three hold.

## Bug: a transfer can be stuck in `waiting` for ever, with no retry and no escalation

**Guarantee broken:** the header comment says "The sender retries until the receiver acknowledges, and escalates a transfer it cannot confirm". The spec has no formal claim for this, so the checker cannot flag it.

**Cause:** `Sender` keeps `seq-of` in `scratch`, a `Memory` store that a sender-machine crash wipes. `step` and `sends` are in the durable `journal`. The `timer.fires` handler has a `none -> ()` branch for a lost `seq-of`. That branch does not re-arm the timer, does not increment `sends` and does not escalate. `step` stays `waiting`.

**Run:**
1. `initiate(t)`. The sender debits, sends `credit(t, 0)`, sets `seq-of(t) = some(0)`, arms the timer, and sets `step(t) = waiting` and `sends(t) = 1`.
2. The instruction is lost. The link allows one loss.
3. The sender machine crashes, which is allowed once. `seq-of(t)` goes back to `none`. The journal keeps `step(t) = waiting`.
4. The machine recovers (`Machine.recovers`) and the timer fires for `t`. `step(t)` is `waiting` and `sends(t) = 1 < most-sends = 2`, so the handler matches `seq-of(t)`, finds `none` and does nothing.
5. The timer is not re-armed. No ack ever comes, no completion is sent, and `unresolved(t)` is never sent. The customer is debited and never credited, and nothing flags the transfer.

**Fix:** keep `seq-of` in `journal`, or re-send with the same sequence number. Otherwise, in the `none` branch, escalate or re-arm.

**Caveat:** the checker models no component restart. It reports that `sender` and `timer` are never started again after a crash. So I could not reproduce step 4 in the tool. The run above is from reading the spec. The `none` branch exists only for the restart case, and in it the transfer is neither retried nor escalated.
