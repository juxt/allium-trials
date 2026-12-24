# Posting a loan transaction — requirements

The operation: read a loan account's current state, compute the new outstanding balance and
the accounting journal entries for a transaction (a repayment, or a close-of-business
periodic interest accrual), then commit the updated balance, the journal entries and a
transaction record. It rests on four pieces of shared infrastructure, each stated as a
library contract in `deps/`. `spec.allium` references all four and honours every promise.

The toolchain reads a multi-contract `satisfies (a : x/A, b : y/B, ...)` list as a single
contract name, so the spec is split into one component per contract. Each models only the
observables its contract speaks in, over its own domain entity, and states the guarantee the
posting upholds so the contract promise follows by entailment.

## Requirements the spec captures (all entailed by the checker)

1. **Version-checked commit** (`store/LoanAccountStore.commit_checks_version`). No balance
   write is committed to the store without its optimistic-concurrency version check first.
   `committed(p) implies version_checked(p)`.

2. **Non-negative balance** (`store/LoanAccountStore.balance_non_negative`). A committed
   posting never leaves the loan outstanding balance negative. A repayment is refused if it
   would overpay; an accrual only ever adds interest. `committed(p) implies balance_after(p) >= 0`.

3. **Balanced double-entry** (`gl/GeneralLedger.entries_balance`). Every posted journal
   transaction has debit legs and credit legs that sum equal. Modelled not as a bare
   assertion but from where it comes from: the single transaction amount drives both a debit
   leg and a credit leg (`debits(t) = amount(t)`, `credits(t) = amount(t)`), so
   `debits(t) = credits(t)` follows by construction. This is exactly the guard the real loan
   path is missing (hazard 1 below).

4. **Fenced write** (`lock/DistributedLock.write_is_fenced`). Every committed write carries
   the current fencing token of its account/COB-lock grant, so a client that kept working
   past a silently-expired lock (a GC pause, a partition) is fenced off.
   `committed(w) implies fenced(w)`.

5. **Dedup before apply** (`idem/CommandIdempotency.apply_needs_dedup`). Nothing is applied
   that was not first deduplicated against its idempotency key, so a redelivered or retried
   posting cannot double-post. `applied(c) implies deduped(c)`.

The verdict: each of the four components SATISFIES its contract; six referenced promises
across the four contracts are all entailed. The footing is declarative: the guarantees hold
wherever these invariants hold. A running implementation must maintain them (the version
check on the write path, the two-legs-from-one-amount posting, the fencing token on the
commit, the dedup on the command).

## Decisions I surfaced rather than guessed

- **What keeps the balance non-negative for an accrual.** The store contract promises a
  non-negative balance, but Fineract's accrual path has no pre-commit non-negativity check
  (it clips negative interest/fee/penalty portions to zero and skips a non-positive total;
  it does not verify total outstanding stays non-negative). The spec states the guarantee
  the contract requires; which of "refuse-if-overpay" (repayment) or "add-only" (accrual)
  discharges it is an implementation obligation, not something the code currently proves.

- **Idempotency scope.** The contract requires dedup-before-apply, but the real periodic
  accrual runs as a direct COB business step with no command-idempotency key. Its only guard
  is the `loan.accruedTill` timestamp plus a "does a non-reversed accrual already exist on
  this date" query, and even that fires only for progressive accrual. I did not assume the
  posting is idempotent; the spec states the obligation the contract makes, which the accrual
  path does not currently meet (hazard 3).

- **Which lock, and whether it fences.** The contract requires a fencing token on every
  committed write. The COB acquires a distributed lock (`LockOwner.LOAN_COB_CHUNK_PROCESSING`)
  before the accrual step, but there is no fencing token carried on the write itself. I
  modelled the obligation the contract states rather than the weaker thing the code does
  (hazard 4).

- **Money vs. rate precision, currency, rounding.** The contracts type balances and legs as
  `Money` with no scale/currency. The real code uses `BigDecimal` with `MathUtil` and
  currency-aware rounding. The spec stays at the contract's granularity; per-currency scale
  and rounding are out of the contract's scope and not modelled.

## Correctness hazards found in the real Fineract code

1. **Unbalanced loan postings are silent.** `checkDebitAndCreditAmounts`
   (`JournalEntryWritePlatformServiceJpaRepositoryImpl.java:306-326`) guards ONLY the manual
   REST journal-entry path (`createJournalEntry`, called at lines 197/217/651).
   `createJournalEntriesForLoan` (lines 540-551) never calls it. Debit and credit legs for a
   repayment/accrual are assembled independently from the transaction parts
   (`CashBasedAccountingProcessorForLoan.populateCreditDebitMaps`,
   `AccrualBasedAccountingProcessorForLoan` credit/debit maps), and entries are created only
   when `MathUtil.isGreaterThanZero(...)`, so a zero/negative leg is silently skipped. An
   unbalanced loan-generated posting can commit with no error. This is exactly what
   requirement 3 forces and the code does not.

2. **Base persistence has no optimistic-lock version.**
   `AbstractPersistableCustom.java` (fields ~47-70) declares `@Id` and a transient `isNew`
   but NO `@Version`. The `Loan` aggregate root does add `@Version int version`
   (`Loan.java:115`), so the loan row itself is protected, but unversioned child entities
   written on the posting path (loan transactions, repayment-schedule installments) can lose
   a concurrent update under the default READ COMMITTED isolation. Requirement 1 states the
   version-checked-commit obligation that the base entity does not provide.

3. **Periodic accrual can double-post; not on an idempotency pipeline.**
   `AddPeriodicAccrualEntriesBusinessStep.java:38-47` calls `addPeriodicAccruals` directly
   with no command-idempotency key. In `LoanAccrualsProcessingServiceImpl` the only guard is
   the `accruedTill` timestamp plus an "accrual already exists on this date" query
   (~lines 360-366), and it fires only for progressive accrual. Worse, `accruedTill` is
   updated AFTER the accrual transactions are inserted, so a crash or retry between insert and
   the timestamp update re-posts the same accrual. Requirement 5 states the dedup-before-apply
   obligation the accrual path does not meet.

4. **COB lock has no fencing token.** The COB acquires a distributed lock before the accrual
   step (`ApplyLoanLockTasklet` / `LockingService`, `LockOwner.LOAN_COB_CHUNK_PROCESSING`) but
   the write carries no monotonic fencing token. A worker that stalls (GC pause), loses its
   lock, and resumes after a different worker re-locks the same loan is not fenced from writing
   stale accruals. Requirement 4 states the fencing obligation the lock usage does not provide.
