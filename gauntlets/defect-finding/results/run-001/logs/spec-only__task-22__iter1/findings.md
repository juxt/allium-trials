# Findings

## 1. `completed-only-if-credited` breaks when the sender restarts: the sequence counter is volatile but the receiver dedupes on `seq` alone

**Guarantee broken:** `Remittance.completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause**
- `Sender` keeps `next-seq` in `counter`, which is `Memory`. A crash resets it to 0.
- `Sender` keeps `step`, `sends` and `seq-of` in `journal`, which is `TransactionalStore`. These survive a crash.
- `Receiver` records `seen(s)` by sequence number only, not by `(transfer, seq)`. It also keeps this in a durable ledger.
- After a sender restart, a new transfer can therefore reuse a sequence number the receiver has already seen.

**Steps**
1. Transfers t1 and t2 both have `amount > 0`. t1 is initiated. The sender debits t1, sends `credit(t1, 0)` and sets `next-seq` to 1.
2. The receiver gets the instruction. `seen(0)` is false, so it sets `seen(0) := true`, sends `credited(t1, …)` and sends `acked(t1, 0)`. The sender gets the ack and completes t1.
3. The sender machine crashes, which the dial allows (`at-most(1)`). `counter` loses `next-seq`, so it goes back to 0. `journal` keeps t1's state. The machine then runs again (`restart := unknown`).
4. t2 is initiated, because `step(t2) == idle`. The sender sends `credit(t2, 0)`, since `next-seq` reads 0.
5. The receiver gets `credit(t2, 0)`. `seen(0)` is true, so it takes the `true` branch. It sends `acked(t2, 0)` and does not send a credit for t2.
6. The sender gets the ack. `step(t2)` is `waiting`, so it sends `completed(t2)`.

Now `completions` holds `completed(t2)` and `credits` has no `credited(t2, …)`. The guarantee fails. The customer's debit for t2 is also never matched by a credit.

**Fix:** put `next-seq` in `journal`, so it lands in the same transaction as `seq-of`. Alternatively, key the receiver's `seen` by transfer.

**Assumption:** this bug needs the sender to restart after a crash. The spec's `Machine.recovers`, `restart := unknown` and the volatile `counter` all point that way. If `Sender` can never restart, because it is only `Crashable` and not `Recoverable`, the counter reset is not reachable.

## Checked, no bug found
- `debited-at-most-once`: `initiate` only fires when `step(t) == idle` and sets `waiting` in the same action.
- `credited-at-most-once`: while the sender never restarts, sequence numbers are unique per transfer and the receiver's `seen` check and write are one action. Finding 1 does not break this guarantee, since the reused sequence number gives t2 no credit at all.
