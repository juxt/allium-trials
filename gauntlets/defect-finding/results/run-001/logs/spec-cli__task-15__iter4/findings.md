# Findings

## Bug 1: `completed-only-if-credited` broken — receiver dedups on `seq` alone, and the sender reuses `seq` across transfers

**Guarantee broken:** "The sender reports a transfer complete only once the receiving bank has credited it."

**Cause:**
- The sender takes the sequence number from the global `next-seq`. It increments `next-seq` only when an ack arrives, so two transfers initiated before the first ack get the same seq.
- The receiver's `ledger.seen(s)` is keyed by `seq` only, not by `(transfer, seq)`.
- The second transfer's instruction therefore looks like a duplicate. The receiver acks it without sending a credit.
- The sender then completes that transfer.

**Run** (two transfers, `t1` and `t2`, no crashes or loss needed):
1. `initiate(t1)` sends `credit(t1, 0)` and sets `seq-of(t1) = 0`.
2. `initiate(t2)` sends `credit(t2, 0)`. `next-seq` is still 0, so `seq-of(t2) = 0`.
3. The receiver handles `credit(t1, 0)`. It sets `seen(0) = true`, sends `credited(t1)` and acks `t1`.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it sends only `acked(t2, 0)` and no credit.
5. The sender receives `acked(t2, 0)`. `step(t2)` is `waiting`, so it sends `completed(t2)`.

`credits` holds no `t2` entry, so the guarantee fails.

**Check:** `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 12` reports a counterexample of 6 steps. The default scope has a single Transfer, so it misses this bug.

A related effect is that the `seq` is shared across transfers, so a lost or late ack for one transfer can also complete another. The fix is to key `seen` by transfer, or by `(t, s)`, or to allocate a unique seq per transfer.
