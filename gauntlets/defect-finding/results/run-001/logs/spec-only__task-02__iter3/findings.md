# Findings

No bugs found that I am confident of. I found no run that breaks any of the three stated guarantees of `Remittance`.

- **debited-at-most-once**: `initiate` only runs when `step(t) == idle` and sets `step(t) := waiting` in the same atomic action. The journal is transactional, so a crash cannot fall between the debit and the step change.
- **credited-at-most-once**: the receiver dedupes on `seq`, which comes from the journaled `next-seq` counter, so each transfer gets a unique `seq`. `seen` lives in a transactional ledger and is written in the same action as `credits.send`. Retries reuse `seq-of(t)`. If a crash wipes that value, the sender sends nothing (`none -> ()`) and never allocates a new `seq`.
- **completed-only-if-credited**: a completion needs an ack. The receiver only sends an ack in an action that has already sent the credit or found `seen(s)` true, which means the credit was sent earlier.

## Observations (not stated-guarantee violations)

- Timers are `AnyTimeTimeout`, so they can fire early. If a timer fires `most-sends` times before the ack arrives, the sender sets `step := done` and escalates `unresolved(t)`. A late ack is then ignored, so a credited transfer is escalated and never completed. The header comment only says the sender "escalates a transfer it cannot confirm". That is not a formal guarantee, so I don't count this as a bug.
- A sender crash clears the timer and `seq-of`, and `Sender` is not `Recoverable`. A transfer that is `waiting` at crash time then never resolves. This is a liveness gap, and no guarantee covers liveness.
