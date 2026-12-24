# Findings

## Bug: `completed-only-if-credited` broken — receiver dedupes by `seq` alone, and `seq` is shared across transfers

**Guarantee broken:** `Remittance.completed-only-if-credited` (a completion is only reported once the receiver has credited that transfer).

**Cause:** `Sender.next-seq` is a single counter. It only increments when an ack arrives (`on acks.receive`), not when a transfer is initiated. `Receiver.seen(s)` is keyed by `seq` only, not by `(t, seq)`. Two transfers initiated before either is acked therefore both get seq 0, and the receiver treats the second as a duplicate.

**Run** (confirmed by `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 10`, a 6-step counterexample; no loss or crash needed):
1. `initiate(t1)`: sends `credit(t1, 0)` and sets `seq-of(t1) = 0`. `next-seq` is still 0.
2. `initiate(t2)`: sends `credit(t2, 0)` and sets `seq-of(t2) = 0`.
3. Receiver gets `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0) = true`, sends `credited(t1)` and acks `(t1, 0)`.
4. Receiver gets `credit(t2, 0)`. `seen(0)` is true, so it only sends `acked(t2, 0)`. No credit is made for t2.
5. Sender gets `acked(t2, 0)` while `step(t2) == waiting`. It sets `step(t2) = done` and sends `completed(t2)`.

t2 is debited and reported complete, but never credited. The customer's money is lost.

**Fix:** key dedup on `(t, s)`, or on `t` alone, or allocate a distinct seq per initiate.

Other claims (`debited-at-most-once`, `credited-at-most-once`, `deadlock-free`) showed no violation within the scope I searched. That was up to 2 transfers and 10 steps, not an exhaustive search.
