# Findings

## 1. `completed-only-if-credited` broken: sequence counter is volatile, receiver dedups by seq alone

**Guarantee broken:** `Remittance.completed-only-if-credited` — a transfer is reported complete only once the receiving bank has credited it.

**Cause:** `Sender.next-seq` lives in `counter`, a `Memory` store. A sender-machine crash resets it to 0. The `journal` (transactional) survives, so earlier transfers stay done. The receiver's `seen(s)` is keyed by sequence number only, not by (transfer, seq). After the reset, a new transfer reuses an old seq. The receiver treats it as a duplicate, sends no credit, and still acks. The sender then completes it.

**Run** (`allium-explore spec.allium --libraries libraries --scope thorough`; the ledger printed `fails (7 steps)`, with 2 Transfers, no message loss needed):
1. `sender.initiate(t1)`: debit t1, send `credit(t1, 0)`, `next-seq` becomes 1.
2. The receiver gets `credit(t1, 0)`, sets `seen(0)`, credits t1 and acks `acked(t1, 0)`.
3. The sender gets the ack and completes t1.
4. `counter.process-restarts`: the sender machine crashes and restarts, and `next-seq` goes from 1 back to 0.
5. `sender.initiate(t2)`: debit t2, send `credit(t2, 0)`.
6. The receiver sees `seen(0)` already true. It sends `acked(t2, 0)` and issues no credit.
7. The sender gets the ack and emits `completed(t2)`. t2 has been debited and reported complete, but never credited.

**Scope:** at the default scope (1 Transfer, 6 steps) the claim read "no violation within". The failure appears only with 2 Transfers (`--scope thorough`).

**Fix direction:** keep `next-seq` in the durable journal. Alternatively, key the receiver's dedup on (transfer, seq), or on the transfer.
