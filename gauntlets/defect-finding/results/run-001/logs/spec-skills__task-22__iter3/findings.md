# Findings

## Bug 1: `completed-only-if-credited` broken by the sequence counter restarting after a sender crash

**Guarantee broken:** `completed-only-if-credited` (a transfer is reported complete only once the receiving bank has credited it).

**Cause:** `Sender.next-seq` lives in `counter`, which is `Memory`. A sender-machine crash resets it to 0. `Receiver.seen` is keyed by `seq` alone, not by `(t, seq)`, and is persistent. After a restart the sender reissues sequence numbers the receiver has already seen. The receiver treats the new transfer's instruction as a duplicate. It acks without crediting, and the sender completes the transfer.

**Run** (the checker reported `fails`, 7 steps, with `--size Transfer=2 --steps 14 --only completed-only-if-credited`):
1. `initiate(t1)` assigns seq 0, `next-seq` becomes 1, and the sender sends `credit(t1,0)`.
2. The receiver sets `seen(0)`, sends `credited(t1)` and acks.
3. The sender receives the ack, sets t1 to done and sends `completed(t1)`.
4. `counter.process-restarts`: `next-seq` goes from 1 back to 0.
5. `initiate(t2)` assigns seq 0 again and sends `credit(t2,0)`.
6. The receiver sees `seen(0)` is true and acks `acked(t2,0)` without sending a credit.
7. The sender receives the ack and sends `completed(t2)`. No `credited(t2)` exists.

**Effect:** t2 is debited and reported complete, but the customer's money is never credited.

**Fix direction:** persist `next-seq` in `journal`, or key `seen` by `(t, seq)` or by `t`.

## Coverage note
The default scope (1 Transfer, 6 steps) reports no violation for any claim. The bug needs 2 transfers and a sender restart. The tool's output with `--size Transfer=2 --steps 14` was `fails` for this claim and `unknown within` for the other two claims in the run. I did not check those further.
