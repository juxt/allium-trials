# Findings

## Bug 1: `completed-only-if-credited` broken by sequence-number reuse after a sender restart

**Guarantee broken:** `completed-only-if-credited` (the sender reports a transfer complete only once the receiving bank has credited it).

**Cause:** The sender's `next-seq` lives in `counter`, a `Memory` store. Memory forgets on process restart, so `next-seq` goes back to 0. The receiver deduplicates on `seen(s)`, keyed by the sequence number alone and not by the (transfer, seq) pair. After the counter resets, a new transfer can reuse a sequence number the receiver has already seen for a different transfer. The receiver treats the new instruction as a duplicate. It does not credit, but it still sends `acked(t, s)`. The sender then completes a transfer that was never credited.

**Run** (found by `allium-explore spec.allium --libraries libraries --size 2 --steps 14 --numbers 2`; 7 steps, 2 transfers):
1. `sender.initiate(t1)`. This debits t1, sends `credit(t1, 0)` and sets next-seq to 1.
2. The receiver gets `credit(t1, 0)`. `seen(0)` was false, so it sets `seen(0)`, credits t1 and acks `(t1, 0)`.
3. The sender gets the ack and completes t1. This is correct, because t1 was credited.
4. `counter.process-restarts` runs, and next-seq goes 1 to 0.
5. `sender.initiate(t2)`. This debits t2 and sends `credit(t2, 0)`, reusing seq 0.
6. The receiver gets `credit(t2, 0)`. `seen(0)` is true, so it only acks `(t2, 0)` and sends no credit.
7. The sender gets `acked(t2, 0)`, sets t2 to done and emits `completed(t2)`. There is no `credited(t2)`, so the guarantee is violated.

**Caveat:** the run contains a `counter.process-restarts` step with no crash before it. The tool also notes that after `sender-machine.crashes` the sender and journal never restart in this model. Treat the trigger as a spurious or implicit Memory restart, not a full crash and recovery of the machine. The underlying flaw is real either way. The per-transfer record (`journal`) is durable but the sequence counter is volatile, and the receiver's dedup key is the sequence number alone.

**Fix:** have the receiver deduplicate on the transfer, or on (transfer, seq). Or derive the sequence number from the transfer, or keep the counter in the durable journal.

## Not found

I found no violations of `debited-at-most-once` or `credited-at-most-once` within the explored scope (up to 2 transfers, 14 steps). Neither was proved for every size.
