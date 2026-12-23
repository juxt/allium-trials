# Findings

## 1. `completed-only-if-credited` broken: the sequence counter is volatile, but the receiver's dedup record is durable

**Guarantee broken:** `Remittance.completed-only-if-credited`. A transfer is reported complete although the receiving bank never credited it. The debit happened, so the customer is debited and never credited.

**Cause:** The sender keeps `next-seq` in `counter`, which `Banks` binds to `Memory`. `Memory` forgets everything on `process-restarts` and on `crash`. `process-restarts` is a free-standing action, so it can fire without any machine crash. The per-transfer `seq-of`, `step` and `sends` are in the transactional `journal` and survive. The receiver's `seen(s)` is in the transactional `ledger` and also survives. The receiver treats a sequence number alone as the identity of an instruction: `seen(seq)` is keyed on `s`, not on `(t, s)`. So a reused sequence number is taken for a retransmission of an earlier transfer.

**Steps:**
1. Transfers `t1` and `t2` both exist, with positive amounts.
2. `initiate(t1)`: debit `t1`, send `credit(t1, 0)`, `seq-of(t1) = some(0)`, `next-seq = 1`, `step(t1) = waiting`.
3. The receiver handles `credit(t1, 0)`. It sets `seen(0) = true`, sends `credited(t1, amount)` and sends `acked(t1, 0)`. The sender receives the ack, so `t1` is done and completed. So far everything is correct.
4. `counter.process-restarts` fires (or the sender machine crashes and the counter is wiped). `next-seq` goes back to 0. `journal` is untouched.
5. `initiate(t2)`: `step(t2) == idle`, so it sends `debited(t2, ...)` and `credit(t2, 0)`. It reads `next-seq` as 0, so it reuses sequence 0.
6. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it takes the `true` branch. It sends `acked(t2, 0)` and sends no `credited` event for `t2`.
7. The sender receives `acked(t2, 0)`, `step(t2)` is `waiting`, so it sets `done` and sends `completed(t2)`.

The result is a `completions` event for `t2` with no matching `credits` event.

**Fix direction:** Keep `next-seq` in the same transactional store as `journal`, so that allocating the sequence number is atomic with `seq-of`. Alternatively, key the receiver's `seen` on `(t, s)`, or on `t`.
