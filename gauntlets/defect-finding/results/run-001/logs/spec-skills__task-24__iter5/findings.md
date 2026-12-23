# Findings

No bugs found.

`allium-explore spec.allium` reported "no violation within" for all ten Schedules guarantees, at the derived scope, at `--scope thorough`, and at `--size 2 --numbers 4 --steps 8`. These are searches within a scope, not proofs: the proof obligations for `issue` and `issue-last` were left open. The two queue prefix claims were "proved, assuming", and vacuous.

I also read the spec by hand and found no breaking run.
- `issue` requires outstanding > payment, so it leaves a positive remainder. Every non-final instalment is therefore the payment, which is positive.
- `issue-last` sends the remainder, which is positive and at most the payment. It then closes the loan, so no further instalments follow.
- Instalments sum to the principal, and the count matches the number issued.

The first run did not take `servicer.issue` at all, because its scope had numbers up to 1. The wider runs did cover it.
