# Findings

Checker run: `allium-explore spec.allium --libraries libraries`. Verdict for `complete-only-if-handled-by-both`: **fails (6 steps)**. The other claims were `no violation within` or `proved, assuming`. I did not look at them further.

## Bug: a notice can be marked complete when subscriber B never handled it

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `Publisher` keeps one counter, `acks(m)`. The `ack-a` handler and the `ack-b` handler both add 1 to it, and the notice closes when `acks(m) >= 2`. The counter does not record which subscriber acknowledged. Two acks from the same subscriber are enough to reach 2.

`SubscriberA` also re-acks every duplicate delivery (`done(m) == true -> acks.send(ack-a(m))`). The publisher resends to both subscribers on each timer firing, so duplicate deliveries happen.

**Sequence** (`ideal` loses nothing, so this uses `lossy`, which allows 1 loss per link; `most-sends` is 3):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, sets `stage(m)` to open and `sends(m)` to 1, and arms the timer.
2. The link `out-b` loses `for-b(m)`. B never sees the notice.
3. A receives `for-a(m)`, handles it, and sends `ack-a(m)`.
4. The publisher receives `ack-a(m)`, so `acks(m)` becomes 1.
5. The timer fires. Stage is still open and `sends(m)` is below `most-sends`, so the publisher resends `for-a(m)` and `for-b(m)`.
6. A receives the duplicate `for-a(m)` and sends `ack-a(m)` again. The publisher receives it, so `acks(m)` becomes 2, the stage becomes closed, and `complete(m)` is sent.

At this point `b-handled` has no event for `m`, so the guarantee is violated.

The checker's own 6-step counterexample matches this. Its proof residue shows the same failing step: `from-a.receive / publisher [ack-a(m), stage(m) == open, acks(m) >= 2] / completes takes it`.

**Fix direction:** track acknowledgements per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans, and close only when both are true.

## Not reported
- The checker proved the `received-is-a-prefix-of-sent` claims only vacuously, because nothing in the scope triggered them.
- `a-handles-once` and `b-handles-once` show `no violation within` the default scope. That is not a proof, and I report no bug there.
