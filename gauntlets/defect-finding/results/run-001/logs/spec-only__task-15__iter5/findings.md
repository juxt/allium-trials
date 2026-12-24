# Findings

## Bug 1: two in-flight transfers share a sequence number, so one is completed without being credited

**Guarantee broken:** `completed-only-if-credited` (Remittance). A completion is reported for a transfer the receiver never credited.

**Cause:** `Sender.initiate` stamps each instruction with `next-seq` (spec.allium:60-61). `next-seq` only advances when an ack arrives (line 72). Any two transfers initiated before the first ack is processed therefore get the same `seq`. The receiver deduplicates on `seq` alone, not on `(t, seq)` (`seen(s)`, lines 110-119). A second transfer carrying an already-seen `seq` is acked without being credited.

**Trace** (two transfers, which `Transfer`'s `thorough := 2` check size allows; no loss or crash is needed):
1. `initiate(t1)`: step(t1)=idle. It sends `credit(t1, 0)` and sets seq-of(t1)=0. `next-seq` stays 0.
2. `initiate(t2)`: step(t2)=idle. It sends `credit(t2, 0)` and sets seq-of(t2)=0, because `next-seq` is still 0.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0)` to true, emits `credited(t1)` and sends `acked(t1, 0)`.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it only sends `acked(t2, 0)`. No `credited(t2)` is emitted.
5. The sender handles `acked(t2, 0)`. step(t2) is waiting, so it sets step(t2)=done and sends `completed(t2)`.

`completions` now contains `completed(t2)`, but `credits` has no event for t2.

**Related effect:** the sequence number is also reused after a partial ack. If t1 is acked, `next-seq` becomes 1. A later transfer then gets seq 1, while t2 still holds seq 0. Collisions keep happening whenever transfers overlap.

**Fix direction:** allocate `next-seq` in `initiate`, in the same journal transaction as the instruction. Alternatively, key the receiver's dedup on the transfer (`seen(t)`) or on `(t, seq)`.
