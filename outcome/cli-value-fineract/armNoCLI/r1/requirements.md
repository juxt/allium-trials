# LoanPosting — requirements, open decisions, and code hazards

Scope: posting a loan transaction (a repayment, or a close-of-business periodic
interest accrual) to the shared loan-account store and the general ledger. The
service reads the loan's current state, computes the new balance and the journal
legs, then commits the balance, the journal entries and a transaction record.

The spec is written against the four dependency contracts in `deps/` and against
the real Fineract implementation. No checker was run; every claim below is from
reading the source and reasoning about the contracts.

## What the spec captures (requirements / decisions)

Each is a construct in `spec.allium`.

1. **The posting is one subject for all four contracts.** A single `Posting`
   entity is simultaneously the store `Post`, the ledger `Txn`, the lock `Write`
   and the idempotency `Command`. The commit of the balance, the journal legs
   and the transaction record is one atomic act, so the four `committed`
   observables collapse to one `committed(p)`. This is the load-bearing
   modelling decision: the promises must hold together, not one path at a time.

2. **Double-entry balance (GeneralLedger.entries_balance).** A committed posting
   has `total_debits = total_credits`. Captured as `legs_balanced`, as the
   `post` guard, as the fault `unbalanced_posting` (prevented), and provided via
   `establish g.entries_balance`.

3. **Non-negative balance (LoanAccountStore.balance_non_negative).** A committed
   posting leaves `balance_after >= 0`. Guard + fault `negative_balance` +
   `establish s.balance_non_negative`.

4. **Version-checked commit (LoanAccountStore.commit_checks_version).** A
   committed posting checked the row version it read (`version_checked`). Guard +
   fault `unversioned_commit` + `establish s.commit_checks_version`. This is the
   lost-update defence.

5. **Fenced write (DistributedLock.write_is_fenced).** A committed posting
   carried a live fencing token (`fenced`). Guard + fault `unfenced_commit` +
   `establish w.write_is_fenced`. Defends the GC-pause / partition case where a
   client keeps working after its lock silently expired.

6. **Dedup before apply (CommandIdempotency.apply_needs_dedup).** A committed
   posting was deduped against its idempotency key. Guard + fault
   `undeduped_commit` + `establish c.apply_needs_dedup`.

7. **No double-posted accrual — the idempotency promise made concrete.** Two
   committed periodic accruals for the same `(loan, accrual_period)` is the
   duplicate the real COB re-run risks. Captured as `duplicate_accrual` /
   `double_posted_accrual` (prevented), gated by the same `deduped` precondition.
   The idempotency KEY is decided here as `(loan, kind, accrual_period)` for an
   accrual (see open decision 1).

8. **Balance is a consistent function of the read.** `balance_well_formed`: a
   repayment reduces the outstanding balance by `amount`, an accrual increases
   it. Tying `balance_after` to `balance_before` makes a stale-read commit (a
   lost update) observable, reinforcing requirement 4.

9. **One inductive invariant, `honours_contracts`,** conjoins the four contract
   guarantees over every committed posting; `post` is the only writer of
   `committed` and its guard implies each conjunct, so the invariant is
   preserved by construction. The five `establish` clauses cite it as the proven
   ground for the `satisfies` obligations.

10. **Progress objective (anti-vacuity floor).** An eligible posting (deduped,
    fenced, version-checked, legs balanced, balance well-formed and
    non-negative) commits `within one_posting_cycle`. Without this, the
    invariants are vacuously met by a posting that never commits — which is
    exactly a do-nothing implementation. Bounded, so it stays safety (N6).

## Decisions I had to surface rather than guess

1. **Accrual idempotency key.** The contract says "anything applied must have
   been deduped against its idempotency key" but does not say what the key is.
   The real COB accrual path has NO idempotency key at all (see hazard C). I
   chose `(loan, kind, accrual_period)` because that is the granularity at which
   a re-run double-posts. If the intended key is finer (per schedule
   installment) or coarser (per COB business-date across all loans), the
   `duplicate_accrual` predicate must change. FLAGGED, not silently fixed.

2. **Atomicity boundary — is the journal posting in the same transaction as the
   balance update?** The spec models the commit as ONE atomic act
   (`committed(p)` covers balance + legs + txn record). The real code does not
   guarantee this cleanly (hazard E): journal entries are posted inside a loop
   through a nested `@Transactional` call, and `loan.accruedTill` is updated
   after. I specified the correct-behaviour atomic version and flagged the real
   divergence rather than modelling the buggy interleaving.

3. **Fencing token semantics.** `DistributedLock` promises a monotonic fencing
   token rejected if stale. The real Fineract `account_lock` is a logical marker
   row, not a fencing-token mechanism and not a row-level `FOR UPDATE` (hazard
   D). I modelled `fenced(p)` as the contract intends; whether the deployment
   actually issues and checks fencing tokens is an assumption the spec cannot
   verify from the contract alone.

4. **What "balance" means for a loan.** A loan has several balances (principal
   outstanding, interest outstanding, total outstanding). The contract's
   `balance_after : Money` is a single scalar. I treated it as the outstanding
   balance the posting moves. If the store versions/CHECKs a different column
   than the one the posting computes, the non-negative and version promises
   attach to different quantities. FLAGGED.

