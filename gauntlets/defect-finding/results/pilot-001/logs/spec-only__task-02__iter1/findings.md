# Findings

No bugs found that I am confident of.

I checked the three `Remittance` guarantees against `production` (loss at most 1 per link, crashes at most 1 per machine, `most-sends := 2`).

- **debited-at-most-once:** `initiate` only fires when `step(t) == idle`. It sets `step(t) := waiting` in the same action as the debit. `step` lives in the transactional journal, and nothing ever moves a transfer back to `idle`.
- **credited-at-most-once:** the sequence number comes from the journaled `next-seq`, so each transfer gets exactly one. The receiver records `seen(s)` in the same action that sends the credit, so retransmissions and duplicates only produce acks.
- **completed-only-if-credited:** a completion is sent only when an ack arrives for a transfer in `waiting`. The receiver sends an ack only after crediting that transfer, or after it has already recorded a credit for that sequence number.
- **Crash behaviour:** `Sender` and `Receiver` are `Crashable` but not `Recoverable`. A crashed component therefore never runs again, so no restart path can replay a debit or credit.

Observations that are not violations of a stated guarantee:

- **Lost retry state:** `seq-of` is kept in volatile `scratch` memory. If the sender were made recoverable, a timer firing after a crash would hit the `none` branch. The transfer would then neither be retried nor escalated.
- **Late ack after escalation:** after an escalation the transfer is `done`, so a late ack is ignored. The transfer can end up credited, reported `unresolved`, and never completed. No stated guarantee covers this.
