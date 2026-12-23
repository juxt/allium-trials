# Findings

## Bug 1: sequence numbers are reused, so a transfer can be completed without being credited

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:**
- `Sender.initiate` stamps each transfer with `next-seq`.
- `next-seq` only advances when an ack arrives (`next-seq := next-seq + 1` in `on acks.receive`).
- It does not advance at initiation or when a transfer is escalated.
- The receiver dedupes on `seq` alone: `seen(s)` is keyed by `s`, not by `(t, s)`.
- When it sees a `seq` it has already seen, it acks without crediting.
- Any two transfers that share a `seq` therefore collide.

**Trace 1 (two transfers in flight; `thorough` allows 2 transfers):**
1. The sender runs `initiate` for t1. It sends `credit(t1, 0)` and sets `seq-of(t1) = 0`. `next-seq` is still 0.
2. The sender runs `initiate` for t2 before any ack has arrived. It sends `credit(t2, 0)` and sets `seq-of(t2) = 0`.
3. The receiver handles `credit(t1, 0)`. It sets `seen(0) = true`, sends `credited(t1)` and acks t1.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it only sends `acked(t2, 0)`. No credit for t2 is ever emitted.
5. The sender receives `acked(t2, 0)` while `step(t2) == waiting`. It sets `step(t2)` to `done` and sends `completed(t2)`.
6. `completions` now contains t2, but `credits` has no entry for t2.

**Trace 2 (sequential transfers, after an escalation or lost acks):**
1. t1 is initiated with seq 0. The receiver credits it, but every ack is lost or arrives late, so the sender escalates t1.
2. Escalation sets `step(t1)` to `done` without advancing `next-seq`.
3. t2 is initiated and is also given seq 0.
4. The receiver treats `credit(t2, 0)` as a duplicate and acks it without crediting.
5. The sender completes t2, which was never credited.

**Fix direction:** allocate `next-seq` at initiation, in the same action that stores `seq-of(t)`. Alternatively, key the receiver's dedupe on the transfer, using `seen(t)`.
