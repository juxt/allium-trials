# Findings

## Bug 1: `completed-only-if-credited` broken — sequence numbers are shared across concurrent transfers

**Guarantee broken:** `Remittance.completed-only-if-credited` (a transfer is reported complete only once the receiver has credited it).

**Cause:** `Sender.initiate` stamps each transfer with `next-seq`, but `next-seq` only increases when an ack arrives. Two transfers initiated before the first ack therefore get the same seq (0). `Receiver` de-duplicates on `seen(s)`, keyed by seq alone and not by (transfer, seq). The second instruction looks like a retry, so the receiver acks it without crediting.

**Run** (2 transfers, no loss and no crashes needed; the checker reports "fails (6 steps)"):
1. `initiate(t1)`: sends `credit(t1, 0)`; `seq-of(t1)` = 0.
2. `initiate(t2)`: sends `credit(t2, 0)`; `next-seq` is still 0, so `seq-of(t2)` = 0.
3. Receiver takes `credit(t1,0)`: `seen(0)` is set, `credited(t1)` is sent, `acked(t1,0)` is sent.
4. Sender takes `acked(t1,0)`: `completed(t1)` is sent, and `next-seq` becomes 1.
5. Receiver takes `credit(t2,0)`: `seen(0)` is already true, so it sends `acked(t2,0)` and no credit.
6. Sender takes `acked(t2,0)`: it sends `completed(t2)`. t2 was never credited.

The default scope uses 1 Transfer, so the default run does not find this. It appears with `--size Transfer=2`.

**Consequence:** the customer's t2 is debited and reported complete, but never credited.

**Fix direction:** allocate the seq at initiate time (increment `next-seq` there), or key `seen` on the transfer.

## Not reported
- `debited-at-most-once` and `credited-at-most-once` showed no violation within the scope I ran (2 Transfers, 10 steps). That is a bounded search, not a proof. With 2 Transfers the run was cut short ("unknown within"), and the claims were not exercised.
- I did not examine crash-and-restart behaviour. The checker reports that the components never restart after a crash.
