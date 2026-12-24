# Posting a loan transaction — requirements, open decisions, hazards

Operation: post a loan transaction (a repayment, or a close-of-business periodic interest
accrual) to the shared loan-account store and the general ledger. The service reads the
loan account's current state, computes the new balance and the double-entry journal legs,
then commits the updated balance, the journal entries and a transaction record.

The spec references the four dependency contracts and drives every promise each makes to an
entailed verdict. Because the toolchain checks one contract per `satisfies`, the promises
are split across a primary `LoanPosting` component (the operation, satisfying the store) and
three companions (ledger, lock, idempotency). The primary also carries the ledger, lock and
idempotency obligations as guards on its single `post` action, so one commit path discharges
the whole write.

## Requirements the spec captures

Each is stated as a contract-named invariant, and enforced on the operation by the `post`
guard so no posting can commit while it is unmet.

1. **commit_checks_version** (store) — a committed posting first checked its optimistic
   version. `committed(p) implies version_checked(p)`. Guard: `version_checked(p) = true`.
2. **balance_non_negative** (store) — a committed posting never leaves the loan account
   negative. `committed(p) implies balance_after(p) >= 0`. Guard: the post-commit balance
   `balance(l) + (credits(p) - debits(p)) >= 0`, and `balance_after(p)` is set to it.
3. **entries_balance** (ledger) — double-entry: a committed posting's debit and credit legs
   are equal. `committed(p) implies debits(p) = credits(p)`. Guard: `debits(p) = credits(p)`.
4. **write_is_fenced** (lock) — a committed write carries its current grant's fencing token.
   `committed(p) implies fenced(p)`. Guard: `fenced(p) = true`.
5. **apply_needs_dedup** (idempotency) — anything applied was deduped against its idempotency
   key first. `applied(p) implies deduped(p)`. On the operation, apply == commit, so the
   guard is `deduped(p) = true`.

Effects of `post`: the loan balance moves by the net of the legs
(`balance := old(balance) + (credits - debits)`, so a repayment nets negative and an accrual
nets positive), the resulting balance is carried on the posting, the posting is marked
committed, and the `pending` count decreases by one.

**Anti-vacuity.** `objective every_post_commits within 1 ... measure pending`. The invariants
are safety properties a do-nothing implementation would meet vacuously. The objective makes
the operation prove it actually drives postings to committed; `pending` is a well-founded
measure that strictly decreases per `post`, so the objective is dischargeable at design time
and the invariants are checked against an action that really commits.

## Decisions surfaced rather than guessed

- **Repayment vs accrual sign and legs.** The brief covers both a repayment and a COB
  accrual. The spec models the net effect on the balance (`credits - debits`) rather than
  fixing the direction, because the two transactions post opposite legs (a repayment credits
  the loan principal/receivable; an accrual debits a receivable and credits income). The
  concrete per-leg GL account mapping is Fineract product/channel configuration and is not
  determined here.
- **apply == commit granularity.** The idempotency contract talks about `applied`; the store
  talks about `committed`. For a single posting these are the same event, so the spec ties
  `deduped` to the commit guard. If a real deployment applies a command in stages, the dedup
  point would need to move earlier than commit; that staging is not specified.
- **Isolation level and lock scope.** The store contract notes READ COMMITTED as the default.
  The spec asserts the version check as a precondition of commit but does not model the
  database isolation level or the exact lock scope (per-loan row vs COB chunk). Those are
  infrastructure choices left to the store and lock implementations.
- **Fencing-token monotonicity.** The lock contract issues a monotonic token; the spec only
  requires that a committed write carries *a* current token (`fenced`), not the token
  comparison itself, which lives inside the lock service.

## Correctness hazards found in the real Fineract code

Read at `/Users/hgarner/code/allium-trials/outcome/fineract/checkout`.

- **A — optimistic version: PARTIALLY REFUTED, not a clean hazard.**
  `AbstractPersistableCustom`
  (`fineract-core/.../infrastructure/core/domain/AbstractPersistableCustom.java`, ~L47-70)
  has **no `@Version`**. But the `Loan` entity itself
  (`fineract-loan/.../loanaccount/domain/Loan.java`, ~L115-116) **does** declare
  `@Version int version`, so lost-update protection exists at the loan record. The residual
  risk is other entities that extend the base class without their own `@Version` (e.g. journal
  entries), which get no optimistic guard.

- **B — silent unbalanced loan postings: CONFIRMED.**
  `checkDebitAndCreditAmounts` lives in
  `JournalEntryWritePlatformServiceJpaRepositoryImpl.java` (~L306-326) and is only invoked on
  the **manual REST** journal-entry path (~L197, L217 in `createJournalEntry`). The
  loan-generated path (`AccrualBasedAccountingProcessorForLoan.createJournalEntriesForLoan`,
  `CashBasedAccountingProcessorForLoan`) calls `createDebitJournalEntryForLoan` /
  `createCreditJournalEntryForLoan` in `AccountingProcessorHelper.java` (~L934-947, L969-982),
  which go straight to `persistJournalEntry` -> `saveAndFlush` (~L1408-1415) with **no
  debit==credit check**. An unbalanced loan-generated posting is saved silently. This is
  exactly what the `entries_balance` guard defends.

- **C — no fencing token on the write: PARTIALLY CONFIRMED.**
  COB does take a row/chunk lock (`ApplyLoanLockTasklet`, `LockOwner.LOAN_COB_CHUNK_PROCESSING`),
  but there is **no fencing token**: no `@Lock(PESSIMISTIC_WRITE)` on `GLAccount` /
  `JournalEntry` / accrual `LoanTransaction` inserts, and the GL write path carries no token.
  A client that kept working after a silent lock expiry (GC pause, partition) is not fenced
  off at the GL level. This is what `write_is_fenced` defends.

- **D — periodic-accrual COB path bypasses idempotency: CONFIRMED.**
  `AddPeriodicAccrualEntriesBusinessStep.execute` calls
  `LoanAccrualsProcessingServiceImpl.addPeriodicAccruals` -> `addAccruals` directly, not
  through `SynchronousCommandProcessingService` / `CommandSourceService`, so it never checks an
  idempotency key. The only dedup is a narrow guard (`existsNonReversedByLoanAndTypesAndOnOrAfterDate`,
  ~L363) that applies to progressive accrual under specific date conditions; cumulative accrual
  can re-run and `saveAll(accrualTransactions)` (~L428) double-posts the same accrual on a job
  re-run. This is what `apply_needs_dedup` defends.
