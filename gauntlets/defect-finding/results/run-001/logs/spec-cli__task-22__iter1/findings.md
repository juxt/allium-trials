# Findings

## Bug 1: `completed-only-if-credited` is broken by a sender restart (volatile sequence counter)

**Guarantee broken:** `completed-only-if-credited` — the sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** The sender's `next-seq` lives in `counter = Memory`, which resets to 0 when the sender machine restarts (`counter.process-restarts`). The receiver's dedup state `seen(s)` is keyed by sequence number only, not by transfer, and it is durable (`TransactionalStore`). After a restart, the sender reuses seq 0 for a new transfer. The receiver treats `credit(t2, 0)` as a duplicate, sends no `credited` event, and still acks. The sender then completes `t2`.

**Counterexample** (found by `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 14`, 7 steps):
1. `sender.initiate(t1)` — the sender debits t1 and sends `credit(t1, 0)`. `next-seq` becomes 1.
2. The receiver handles `credit(t1, 0)`. It sets `seen(0)`, emits `credited(t1)` and acks `(t1, 0)`.
3. The sender receives the ack and emits `completed(t1)`.
4. `counter.process-restarts` — `next-seq` goes 1→0.
5. `sender.initiate(t2)` — the sender sends `credit(t2, 0)`.
6. The receiver sees `seen(0) = true`, so it only sends `acked(t2, 0)`. No credit is emitted for t2.
7. The sender receives the ack and emits `completed(t2)`. t2 was never credited, so the guarantee is violated.

**Fix direction:** Persist the counter in the journal, or key dedup by transfer (or by transfer plus seq).
