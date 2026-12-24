# Findings

## Bug 1: `completed-only-if-credited` broken — sequence counter is volatile, receiver dedups on seq alone

**Guarantee broken:** `Remittance.completed-only-if-credited` (a completion is reported only once the receiving bank has credited that transfer). `allium-explore` reports a 7-step counterexample.

**Cause:** `Sender.next-seq` lives in `counter` (`Memory`), which a sender-machine crash resets to 0. The per-transfer `seq-of` is in the durable journal. The `Receiver` records `seen(s)` by sequence number only, not by (transfer, seq). It sits in a durable `TransactionalStore`, so it survives. After a sender crash, a new transfer can therefore reuse a seq the receiver has already seen for a different transfer. The receiver treats the new instruction as a duplicate. It sends an ack without crediting, and the sender then completes a transfer that was never credited.

**Run** (two transfers t1 and t2, no message loss needed):
1. `initiate(t1)`: debit t1, send `credit(t1, 0)`, `next-seq` becomes 1.
2. The receiver gets `credit(t1, 0)`, sets `seen(0)`, credits t1 and acks.
3. The sender gets `acked(t1, 0)` and completes t1.
4. The sender machine crashes and restarts, and `counter` resets `next-seq` to 0 (`counter.process-restarts`).
5. `initiate(t2)`: debit t2, send `credit(t2, 0)`.
6. The receiver sees `seen(0)` is true and only sends `acked(t2, 0)`. No credit is made for t2.
7. The sender gets the ack and emits `completed(t2)`. t2 was debited and "completed" but never credited.

**Fix:** keep `next-seq` in the durable `journal`. Alternatively, key the receiver's `seen` on (transfer, seq), or on the transfer alone.

No other bugs found. `debited-at-most-once` and `credited-at-most-once` had no violation within the scope (`--size 2 --steps 8`) but were not proved.
