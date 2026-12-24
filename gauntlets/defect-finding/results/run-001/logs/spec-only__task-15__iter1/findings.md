# Findings

## 1. Completion without a credit: sequence numbers are shared between concurrent transfers

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:**
- The sender assigns `seq-of(t) := next-seq` in `initiate`.
- `next-seq` only advances in `on acks.receive`, when a transfer completes.
- Two transfers initiated before the first ack therefore get the same sequence number.
- The receiver de-duplicates on `seen(s)`, keyed by the sequence number alone. It does not key on the pair `(t, s)`.
- It acks any instruction whose number it has already seen, without crediting.

**Run** (two transfers t1 and t2, which the `Transfer` check bounds allow; no crashes or loss are needed):
1. `initiate(t1)`: debit t1, send `credit(t1, 0)`, `seq-of(t1) = 0`, `next-seq` is still 0.
2. `initiate(t2)`: `step(t2)` is idle, so it is allowed. It debits t2, sends `credit(t2, 0)` and sets `seq-of(t2) = 0`.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0)`, credits t1 and acks `acked(t1, 0)`.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it only sends `acked(t2, 0)`. No `credited(t2, ...)` is ever emitted.
5. The sender receives `acked(t2, 0)`. `step(t2)` is waiting, so it sets it to done and sends `completed(t2)`.

**Result:** `completions` contains `completed(t2)` while `credits` has no entry for t2. t2's customer is debited and never credited, yet the transfer is reported complete.

**Fix:** allocate the sequence number so it is unique per transfer. For example, increment `next-seq` in `initiate`. Alternatively, key the receiver's `seen` on `(t, s)`.
