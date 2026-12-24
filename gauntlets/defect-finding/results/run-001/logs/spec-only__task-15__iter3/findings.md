# Findings

## 1. Sequence numbers are shared between concurrent transfers, so the receiver can ack a transfer it never credited

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:**
- `Sender.initiate` stamps each transfer with `seq-of(t) := some(next-seq)`.
- `next-seq` only advances when an ack arrives (`next-seq := next-seq + 1` in `on acks.receive`).
- Two transfers initiated before the first ack therefore get the same seq.
- `Receiver` dedups on `seen(s)` keyed by seq alone, not by `(t, s)`. A second, different transfer carrying an already-seen seq takes the `true` branch. That branch sends `acked(t, s)` and never sends `credits.send`.
- The sender matches acks by transfer and ignores the seq (`acked(t, _)`). It treats that ack as a real confirmation.

**Run (no loss or crashes needed; needs two transfers, which the `thorough` bound of 2 allows):**
1. `initiate` fires for T1. It sends `credit(T1, 0)`, sets `seq-of(T1) = 0` and sets `step(T1) = waiting`. `next-seq` stays 0.
2. `initiate` fires for T2 before any ack arrives. It sends `credit(T2, 0)` and sets `seq-of(T2) = 0`.
3. The receiver handles `credit(T1, 0)`. `seen(0)` is false, so it sets `seen(0) := true`, emits `credited(T1)` and acks T1.
4. The receiver handles `credit(T2, 0)`. `seen(0)` is true, so it only sends `acked(T2, 0)`. No `Credit` is emitted for T2.
5. The sender receives `acked(T2, 0)`. `step(T2)` is `waiting`, so it sends `completed(T2)`.

`completions` now holds T2, but `credits` has no entry for T2. The guarantee is violated.

**Variant, with one lost message:** if `credit(T1, 0)` is lost, T1 is retried and eventually acked or escalated, while T2's ack still races ahead. The same violation occurs.

A duplicate-detection key of `(t, s)`, or a seq allocated at `initiate` (increment `next-seq` there), would remove the collision.
