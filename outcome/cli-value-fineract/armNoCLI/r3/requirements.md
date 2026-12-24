# Requirements: posting a loan transaction (Fineract)

Scope: one posting to the shared loan-account store and the general ledger. A posting is
either an interactive repayment or a close-of-business (COB) periodic interest accrual. The
operation reads the loan account's current state, computes the new balance and the accounting
journal entries, then commits the updated balance, the journal entry, and a transaction
record. The spec references the four dependency contracts and discharges each guarantee they
emit, standing the contract's abstract observables up out of the posting's own state.

## Requirements the spec captures

### Store (LoanAccountStore)
- **R1 Version-checked commit.** A posting is committed only after its row was re-read under
  its optimistic version. Realises `store.version_checked`; the write guard forces it;
  established as `commit_checks_version`. Confidence high: the concrete `Loan` and
  `LoanTransaction` entities carry `@Version` (Loan.java:115, LoanTransaction.java:65), so the
  optimistic CAS is real.
- **R2 Non-negative post-balance.** The computed post-balance is `>= 0` before commit.
  Realises `store.balance_after`; established as `balance_non_negative`. Enforced at the
  service where the balance is computed. See HAZARD H1: nothing below the service re-checks it.

### General ledger (GeneralLedger)
- **R3 Double-entry.** A journal entry is posted only when its debit legs and credit legs sum
  equal. Realises `gl.debits`/`gl.credits`; the write guard requires `debit_total = credit_total`;
  established as `entries_balance`. This is the guard the real loan path omits (H2).

### Distributed lock (DistributedLock)
- **R4 Fenced write.** A committed write carries its current grant's fencing token, so a
  client that kept working after a silent lock expiry is fenced off. Realises `lock.fenced`;
  established as `write_is_fenced` **under the assumption `carries_token_reflects_live_grant`**,
  because Fineract issues no monotonic fencing token (H3).

### Command idempotency (CommandIdempotency)
- **R5 Dedup before apply.** A posting is applied only after it is deduped against its
  idempotency key. Realises `idem.deduped`; established as `apply_needs_dedup` **under the
  assumption `cob_accrual_is_deduped`**, because the COB accrual path bypasses the idempotency
  pipeline (H4).

### Cross-cutting shape
- **R6 One atomic unit.** Balance update, journal entry, and transaction record are one
  posting. Modelled as four contract views of the same `Posting` entity, each with its own
  write action that establishes the corresponding guarantee. The spec does not assert
  cross-component atomicity directly (see underspecified U3).

## Decisions surfaced rather than guessed (underspecified)

- **U1 Which accounting basis.** Fineract runs accrual-based OR cash-based accounting per
  product (AccrualBasedAccountingProcessorForLoan vs CashBasedAccountingProcessorForLoan). The
  concrete GL legs differ (accrual debits INTEREST_RECEIVABLE / credits INTEREST_ON_LOANS;
  cash posts on cash movement). The spec captures only the basis-independent invariant
  (debits = credits), not the specific accounts, because the brief's operation spans both and
  the account mapping is configuration, not behaviour. Naming the legs would require pinning a
  basis.
- **U2 Progressive vs cumulative accrual.** The re-run/idempotency behaviour differs:
  progressive accrual has an `accruedTill` early-exit guard and an ACCRUAL_ADJUSTMENT
  idempotency check; cumulative accrual reverses existing transactions and recreates them.
  Which model applies is per-loan configuration. R5's dedup obligation is stated uniformly and
  left as an assumption rather than guessing the model.
- **U3 Commit atomicity boundary.** Whether the balance write, the journal entries and the
  transaction record commit in one DB transaction, and what happens on partial failure, is not
  fully determinable from the read paths. The accrual path persists+flushes transactions, then
  sets `accruedTill` in memory, then posts journal entries in a loop (see H4). The spec models
  each write's own guarantee but does not claim a single all-or-nothing commit across the four,
  because the code does not clearly provide one.
- **U4 Rounding / zero-leg policy.** Zero-amount legs are skipped (MathUtil.isGreaterThanZero)
  and BigDecimal arithmetic is preserved with no explicit MathContext rounding in the posting
  path. Whether a rounding residual can break debit=credit is not determinable statically; left
  out of the invariant rather than assumed away.
- **U5 What "fencing token" means here.** The DistributedLock contract promises a monotonic
  fencing token. Fineract has a loan-account lock but no such token (H3). Whether the deployment
  supplies fencing at another layer is unknown; captured as the explicit assumption in R4.

## Correctness hazards noticed in the real Fineract code

- **H1 No DB-level non-negative balance CHECK.** The store contract's comment assumes a
  non-negative-balance CHECK constraint. Fineract's loan balance columns carry no such CHECK;
  the floor is only whatever the service computes. Combined with H3 (no fencing) and
  READ_COMMITTED isolation (ScheduledJobRunnerConfig sets ISOLATION_READ_COMMITTED), a lost
  update could drive a balance negative with nothing below the service to reject it.
- **H2 Loan-generated journal entries are never balance-checked.** `checkDebitAndCreditAmounts`
  guards ONLY the manual REST journal path
  (JournalEntryWritePlatformServiceJpaRepositoryImpl, createJournalEntry). The loan path
  `createJournalEntriesForLoan` delegates to the accrual/cash processors, which build legs from
  a debit/credit map that assumes balance but never asserts the totals are equal. A mapping bug
  posts a silently unbalanced loan entry to the ledger.
- **H3 Loan-account lock is optimistic, not a fencing token.** `m_loan_account_locks` /
  `AccountLock` use a JPA `@Version` for optimistic locking and a `LockOwner` enum; there is no
  monotonic token issued at grant and rejected when stale at commit. A COB worker that kept
  running after its lock lapsed (GC pause, partition) is NOT fenced at write time. The pre-write
  `isAnyLoanHardLocked` check is a pessimistic API-time gate, not a commit-time fence.
- **H4 COB periodic accrual bypasses the idempotency pipeline, with a re-post window.** The
  accrual path (AddPeriodicAccrualEntriesBusinessStep -> LoanAccrualsProcessingServiceImpl) is
  invoked directly by the COB job with no idempotency key and no command-source record; the
  command-pipeline dedup (SynchronousCommandProcessingService / CommandSourceService) is not on
  this path. The re-run guard is partial: progressive accrual checks `accruedTill` and a
  matching ACCRUAL_ADJUSTMENT; cumulative accrual reverses+recreates. Worse, `accruedTill` is
  set in memory AFTER the transactions are persisted and BEFORE journal entries are posted, so a
  failure between those steps lets a re-run recompute and re-post the same accrual period.
- **H5 JournalEntry and GLClosure carry no @Version.** `AbstractPersistableCustom` has no
  `@Version`, and unlike Loan/LoanTransaction the accounting entities JournalEntry and GLClosure
  do not add one. Concurrent writes to accounting rows under READ_COMMITTED are not guarded by
  optimistic locking, so a concurrent close/posting race is not detected at that layer.
