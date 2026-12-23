# Findings

No bugs found that I'm confident of.

## What I checked
- `allium-explore spec.allium --libraries libraries`, default scope (1 Transfer, 6 steps), then `--size 2 --numbers 3 --steps 12`.
- All three `Remittance` guarantees (`debited-at-most-once`, `credited-at-most-once`, `completed-only-if-credited`) and `deadlock-free` returned "no violation within" the scope. No counterexample. The checker did not prove them for every size. Open proof obligations remain for each.
- By hand I looked for these breaks. None holds up:
  - Sender crash between debit and the state write. A crash is a separate step, and `journal` is transactional.
  - Seq reuse after a crash. `next-seq` is in the durable journal.
  - Receiver dedup keyed on `seq` alone. Seqs are unique per transfer.
  - A credit that is not durable. `seen` is in the transactional `ledger`.
  - A completion with no credit. An ack is only sent after the credit is sent.

## Observations (not guarantee violations, so not reported as bugs)
- `seq-of` is kept in volatile `scratch`. After a sender crash it is `none`, and the timer also forgets its keys. The transfer then stays `waiting` and is never retried or escalated. This is a liveness gap against the header comment. No stated guarantee covers it, and the machine's restart is `unknown`, so the checker never restarts it.
- An ack that arrives after escalation is ignored. A transfer can be credited yet reported `unresolved`. No guarantee forbids this.
