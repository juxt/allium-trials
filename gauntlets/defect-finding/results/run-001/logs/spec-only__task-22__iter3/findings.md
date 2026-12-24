# Findings

## 1. `completed-only-if-credited` can be broken: the sequence counter is volatile, so sequence numbers get reused

**Guarantee broken:** `completed-only-if-credited`: the sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Banks`, `counter = Memory |> fails-with(...)`, and `Sender` keeps `next-seq` in `counter`. The library `Memory` has an action `process-restarts` that wipes every slot back to its start value. Nothing in `production` forbids that action. `SteadyMemory` is the variant that asserts `never(m.process-restarts)`, and the spec doesn't use it. The `journal` store is a `TransactionalStore`, which a process restart doesn't affect. So `step`, `sends` and `seq-of` survive a restart, but `next-seq` goes back to 0.

The receiver's dedup key is `seen(s)`, keyed by sequence number alone. It isn't keyed by transfer. After the counter resets, a new transfer reuses a sequence number that the receiver has already seen.

**Run (two transfers, t1 and t2; no crashes or losses are needed):**
1. `initiate(t1)`: the sender debits t1 and sends `credit(t1, 0)`. It sets `seq-of(t1) = some(0)`, `next-seq = 1` and `step(t1) = waiting`.
2. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0) = true`, sends `credited(t1, ...)` and acks. The sender completes t1. This part is correct.
3. `counter.process-restarts` fires, so `next-seq` is 0 again. `journal` is untouched, and `step(t2)` is still `idle`.
4. `initiate(t2)`: the sender debits t2 and sends `credit(t2, 0)`. The reused number is stored in `seq-of(t2)`.
5. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it takes the `true` branch. It sends `acked(t2, 0)` and does not send any `credited`.
6. The sender receives `acked(t2, _)` while `step(t2) == waiting`. It sets `step(t2) := done` and sends `completed(t2)`.

**Result:** `completions` contains `completed(t2)`, but `credits` has no entry for t2. t2 was debited and reported complete, but the receiver never credited it. The same reset can also hit a transfer that is retrying. Its retries reuse a stale number, and the receiver acks them without crediting.

**Fix:** Keep `next-seq` in `journal`, which is transactional and survives a process restart. Alternatively, make the receiver's dedup key `(t, s)`. Using a store that asserts `never(process-restarts)` would also close the gap.
