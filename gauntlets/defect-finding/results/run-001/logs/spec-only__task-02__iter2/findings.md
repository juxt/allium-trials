# Findings

No bugs found that break a stated guarantee.

## Guarantees checked (`Remittance`)

- **debited-at-most-once.** `initiate` only runs when `journal.step(t) == idle`. In the same action it sets `step(t)` to `waiting`. The journal is transactional, so that write survives a crash. A transfer is never debited twice.
- **credited-at-most-once.** The receiver dedups on `seen(s)` in a transactional ledger. `seen` is written in the same action that sends the credit. Sequence numbers come from the journaled `next-seq`, which is incremented in the same action as each initiate, so each transfer has one seq. Retries reuse that seq, and a re-delivered instruction only re-acks.
- **completed-only-if-credited.** A completion needs an `acked(t, _)` while `step(t)` is `waiting`. The receiver sends an ack only after it has sent the credit, or after `seen(s)` was already true, which means the credit was sent earlier. A late ack after escalation is ignored because `step` is `done`.

## Observation, not reported as a bug

If the sender machine crashed and then restarted, `scratch.seq-of` would be lost. A later timer fire would hit the `none -> ()` branch, and the transfer would sit in `waiting` with no timer, no completion and no escalation. That would break the header's prose claim that the sender "escalates a transfer it cannot confirm".

This is not a stated guarantee. The deployment also never uses `recovers-with` or `Recoverable`, so a crashed component never runs again. I have not counted it as a bug.
