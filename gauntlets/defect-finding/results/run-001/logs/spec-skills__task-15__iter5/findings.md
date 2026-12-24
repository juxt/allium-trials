# Findings

## Bug 1: `completed-only-if-credited` broken — receiver dedups on `seq` alone, and `seq` is shared across transfers

**Guarantee broken:** `completed-only-if-credited` (the sender reports a transfer complete only once the receiving bank has credited it).

**Cause:** `Sender.initiate` stamps each transfer with `seq-of(t) := some(next-seq)`. `next-seq` only advances when an ack arrives (`next-seq := next-seq + 1` in `on acks.receive`), not at `initiate`. Two transfers initiated before the first ack therefore get the same seq. `Receiver` keeps `seen(s : Natural)` keyed by seq only, not by (transfer, seq).

**Sequence** (two transfers t1, t2, no loss or crashes needed):
1. `initiate` for t1 sends `credit(t1, 0)`, and `next-seq` stays 0.
2. `initiate` for t2 sends `credit(t2, 0)`. Both transfers are `waiting`.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0) := true`, sends `credited(t1)` and acks t1.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is already true, so it only sends `acked(t2, 0)` and never credits t2.
5. The sender receives the ack for t2, which is `waiting`, so it sends `completed(t2)`.

`completions` now contains t2 and `credits` has no entry for t2. The guarantee fails.

**Check:** `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 12 --numbers 2` reports `completed-only-if-credited: fails` with a 6-step counterexample. The default scope uses one transfer and misses it.

**Fix:** make the dedup key per transfer, for example `seen(t, s)`. Or allocate the seq at `initiate` by incrementing `next-seq` there.
