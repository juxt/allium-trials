# Findings

No bugs found. I found no run of `production` that breaks a stated guarantee, so there are no counterexamples to report.

## Guarantees checked

- **debited-at-most-once.** `initiate` only fires when `step(t) == idle`. In the same action it sends the debit and sets `step(t) := waiting`. Nothing sets `step` back to `idle`, so a transfer is debited at most once.
- **credited-at-most-once.** Each transfer gets a unique `seq` from `next-seq`. Retries reuse the `seq` stored in `seq-of(t)`, and the receiver dedups on `seen(s)`. `seen(s) := true` and `credits.send` happen in one action on a transactional ledger, so a duplicate or retransmitted instruction cannot produce a second credit.
- **completed-only-if-credited.** `completions.send` happens only on an `acked` while `step == waiting`. The receiver sends an ack only in the same action as a credit, or after `seen(s)` is already true, and in both cases the credit has been sent. The ack therefore implies the credit.
- **Late firings and late acks.** `AnyTimeTimeout` can fire after a cancel. The sender ignores a firing unless `step == waiting`. A late ack after escalation (`done`) is also ignored, so neither produces a second completion.

## Crashes

`counter` is `Memory`, so it would reset to 0 on a crash. That could reuse a `seq` after a restart and break the dedup. But the deployment never uses `recovers-with`. `Sender` and `Receiver` are `Crashable` only, and a crashed component takes no further steps and is never restarted. Machine `recovers` does not restart them. So the reset cannot be observed.

This is a latent hazard, not a reachable bug in this spec. If `Recoverable` or `recovers-with` is added later, `counter` should move to a transactional store. It should also be written in the same journal as `seq-of`.
