# Findings

No bugs found that I am confident of.

The three guarantees of `Remittance` are `debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`. None was violated in any run.

Runs of `allium-explore` on `production`:
- Default scope.
- `--size 2 --numbers 2 --steps 12`.
- `--size Transfer=2 --numbers 2 --steps 16`.

All three runs gave "no violation within" the scope for the three guarantees and for `deadlock-free`. The three `received-is-a-prefix-of-sent` claims were proved, but vacuously: nothing in the scope triggered them. Some proof obligations stayed open, and the search was cut short in one re-check (the sender's "together" assumption, at the wider scope), so these are bounded results, not proofs.

Reading the spec, I also found no safety violation:
- Debits and credits happen once per `initiate`, which is guarded by `step == idle`, or once per fresh sequence number.
- The receiver's dedupe on `seen(s)` is sound because `next-seq` is persisted in the transactional journal and never reused.
- A credit is always sent before its ack.

## Observation, not claimed as a bug
`Sender` and `Receiver` are only `Crashable`, and nothing wires in `recovers-with`, so a crashed component never restarts. The checker's report says the same.

If recovery were added, `seq-of` lives in volatile `scratch`, so it would be lost on a crash. A transfer still `waiting` would then hit the `none -> ()` branch on timer fire. That branch neither re-arms the timer nor escalates, so the transfer would stall silently. This contradicts the intent that the sender "escalates a transfer it cannot confirm". As written it is unreachable, so I am not reporting it as a breach of a stated guarantee.
