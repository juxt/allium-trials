# Findings

I found no bugs in `spec.allium` that I am confident of. Each of the three `Remittance` guarantees holds in every run I could construct.

- **debited-at-most-once**: `initiate` is guarded by `step(t) == idle`. It sets `step(t) := waiting` in the same action, and `step` lives in the transactional journal. A crash cannot fall between the debit and the step change, and a retry or timer firing never calls `initiate`.
- **credited-at-most-once**: The receiver dedups on `seen(s)`, which is stored in the transactional ledger. It writes `seen` in the same action that sends the credit. The sequence number comes from `journal.next-seq`, which survives a crash and increases with every `initiate`. Two transfers therefore never share a sequence number, and a retransmission or a duplicate never produces a second credit.
- **completed-only-if-credited**: The sender completes only on an `acked(t, _)` while `step(t)` is `waiting`. The receiver sends an ack only in the same action that credits, or after it has already recorded `seen(s)` from an earlier credit. If the sender gives up (`step := done` and an escalation), a late ack is ignored, so there is no completion without a credit.

## Observation, not reported as a bug

A sender crash leaves a transfer stuck in `waiting`. The crash clears the timer and `scratch.seq-of`, and `Sender` is only `Crashable`, not `Recoverable`, so it never restarts. That transfer is neither retried nor escalated. This conflicts with the header comment ("escalates a transfer it cannot confirm"). That sentence is not a stated guarantee, and none of the three safety guarantees is broken by it. I have left it out of the findings.
