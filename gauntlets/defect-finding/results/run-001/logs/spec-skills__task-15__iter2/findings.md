# Findings

## Bug 1: `completed-only-if-credited` broken — receiver dedups on a sequence number shared across transfers

**Guarantee broken:** `Remittance.completed-only-if-credited` (a completion is only sent once the receiving bank has credited that transfer).

**Cause:** `Sender.initiate` stamps each transfer with `seq-of(t) := some(next-seq)`. `next-seq` is a single global counter, and it only advances when an ack arrives (`next-seq := next-seq + 1`). Two transfers initiated before the first ack therefore get the same sequence number. `Receiver` dedups on `seen(s)`, keyed by the sequence number alone and not by the (transfer, seq) pair. It treats the second instruction as a retransmission, sends no credit, and still replies `acked(t2, 0)`.

**Steps (2 transfers, no crashes or losses needed):**
1. `initiate(t1)` sends `credit(t1, 0)` and sets `seq-of(t1) = 0`. `next-seq` is still 0.
2. `initiate(t2)` sends `credit(t2, 0)` and sets `seq-of(t2) = 0`.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0)` and sends `credited(t1)` and `acked(t1, 0)`.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it sends only `acked(t2, 0)` and no credit.
5. The sender receives `acked(t2, 0)` while `t2` is `waiting`. It sets `t2` to `done` and sends `completed(t2)`.

`credits` holds no entry for `t2`, so `completed(t2)` has no matching credit. The debit for `t2` was taken and the customer is told the transfer is complete, but the receiving bank never credited it.

`allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 14` reports `completed-only-if-credited: fails`, with a 6-step counterexample.

**Fix direction:** Dedup on the (transfer, seq) pair, or allocate a unique seq per transfer at initiate time. Advancing the counter when the ack arrives is the wrong time.

## Not found
`debited-at-most-once` and `credited-at-most-once` showed no violation within the explored scope (2 transfers, 14 steps). No proof was found for either, so they are not proved.
