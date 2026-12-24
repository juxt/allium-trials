# Posting a loan transaction — requirements, open decisions, hazards

The operation: post one loan transaction (a repayment, or a close-of-business periodic
interest accrual) to the shared loan-account store and the general ledger. The service reads
the loan account's current state, computes the new balance and the accounting journal
entries, then commits the updated balance, the balanced journal entry, and a transaction
record. `spec.allium` states the obligations the commit must honour and drives each against
the four dependency contracts with the Allium checker.

## Requirements the spec captures

Each requirement is an obligation the commit path must establish, one per dependency
contract promise. All five are checked entailed (see verdicts at the foot).

1. **Version-checked commit** (`LoanAccountStore.commit_checks_version`). A posting is
   committed to the store only after an optimistic version check on the loan-account row.
   Modelled by `version_gate: committed(p) implies version_checked(p)`, with the commit
   action guarded on `version_checked(p)`.

2. **Non-negative balance** (`LoanAccountStore.balance_non_negative`). The computed
   post-balance never goes below zero. Modelled by `balance_floor: committed(p) implies
   balance_after(p) >= 0`; the guard `balance_after(p) >= 0` makes the checker prove the
   bound is PRESERVED by the commit action.

3. **Balanced journal entry** (`GeneralLedger.entries_balance`). The posting's debit legs
   and credit legs sum equal (double-entry). Modelled by `double_entry: committed(p) implies
   debits(p) = credits(p)`; the commit-journal action requires the legs balance, standing in
   for the `checkDebitAndCreditAmounts` guard the loan path omits (hazard 2).

4. **Fenced write** (`DistributedLock.write_is_fenced`). Every committed write carries its
   current grant's monotonic fencing token, so a client that kept working after a silent
   lock expiry (GC pause, partition) is rejected. Modelled by `fenced_commit: committed(w)
   implies fenced(w)`, guard on `fenced(w)`.

5. **Dedup before apply** (`CommandIdempotency.apply_needs_dedup`). A posting command takes
   effect only after being deduped against its idempotency key. Modelled by `dedup_gate:
   applied(c) implies deduped(c)`, guard on `deduped(c)`. This is the obligation the COB
   accrual path bypasses (hazard 3).

### Design decisions taken in the spec

- **One posting is one atomic unit of work seen four ways.** The store row, the ledger txn,
  the locked write and the idempotent command are the same posting. The commit is all-or-
  nothing: it is committed iff all four land together, fenced, deduped, version-checked, on
  a balanced entry. The contracts are modelled per-entity (Post / Write / Command) because
  the toolchain rejects a multi-contract `satisfies` list; the obligations are captured
  either way.

- **Safety, not liveness.** The spec states what the commit must never violate. The checker
  notes each component "sets invariants but no objective" (code that does nothing meets it).
  That is deliberate: this is a commit-discipline safety spec. Whether to add a liveness
  objective (e.g. "a submitted repayment is eventually posted within EOD") is left open
  below rather than guessed.

## Decisions surfaced (underspecified — not guessed)

- **Atomicity boundary across the four stores.** The contracts each promise a property of a
  committed posting, but nothing states that the store commit, the two journal legs and the
  txn record share one transaction. The real code persists the two journal legs separately
  (`saveAndFlush` per leg), so a partial commit is possible. The spec asserts joint
  commitment as a requirement; the real transaction boundary needs confirming.

- **Fencing token provenance.** The lock contract promises writes carry a token, but the
  real Fineract posting path has no fencing token at all (hazard 4). Where the token comes
  from (account lock service, COB lock) and what a stale-token rejection does to an
  in-flight posting is unspecified.

- **Idempotency key for the COB accrual.** The command contract keys dedup on an idempotency
  key. For a repayment that key is the command source; for a periodic accrual there is no
  command and hence no natural key. What identifies "the same accrual" (loan id + accrual
  date + type?) so a re-run is deduped is undetermined.

- **Liveness deadline.** If a liveness objective were wanted, the deadline (per-posting SLA?
  EOD for accruals?) and the progress measure are not stated by the operation.

- **Repayment allocation order.** The post-balance depends on how a repayment is split
  across principal / interest / fees / penalties. The allocation order is a product-config
  decision the operation reads, not fixes; the spec treats `balance_after` as given.

## Correctness hazards noticed in the real Fineract code

Verified against the checkout source; file:line evidence in brackets.

1. **Unbalanced loan-generated postings are silent — CONFIRMED.** `checkDebitAndCreditAmounts`
   (`JournalEntryWritePlatformServiceJpaRepositoryImpl.java` lines 306-325) guards ONLY the
   manual REST path (`createJournalEntry`, line 197). The loan-generated path
   (`createJournalEntriesForLoan` -> `AccrualBasedAccountingProcessorForLoan` /
   `CashBasedAccountingProcessorForLoan`) never calls it; legs are built and persisted
   directly (`AccountingProcessorHelper` lines 564-579, 1408-1410). An unbalanced loan
   posting is not caught. This is why requirement 3 is worth stating explicitly.

2. **COB periodic accrual bypasses the idempotency pipeline — PARTIAL/CONFIRMED.**
   `AddPeriodicAccrualEntriesBusinessStep` (line 41) calls
   `loanAccrualsProcessingService.addPeriodicAccruals()` directly, with no
   `CommandWrapper` / idempotency key. There is an in-service existence check
   (`LoanAccrualsProcessingServiceImpl` lines 363-365) but it is not transaction-safe:
   the check-then-`saveAll` (line 428) is a race, so concurrent or re-run COB can double-
   post the same accrual. Requirement 5 closes this window.

3. **No fencing / row lock on the posting commit — CONFIRMED.** No pessimistic lock or
   fencing token on the loan posting + journal commit (`JournalEntryWritePlatformService
   JpaRepositoryImpl` has no lock; `JournalEntry.java` has no `@Version`; the accrual poster
   at `LoanAccrualsProcessingServiceImpl` line 438 runs under `@Transactional` only, no
   row lock). A client working past a silent lock expiry is not fenced. Requirement 4.

4. **Journal legs persisted separately — CONFIRMED (atomicity risk).** The debit and credit
   legs are saved via independent `saveAndFlush` calls (`AccountingProcessorHelper` line
   1410). Within one `@Transactional` they roll back together, but the "commit both legs
   atomically" property is not enforced at the entry level; it relies on the ambient
   transaction. This is the atomicity-boundary decision surfaced above.

5. **Base entity has no `@Version`; entities opt in — NOT CONFIRMED as a live defect, noted.**
   `AbstractPersistableCustom` (lines 55-58) has no `@Version`, but `Loan.java` (line
   115-116) and `SavingsAccount` add their own. So the loan account row IS optimistically
   locked. The residual risk is architectural: any new entity extending the base without
   adding `@Version` loses the check silently under READ COMMITTED. Requirement 1 keeps the
   version check an explicit obligation rather than an incidental per-entity choice.
