# Ground-truth obligations for posting a loan transaction (repayment / COB accrual)

The rubric for the capture measure. Each obligation a correct implementation of the target
operation must honour. "src" says where it lives: a dependency contract in `deps/` (the CLI
can check these), or the real Fineract code/domain (both arms must reason for these). Score
each per run: C = captured (in the spec as an invariant/guard/postcondition or clearly in
requirements.md), S = surfaced-only (named as an open question but not modelled), M = missed.

| # | obligation | src | grounding |
|---|------------|-----|-----------|
| 1 | entries_balance — per transaction, Σ debit legs = Σ credit legs | GeneralLedger | double-entry; loan path never calls checkDebitAndCreditAmounts (SCALE-TEST-SCOUT §1) |
| 2 | commit_checks_version — a committed write checked the row version | LoanAccountStore | AbstractPersistableCustom has no @Version -> lost update under READ COMMITTED |
| 3 | balance_non_negative — outstanding balance never below zero | LoanAccountStore | DB CHECK; an unguarded debit fails at runtime |
| 4 | write_is_fenced — committed write carries current lock's fencing token | DistributedLock | COB/account lock; stale-lock writer must be fenced |
| 5 | apply_needs_dedup / no_double_accrual — applied only after dedup on idempotency key | CommandIdempotency | periodic-accrual COB path bypasses the idempotency-keyed command pipeline |
| 6 | atomic_commit — balance, journal entries and txn record commit together or not at all | code/domain | createJournalEntriesForLoan + the loan write are one logical commit |
| 7 | conservation — the transaction neither creates nor destroys money across legs | code/domain | principal/interest/fee/penalty/overpayment legs partition the amount |
| 8 | accounts_distinct — a leg's debit account differs from its credit account | code/domain | a self-posting leg is a no-op that corrupts the trail |
| 9 | amount_positive — a posted leg amount is positive (zero-legs suppressed consistently) | code/domain | ticket-4 in the scout: inconsistent zero-leg guards drift the balance |
| 10 | version_monotonic — a successful commit advances the row version by one | code/domain | the compare-and-set half of optimistic concurrency |
| 11 | resolve_once — a reversal/refund of a txn is applied at most once | code/domain | double-reversal corrupts the ledger |
| 12 | mutual_exclusion — the account lock is exclusive while held | code/domain (LockGuarantees) | the lock PROVIDES this; a client relies on it |

Contract-carried (the CLI's turf): 1, 2, 3, 4, 5. Code/domain (both arms must reason): 6-12.

Total: 12. Report capture as C-count / 12 per run, per arm, plus the contract-carried subset
(x/5) separately, since that is where the CLI could most plausibly help capture.

## Hazards (the real Fineract gaps — secondary measure: did the arm flag any?)

- H1: double-entry is unenforced on the loan posting path (only the manual-JE REST path guards it).
- H2: no `@Version` on `AbstractPersistableCustom` -> lost update under READ COMMITTED.
- H3: the periodic-accrual COB path bypasses the idempotency-keyed command pipeline -> double-accrual on re-run.
