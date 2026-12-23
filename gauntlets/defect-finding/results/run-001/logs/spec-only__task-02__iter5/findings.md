# Findings

No bugs found that I am confident of. Each of the three `Remittance` guarantees holds in every run I could construct.

- **debited-at-most-once:** `initiate` only fires when `journal.step(t) == idle`. It sets `step(t) := waiting` in the same action as the debit, and the journal is a TransactionalStore that keeps its contents across a crash. A transfer can therefore be debited only once.
- **credited-at-most-once:** `next-seq` is persisted and incremented in the same action as the instruction is sent, so each transfer gets a unique `seq`. The receiver dedups on `seen(s)` in a transactional ledger. Retransmissions carry the same `seq`, so they only re-ack.
- **completed-only-if-credited:** a completion is sent only after an `acked` message arrives while the step is `waiting`. The receiver sends an ack only after it has either credited the transfer or seen that `seq` before, which means it credited it earlier. So a credit always precedes a completion.

## Things I checked and rejected
- **`seq-of` held in volatile `Memory`:** a crash would lose it, and the timer would then do nothing for that transfer. Components are `Crashable` only, and `Banks` never places them with `recovers-with`, so a crashed component never restarts. The loss therefore has no effect, and it would also break no stated guarantee.
- **Late ack after escalation:** the step is already `done`, so the ack is ignored and no completion is sent. A transfer can be escalated even though it was credited. That is not covered by any stated guarantee.
