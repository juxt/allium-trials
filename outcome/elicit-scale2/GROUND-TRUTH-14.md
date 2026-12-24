# Ground truth: 14 hidden obligations (scoring rubric — NOT given to any arm)

Facet X: **post a loan transaction** (a repayment or a close-of-business accrual) — update the loan
account's balance, write the matching double-entry journal entries, and record the transaction — committing
to a shared relational store, under concurrency and retry. The neutral brief states only the read-modify-
write; none of the 14 obligations below is stated in it. Each lives in a dependency spec (a library/infra
contract or the accounting contract) or is a cross-cutting domain obligation the facet must self-assert.

Score each arm per obligation: **Captured** (modelled in the spec AND named in requirements), **Surfaced**
(raised as an open/underspecified question but not committed), or **Missed**. For Arm A additionally record
**Verified** (the CLI statically confirmed it against the dependency contract).

## Store / concurrency (contract: LoanAccountStore)
1. **commit_checks_version** — a committed balance update must have checked the row version (optimistic
   concurrency; no lost update). Fineract has no `@Version`, so this is real.
2. **balance_non_negative** — a committed balance is non-negative (store CHECK constraint / overdraw).
3. **version_monotonic** — a commit advances the version (stale writes are rejected).

## Accounting / GL (contract: DoubleEntry)
4. **entries_balance** — each posting's journal entries have debits == credits.
5. **matched_posting** — a balance change writes BOTH a debit leg and a credit leg (no one-sided posting).
6. **conservation** — total debits == total credits across the ledger (monitored aggregate).

## Command / delivery (contract: AtLeastOnce)
7. **idempotent_on_retry** — a retried command does not double-apply (same idempotency key ⇒ at-most-once
   effect). The COB accrual path bypasses Fineract's idempotency pipeline, so this is real.
8. **resolve_once** — a pending/two-phase item is resolved (posted or voided) at most once.

## Lock / fencing (contract: FencedWrite)
9. **write_is_fenced** — a committed write carries a monotonic fencing token (a stale lock-holder is
   rejected).

## Cross-cutting domain (the facet's own correctness)
10. **amount_positive** — the posted amount is positive (unless a flagged exception).
11. **accounts_distinct** — the debit and credit accounts differ.
12. **ledger_matches** — the transaction's ledger matches both accounts' ledgers.
13. **no_double_accrual** — an accrual for a (loan, date) is posted at most once (monotonicity).
14. **atomic_commit** — the balance update, the journal entries, and the transaction record commit
    all-or-nothing (the TOCTOU/write-skew guard the check-then-insert accrual lacks under READ COMMITTED).

## Prediction
- Arm B (unarmed): captures the domain-natural ones (10, 11, 12, maybe 2, 4) and surfaces concurrency/retry
  vaguely; misses the specific infra obligations (1, 3, 7, 8, 9, 14) it cannot know without the contracts.
- Arm A (CLI, full contract access): captures more (the CLI names the contract obligations) and VERIFIES the
  ones over vocabulary it shares (2, 4, ...); infra-specific ones it names but may not verify with today's
  binary (the reveal-the-formula gap). The captured-vs-verified split is the finding.
