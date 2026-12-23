# Findings

## 1. Sequence counter held in `Memory` can repeat a sequence number, so a transfer is completed without being credited

**Guarantee broken:** `completed-only-if-credited`. A completion for transfer `t` is emitted with no credit for `t`.

**Cause:** `Banks` sets `counter = Memory |> fails-with(...)`, and `Sender` keeps `next-seq` in that store. `Memory` has an action `process-restarts` that can fire at any time. It resets every slot to `start`, so `next-seq` goes back to 0. The sender does not have to crash for this to happen. `SteadyMemory` exists to forbid this action, but `Banks` does not use it. The `journal` store is transactional and keeps `seq-of`, so the two stores disagree after the reset.

The receiver dedups on `seen(s)`, keyed by the sequence number alone and not by `(t, s)`. A reused sequence number is therefore treated as a duplicate of an earlier transfer.

**Steps (`production`, no message loss needed):**
1. `initiate` runs for t1. It sends `debited(t1)` and `credit(t1, 0)`, sets `seq-of(t1) = some(0)` and sets `next-seq = 1`.
2. The receiver handles `credit(t1, 0)`. It sets `seen(0) = true`, sends `credited(t1)` and sends `acked(t1, 0)`.
3. The `counter` Memory takes `process-restarts`. `next-seq` is back to 0, while `journal` still holds `seq-of(t1) = some(0)`.
4. `initiate` runs for t2 (`step(t2) == idle`). It sends `debited(t2)` and `credit(t2, 0)`, and sets `seq-of(t2) = some(0)`.
5. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it takes the `true` branch. It sends `acked(t2, 0)` and does not send `credited(t2)`.
6. The sender receives `acked(t2, _)` while `step(t2) == waiting`. It sets `step(t2) := done` and sends `completed(t2)`.

`completions` now holds `completed(t2)`, and `credits` has no entry for t2. t2 was debited, never credited, and reported complete.

**Related effect:** if the sender's machine crashes and the counter is reset that way, the same sequence reuse happens. The `process-restarts` route above needs no crash and no recovery, so it is the one I am sure of.

**Fix direction:** keep `next-seq` in `journal`, or in the same transactional store as `seq-of`. Alternatively, key the receiver's `seen` on `(t, s)`.
