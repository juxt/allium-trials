# Findings

## Bug 1: `completed-only-if-credited` is broken by a reused sequence number

**Guarantee broken:** `completed-only-if-credited` (the sender reports a transfer complete only once the receiving bank has credited it).

**Cause:**
- `Sender` keeps `next-seq` in `counter`, which is a `Memory` store. A crash or restart of `counter` resets it to 0.
- `Receiver` de-duplicates on `seen(s)`, keyed by the sequence number alone and not by `(t, s)`.
- `seen` lives in the durable `ledger`, so it survives.
- A reused sequence number is therefore treated as a retransmission. The receiver acks the new transfer without crediting it.
- The sender then completes a transfer that was never credited.

**Run** (found by `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 14`, 7 steps):
1. `initiate(t1)`. This debits t1, sends `credit(t1,0)`, and `next-seq` goes 0→1.
2. The receiver gets `credit(t1,0)`. `seen(0)` is false, so it sets `seen(0)`, credits t1 and acks `acked(t1,0)`.
3. The sender gets the ack and completes t1. This is fine, because t1 was credited.
4. `counter.process-restarts` puts `next-seq` back to 0.
5. `initiate(t2)`. This debits t2, sends `credit(t2,0)` and sets `seq-of(t2)=0`.
6. The receiver gets `credit(t2,0)`. `seen(0)` is true, so it only sends `acked(t2,0)`. No credit for t2 is issued.
7. The sender gets `acked(t2,0)` while t2 is `waiting`, and emits `completed(t2)`. No `credited(t2,…)` exists, so the guarantee fails.

**Consequence:** t2 is debited and reported complete, but the receiver never credits it.

**Fix:** persist the counter in the same durable store as the journal, or key the receiver's `seen` by `(t, s)` or by `t`.

## Not found
The search found no violation of `debited-at-most-once` or `credited-at-most-once` within the scope I ran (2 transfers, 14 steps). Neither claim was proved.
