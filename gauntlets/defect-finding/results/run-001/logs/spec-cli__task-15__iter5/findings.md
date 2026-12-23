# Findings

## 1. Sequence numbers collide across transfers, so a transfer can complete without being credited

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** `Sender.next-seq` goes up only when an ack arrives (`acks.receive`). It does not go up in `initiate`. Two transfers initiated before the first ack therefore both get `seq = 0`. `Receiver` de-duplicates on `seen(s)`, which is keyed by the sequence number alone and not by `(t, s)`. It treats the second transfer's instruction as a retransmission of the first.

**Run** (two transfers, T1 and T2, no loss and no crashes needed):
1. `initiate(T1)` debits T1, sends `credit(T1, 0)` and sets `next-seq` to `some(0)`. `next-seq` is still 0.
2. `initiate(T2)` debits T2 and sends `credit(T2, 0)`, because `next-seq` is still 0.
3. The receiver handles `credit(T1, 0)`. `seen(0)` is false, so it sets it, credits T1 and acks `(T1, 0)`.
4. The receiver handles `credit(T2, 0)`. `seen(0)` is true, so it only sends `acked(T2, 0)`. T2 is never credited.
5. The sender receives `acked(T2, 0)`, sets T2 to done and sends `completed(T2)`.

**Result:** `completions` holds `completed(T2)` but `credits` has no `credited(T2)`. T2's customer has been debited, and the transfer is reported complete without ever being credited.

**How I found it:** I ran `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 12`. The checker reports `completed-only-if-credited` as failing, with a 6-step counterexample. At the default scope (one Transfer) it reports no violation, because the collision needs two transfers.

**Fix:** allocate the sequence number in `initiate` (increment `next-seq` there), or key `seen` on the transfer, `(t, s)`.
