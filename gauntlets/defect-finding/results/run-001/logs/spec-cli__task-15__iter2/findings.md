# Findings

## Bug 1: a transfer can be completed without ever being credited
**Guarantee broken:** `completed-only-if-credited` (Remittance).

**Cause:** The sender takes a sequence number from the shared `next-seq`, but only increments it when an ack arrives
(`on acks.receive`), not at `initiate`. Two transfers started before the first ack both get the same seq. The receiver
dedups on `seen(seq)` alone and ignores the transfer, so it treats the second transfer as a duplicate of the first.

**Run** (2 transfers, no crashes or loss needed; `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 12` gives a 6-step counterexample):
1. `initiate(T1)`: debits T1, sends `credit(T1, 0)`, `seq-of(T1)=0`. `next-seq` stays 0.
2. `initiate(T2)`: debits T2, sends `credit(T2, 0)`, `seq-of(T2)=0`.
3. Receiver gets `credit(T1, 0)`: `seen(0)` is false, so it sets it true, credits T1 and acks `(T1, 0)`.
4. Receiver gets `credit(T2, 0)`: `seen(0)` is already true, so it only acks `(T2, 0)`. T2 is never credited.
5. Sender gets `acked(T1, _)`: T1 is done and completed.
6. Sender gets `acked(T2, _)`: T2 is waiting, so it completes T2.

`completed(T2)` is emitted with no `credited(T2)`. The customer is debited and the credit is lost.

**Fix:** allocate the seq at `initiate` and increment `next-seq` there. Alternatively, key the receiver's dedup on (transfer, seq).

No other violations were found. At the default scope (1 transfer) and with 2 transfers, the at-most-once guarantees held.
