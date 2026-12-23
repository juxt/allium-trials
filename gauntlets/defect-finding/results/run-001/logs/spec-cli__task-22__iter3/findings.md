# Findings

## Bug: `completed-only-if-credited` violated after sender restart (sequence counter is volatile)

**Guarantee broken:** `completed-only-if-credited` — a transfer is reported complete only once the receiver has credited it.

**Cause:** The sender's `next-seq` lives in `counter`, a `Memory` store, and is reset to 0 when the sender machine crashes and the process restarts. The journal (`TransactionalStore`) survives. The receiver deduplicates on `seen(s)`, keyed by sequence number alone, not by (transfer, seq). After a restart the sender reuses a sequence number that is already in the receiver's ledger. The receiver treats the new instruction as a duplicate and acks it without crediting. The sender then completes a transfer that was never credited.

**Trace** (two transfers t1 and t2, no message loss, one sender restart; confirmed by `allium-explore`, 7 steps):
1. The sender runs `initiate` for t1. It debits t1 and sends `credit(t1, 0)`. `next-seq` becomes 1.
2. The receiver gets `credit(t1, 0)`. It sets `seen(0)`, credits t1 and acks.
3. The sender gets `acked(t1, 0)` and completes t1. This is fine.
4. The sender machine restarts (`counter.process-restarts`). `next-seq` goes back to 0.
5. The sender runs `initiate` for t2. It debits t2 and sends `credit(t2, 0)`.
6. The receiver gets `credit(t2, 0)`. `seen(0)` is already true, so it acks `acked(t2, 0)` without crediting t2.
7. The sender gets the ack and emits `completed(t2)`. No credit for t2 exists.

**Fix direction:** Keep `next-seq` in durable storage (the journal). Alternatively, make the receiver dedupe on the (transfer, seq) pair, or on the transfer, instead of on seq alone.