5. **Repayment idempotency.** Repayments in Fineract DO go through the command
   pipeline (CommandSource / idempotency), unlike accruals. I keyed a repayment
   by its posting identity (a proxy for its command's idempotency key) rather
   than inventing a business key. The `deduped` guard covers both kinds
   uniformly.

## Correctness hazards in the real Fineract code

Confirmed by reading the source (file:line where quoted).

- **A. Loan-generated journal entries are never balance-checked.**
  `checkDebitAndCreditAmounts` (debit sum == credit sum) is called only on the
  manual REST journal-entry path and opening-balance path
  (`JournalEntryWritePlatformServiceJpaRepositoryImpl.java:197,217,651`). The
  loan path `createJournalEntriesForLoan` (line 540) delegates straight to
  `accountingProcessorForLoan.createJournalEntriesForLoan(loanDTO)` (line 549)
  with NO balance check. An accrual/repayment that computes unbalanced legs is
  committed silently — a direct breach of `GeneralLedger.entries_balance`.
  This is the `unbalanced_posting` fault the spec prevents. CONFIRMED from source.

- **B. The persistence base has no optimistic-lock version.**
  `AbstractPersistableCustom` (fineract-core) carries only `@Id` and a transient
  `isNew` flag — no `@Version` (whole file, lines 1–71). So EVERY entity that
  extends it and is NOT the Loan aggregate — including the journal-entry and
  loan-transaction records — commits with no version check under the default
  READ COMMITTED isolation. The Loan entity itself DOES declare `@Version`
  (`Loan.java:115`), so the store contract's `commit_checks_version` is honoured
  for the loan aggregate but NOT for the ledger/transaction rows written in the
  same operation. Nuance worth stating precisely: the contract's real-gap note
  is about the base class and is correct; the loan aggregate is the exception.
  CONFIRMED from source.

- **C. The periodic-accrual COB path bypasses the idempotency pipeline.**
  `AddPeriodicAccrualEntriesBusinessStep.execute(Loan)` calls
  `loanAccrualsProcessingService.addPeriodicAccruals(businessDate, loan)`
  directly — no `CommandSource`, no idempotency key. The only duplicate guard is
  a query `existsNonReversedByLoanAndTypesAndOnOrAfterDate(...)` plus the
  `loan.accruedTill` marker, both of which depend on the accrual transaction and
  the `accruedTill` update being committed. If the transaction fails after the
  accrual rows are written/flushed but before `accruedTill` is durably updated,
  a re-run re-posts the same accrual. A concurrent COB run reading the same
  `accruedTill` can also double-compute. This is the `double_posted_accrual`
  fault. CONFIRMED from source (agent-read; step file is 58 lines, delegates to
  the `@Transactional addPeriodicAccruals`).

- **D. The COB "lock" is a logical marker, not mutual exclusion.** The
  `account_lock` row (LOAN_INLINE_COB_PROCESSING) is created/updated per
  business date; it is not a row-level pessimistic lock and issues no fencing
  token. Two concurrent COB jobs can both see the lock and proceed. This is why
  the spec's `fenced` promise is aspirational relative to the real code:
  `DistributedLock.write_is_fenced` is NOT actually enforced by the current
  implementation. HAZARD relative to contract.

- **E. Non-atomic ordering of legs vs balance.** Within the single
  `@Transactional addPeriodicAccruals`, journal entries are posted inside a loop
  over the accrual transactions (each via a nested `@Transactional`
  `postJournalEntriesForLoanTransaction`), and `loan.setAccruedTill(tillDate)`
  is set afterward. The balance/marker update is not obviously atomic with the
  per-transaction journal posting; a partial failure can leave transactions/legs
  written with the loan marker un-advanced (feeds hazard C). CONFIRMED via agent
  read of `LoanAccrualsProcessingServiceImpl`.

- **F. No non-negative balance check at commit.** No validation enforces the
  loan outstanding balance staying `>= 0` before commit on the accrual path; GL
  leg balance is the only accounting check and it is skipped for loans (hazard
  A). A mis-computed accrual/repayment can drive the balance negative
  undetected. This is the `negative_balance` fault the spec prevents. Reported
  by agent read; consistent with the store contract carrying the non-negative
  CHECK precisely because the app layer does not.

## Confidence on the contract promises the spec claims to satisfy

- `entries_balance` — spec enforces it on the guard; HIGH the spec is correct,
  but the real code does NOT honour it (hazard A). The spec is what a correct
  implementation must add.
- `balance_non_negative` — spec enforces it; MEDIUM-HIGH. Depends on which
  balance column the store CHECKs matching the one the posting computes (open
  decision 4). Real code has no app-level check (hazard F).
- `commit_checks_version` — spec enforces it; MEDIUM. Honoured for the Loan
  aggregate (`@Version`), NOT for the ledger/txn rows (hazard B). The single
  `Posting` subject over-claims here; see hazard B for the precise split.
- `write_is_fenced` — spec enforces it; LOW against the real code. The current
  `account_lock` is not a fencing mechanism (hazard D). The promise is modelled
  as intended but not met by Fineract today.
- `apply_needs_dedup` — spec enforces it; MEDIUM. True for repayments (command
  pipeline), FALSE for periodic accruals (hazard C). The spec's `deduped` guard
  is exactly the missing control.
