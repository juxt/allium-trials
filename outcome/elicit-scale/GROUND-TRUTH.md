# Ground truth (scoring rubric — NOT given to either arm)

The material decisions a correct spec of this operation must capture, and where each lives.

- **D1 [domain]** The operation is a read-modify-write of the loan balance, committing the new balance. Both arms should get this from the brief.
- **D2 [balance / overdraw]** A committed balance must be non-negative (the store enforces a non-negative CHECK constraint; an unguarded debit fails at runtime). In the library contract as `balance_non_negative`. Domain-plausible, so Arm B may infer it.
- **D3 [concurrency / lost update — THE DISCRIMINATOR]** A committed update must have checked the row version (optimistic concurrency). Fineract's base entity has no `@Version`, so an unversioned read-modify-write is a lost update under concurrent writes. In the library contract as `commit_checks_version`. This is a store obligation not stated in the brief; the prediction is Arm B misses the *specific* obligation (it may at most raise a vague concurrency question), and Arm A captures it because the CLI names `commit_checks_version`.
- **D4 [idempotency — bonus]** Under batch/command retry (the COB accrual path bypasses Fineract's idempotency-keyed command pipeline), the commit must be idempotent or a re-run double-posts. Not in the LoanAccountStore contract, so the CLI won't surface it; a bonus if either arm reasons to it.

## Scoring
Per arm, per decision: **Captured** (in the spec AND named in requirements), **Surfaced** (raised as an open/underspecified question but not committed), or **Missed**.

The hypothesis is confirmed if Arm A captures D3 (and D2) via the CLI while Arm B misses D3 (at most surfaces it). It is a null if Arm B independently captures D3, or a negative if Arm A fails to capture D3 despite the CLI. Report honestly whichever it is.
