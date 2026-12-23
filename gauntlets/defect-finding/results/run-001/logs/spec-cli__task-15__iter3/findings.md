# Findings

## Bug: `completed-only-if-credited` violated — sequence number is shared across transfers

**Cause.** `Sender.next-seq` is a global counter, incremented only when an ack arrives. Two transfers initiated before the first ack both get `seq = 0`. The Receiver deduplicates on `seq` alone (`seen(s)`), not on (transfer, seq).

**Run** (two transfers t1, t2; found by `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 14`, counterexample of 6 steps, no loss or crash needed):
1. Sender `initiate(t1)`: debits t1, sends `credit(t1, 0)`, `seq-of(t1)=0`.
2. Sender `initiate(t2)`: `next-seq` is still 0, so it sends `credit(t2, 0)`, `seq-of(t2)=0`.
3. Receiver gets `credit(t1,0)`: `seen(0)` is false, so it sets `seen(0)`, credits t1 and acks.
4. Receiver gets `credit(t2,0)`: `seen(0)` is true, so it treats it as a duplicate. It sends `acked(t2,0)` and does not credit t2.
5. Sender gets `acked(t2,0)`: t2 is waiting, so it sends `completed(t2)`.

t2 is reported completed although no credit for t2 was ever emitted. This breaks `completed-only-if-credited`. The customer is debited and the money is never delivered. Because the sender retries with the same wrong seq, a lost original message does not change the outcome.

**Fix.** Allocate the seq uniquely per transfer at initiate (increment `next-seq` there), or key the dedup on the transfer.

The search at the default scope (1 Transfer) reports no violation, because it needs two transfers. The other guarantees, `debited-at-most-once` and `credited-at-most-once`, showed no violation within the scope searched.
