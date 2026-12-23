# Findings

## 1. `completed-only-if-credited` broken: sequence counter is volatile, receiver dedups on sequence number alone

**Guarantee broken:** `Remittance.completed-only-if-credited` — a transfer is reported complete only once the receiving bank has credited it.

**Cause:** `Sender.next-seq` lives in `counter`, a `Memory` store that resets to 0 when the sender machine crashes and restarts. The `journal` (steps, `seq-of`) is durable. The `Receiver` keeps `seen(s)` in a durable ledger, keyed only by the sequence number `s`, not by transfer. After a sender restart the counter reissues numbers the receiver has already seen. The receiver treats the new instruction as a duplicate: it sends an ack and does not credit. The sender then completes a transfer that was never credited.

**Run** (confirmed by `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 14`: "fails", 7 steps; the default scope of 1 Transfer / 6 steps does not reach it):
1. `initiate(t1)`: debit sent, `credit(t1, 0)` sent, `next-seq` becomes 1.
2. The receiver gets `credit(t1, 0)`, sets `seen(0)`, credits t1 and acks.
3. The sender gets `acked(t1, 0)` and completes t1. This is legitimate.
4. The sender machine crashes and restarts. `counter` resets `next-seq` to 0, while the journal survives.
5. `initiate(t2)`: debit sent, `credit(t2, 0)` sent.
6. The receiver sees `seen(0) == true`, so it only acks `acked(t2, 0)`. No `credited(t2)` is emitted.
7. The sender gets the ack and emits `completed(t2)`. t2 was debited and reported complete, but never credited.

**Fix direction:** persist `next-seq` in the journal. Alternatively, key deduplication on the transfer (or on the transfer and sequence number) rather than on the sequence number alone.

## Not found
`debited-at-most-once` and `credited-at-most-once` showed "no violation within" at 2 Transfers / 14 steps. That is a bounded search, not a proof. The prefix-of-sent claims were "proved, assuming" and vacuous.
