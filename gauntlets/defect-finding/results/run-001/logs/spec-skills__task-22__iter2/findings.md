# Findings

## 1. `completed-only-if-credited` broken: sender sequence counter is volatile, receiver dedups on sequence number alone

**Guarantee broken:** `Remittance.completed-only-if-credited` — the sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** `Sender.next-seq` lives in `counter = Memory`. A sender-machine crash resets it to 0, while the receiver's `ledger.seen(s)` is durable and keyed by sequence number only, not by `(t, s)`. A reused sequence number is therefore treated as a duplicate: the receiver acks without crediting.

**Run** (`allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 12`, shortest counterexample, 7 steps):
1. `sender.initiate` for t1: seq 0 is assigned, `next-seq` becomes 1, and `credit(t1,0)` is sent.
2. The receiver sees seq 0 for the first time, sets `seen(0)`, credits t1 and acks.
3. The sender receives the ack and completes t1.
4. `counter.process-restarts` resets `next-seq` from 1 to 0.
5. `sender.initiate` for t2: seq 0 is assigned again and `credit(t2,0)` is sent.
6. The receiver finds `seen(0)` already true, so it sends `acked(t2,0)` and emits no `credited` event for t2.
7. The sender receives the ack while t2 is waiting and emits `completed(t2)`.

The result is that t2 has been debited and reported complete, but never credited.

The checker printed `fails (7 steps)` for this claim at this scope. At the default scope, with 1 Transfer and 6 steps, it printed "no violation within", which is too small to reach the run.

**Fix:** persist `next-seq` in the journal, or key `seen` by `(t, s)` or by `t`.

## Not reported
`deadlock-free` was "unknown within" at the wider scope, and I did not investigate it. No other claim was refuted. `debited-at-most-once` and `credited-at-most-once` were "no violation within" at the wider scope, which is not a proof.
