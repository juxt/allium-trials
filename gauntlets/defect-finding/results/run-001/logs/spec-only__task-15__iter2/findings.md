# Findings

## 1. `completed-only-if-credited` broken: sequence numbers are shared between concurrent transfers

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** The sender takes a transfer's sequence number from `next-seq` in `initiate`. It only advances `next-seq` when an ack arrives (`acks.receive`, `waiting -> ... next-seq := next-seq + 1`). Any transfers initiated before the first ack is processed therefore get the same `seq`. The receiver dedups on `seen(s)`, which is keyed by `seq` alone, not by transfer. A second transfer that reuses a `seq` is treated as a retransmission. The receiver acks it without crediting it.

**Run** (two transfers, which the `Transfer` check bounds allow; no crashes or losses are needed):
1. `initiate(t1)`: step(t1) is idle, so the sender sends `debited(t1)` and `credit(t1, 0)`. It sets `seq-of(t1) = 0` and `step(t1) = waiting`. `next-seq` stays 0.
2. `initiate(t2)`: step(t2) is idle, so the sender sends `debited(t2)` and `credit(t2, 0)`. It sets `seq-of(t2) = 0` and `step(t2) = waiting`.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0) = true`, sends `credited(t1)` and sends `acked(t1, 0)`.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it only sends `acked(t2, 0)`. No `credited(t2, …)` is ever emitted.
5. The sender handles `acked(t2, 0)`. step(t2) is waiting, so it sets step(t2) to done and sends `completed(t2)`.

The `completions` sequence now holds `completed(t2)` while `credits` has no entry for t2. t2 was debited and reported complete, but the customer was never credited.

**Fix direction:** Allocate `next-seq` when a transfer is initiated, for example by incrementing it in `initiate`. Alternatively, dedup at the receiver on the transfer, or on the pair `(t, s)`.
