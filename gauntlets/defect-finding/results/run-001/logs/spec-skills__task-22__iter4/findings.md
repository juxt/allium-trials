# Findings

## Bug: `completed-only-if-credited` broken by the volatile sequence counter

**Guarantee broken:** `Remittance.completed-only-if-credited` (a transfer is reported complete only once the receiver has credited it).

**Cause:** `Sender.next-seq` lives in `counter`, a `Memory` store that resets on a sender-machine crash. `journal` (the per-transfer state) survives. After a restart, `next-seq` goes back to 0 and the sender reuses sequence numbers. The receiver deduplicates on `seq` alone (`ledger.seen(s)`), not on `(transfer, seq)`. It acknowledges a reused number without crediting the new transfer. The sender takes that ack as proof of credit.

**Run** (the checker's shortest counterexample, `fails (7 steps)` at `--size Transfer=2 --steps 12`):
1. `sender.initiate` for t1. It uses seq 0, sets next-seq to 1, and sends `credit(t1, 0)`.
2. The receiver gets `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0)`, emits `credited(t1)` and sends `acked(t1, 0)`.
3. The sender gets the ack and emits `completed(t1)`. This is fine.
4. `counter.process-restarts` (the sender machine crashes and restarts). `next-seq` goes 1→0.
5. `sender.initiate` for t2. It reuses seq 0 and sends `credit(t2, 0)`.
6. The receiver sees `seen(0) = true` and sends `acked(t2, 0)` without crediting t2.
7. The sender gets the ack and emits `completed(t2)`. No `credited(t2)` exists, so the guarantee fails.

**Fix direction (not applied):** persist `next-seq` in `journal`, or key dedup on `(t, s)`, or on `t` alone.

## Scope and limits

- The default scope (1 Transfer, 6 steps) reports "no violation within" for all three guarantees. The bug only appears with 2 Transfers and a longer run.
- At that wider scope the checker settled only `completed-only-if-credited` (it fails). `debited-at-most-once` and `credited-at-most-once` came back "unknown within".
- I did not run `--only` on any other claim at the wider scope, and I did not check the library specs for bugs of their own.
- The same sequence-reuse run might also show a restart in which a retry loses a credit. I did not confirm that and do not report it.
