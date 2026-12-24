# Posting a loan transaction — requirements, open questions, hazards

## The operation

Posting one loan transaction to the shared loan-account store and the general ledger.
Two kinds share the path:

- **Repayment** (client-initiated, command-driven). Reduces the loan's outstanding
  balance. Debits Fund Source; credits Loan Portfolio (principal), Interest Receivable,
  Fees Receivable, Penalties Receivable, or Overpayment, one credit leg per component.
- **Close-of-business periodic interest accrual** (COB batch step, `addPeriodicAccruals`).
  Recognises interest/fee/penalty receivable and income. Debits the receivable accounts;
  credits the income accounts (Interest on Loans, Income from Fees, Income from Penalties).
  It does **not** change the loan's outstanding principal balance; it moves value between
  receivable and income only, and updates the installment's accrued portions.

Both read the loan's current state, compute the journal legs (and the new balance, for a
repayment), then commit the balance, the journal entries and a transaction record as one
unit of work.

## Requirements the spec captures

Each is stated so it follows from how the posting is constructed, not by re-asserting the
contract promise.

1. **Version-gated commit** (`commit_checks_version`, from `LoanAccountStore`). Nothing is
   committed to the store without its optimistic-concurrency version check first. Captured
   as a precondition of `post` (`version_checked(p) = true`) plus the invariant
   `committed(p) implies version_checked(p)`.

2. **Non-negative balance floor** (`balance_non_negative`, from `LoanAccountStore`). A
   committed posting never leaves the outstanding balance negative. Captured by *deriving*
   the new balance in `post`: a repayment is refused (`requires ... (balance(l) -
   amount(p)) >= 0`) if it would overpay; an accrual leaves the balance unchanged. The
   floor is a guard on the transition, not a bare assumption.

3. **Balance effect by kind.** A repayment nets the outstanding balance down by its
   amount; an accrual leaves it unchanged. Captured with `when kind(p) = repayment` /
   `when kind(p) = accrual` guarded `ensures`. This is the material behavioural fact the
   two kinds do not share, and it is what makes the non-negative floor apply to repayments
   but be vacuous for accruals (an accrual can never drive the balance negative).

4. **Double-entry** (`entries_balance`, from `GeneralLedger`). Debit legs and credit legs
   sum equal. Captured by construction: both totals are built from the same transaction
   `amount` (`debits(p) = amount(p)`, `credits(p) = amount(p)`), so equality follows. The
   `commit_journal` guard `requires debits(p) = credits(p)` stands in for the
   `checkDebitAndCreditAmounts` guard the real loan path omits (hazard B).

5. **Fenced write** (`write_is_fenced`, from `DistributedLock`). Every committed write
   carries its grant's current fencing token. Captured as a precondition of `commit_write`
   plus `committed(p) implies fenced(p)`.

6. **Dedup before apply** (`apply_needs_dedup`, from `CommandIdempotency`). Nothing is
   applied that was not first deduplicated against its idempotency key. Captured as a
   precondition of `apply_command` plus `applied(p) implies deduped(p)`.

7. **Anti-vacuity / progress.** The operation must actually drive postings to committed.
   An `objective every_posting_commits within 1 measure pending` with `pending` strictly
   decreasing per `post` prevents a do-nothing implementation from satisfying the safety
   invariants vacuously.

8. **Atomic unit of work.** The store row, the ledger transaction, the fenced write and
   the idempotent command are four views of one posting identity. In the real code the
   whole method runs inside a single `@Transactional`.

## Decisions I could not determine — surfaced, not guessed

- **Whether the four commits are genuinely one atomic transaction across store, GL, lock
  and idempotency, or only across the store+GL JPA transaction.** The COB accrual path is
  `@Transactional` (one DB transaction over transaction records + journal entries). The
  distributed lock and the idempotency pipeline are separate infrastructure; whether their
  state changes participate in the same atomic boundary is not visible from the code read.
  The spec models them as views of one posting, which is the *intended* contract, but the
  real atomicity guarantee across all four is unconfirmed. Flagged rather than assumed.

- **Fencing token existence.** The `DistributedLock` contract promises a monotonic fencing
  token on every grant. I found no fencing-token mechanism on the COB/account lock in the
  code read; the GL write appears unfenced. The spec states the obligation a correct
  implementation must meet; whether the current lock issues a token at all is unconfirmed
  (see hazard C).

- **Repayment payment-allocation order.** A repayment splits across principal, interest,
  fees, penalties by an allocation strategy. The spec treats the posting `amount` as a
  single figure driving one debit and one credit total; it does not model the per-component
  split or the allocation order. This is deliberate scope: the contracts speak in
  per-transaction totals, and double-entry / non-negative hold at that granularity. The
  per-component allocation is a separate obligation not covered here.

- **Progressive vs cumulative accrual.** The code has two accrual modes (progressive uses
  `ACCRUAL_ADJUSTMENT`; cumulative reverses prior accruals and recreates them). The spec
  models a single accrual posting; it does not capture the reverse-and-recreate or the
  adjustment machinery. The double-entry and no-balance-change facts hold for both modes,
  so the captured obligations are mode-independent; the reversal bookkeeping is out of scope.

- **What "amount" means for a multi-leg repayment.** Modelled as the total applied. If the
  real intent is that each component leg must independently balance, that is a stronger
  obligation the single-amount model does not express.

## Correctness hazards noticed in the real Fineract code

- **Hazard A — no optimistic version, so lost updates.**
  `AbstractPersistableCustom` (the base entity, `fineract-core/.../AbstractPersistableCustom.java`)
  has `@Id` with `IDENTITY` generation but **no `@Version` field**. Under the default
  READ COMMITTED isolation, two concurrent commits on the same loan can each read, compute
  and write, and the second silently overwrites the first (a lost update). The
  `LoanAccountStore` contract promises `commit_checks_version`; the base persistence class
  provides no version to check. This is the store contract's own stated gap, confirmed in
  the code.

- **Hazard B — loan-generated journal entries are never balance-checked.**
  `checkDebitAndCreditAmounts` (the debit==credit guard) is called only on the manual/REST
  journal-entry path
  (`JournalEntryWritePlatformServiceJpaRepositoryImpl` lines ~197, ~217, ~651). The
  loan posting path (`AccrualBasedAccountingProcessorForLoan.createJournalEntriesForLoan`,
  `CashBasedAccountingProcessorForLoan.createJournalEntriesForLoan`) never calls it. Balance
  holds only *by construction* — each `populateCreditDebitMaps` call adds the same amount
  to a debit and a credit account. If account resolution misconfigures (a
  product-to-GL mapping missing or resolving both legs to the same account), or a component
  fails part-way through a multi-leg build, an unbalanced or self-cancelling loan posting is
  committed silently. There is no post-hoc `sum(debits) == sum(credits)` assertion.

- **Hazard C — the account/COB lock has no fencing token; the GL write is unfenced.**
  The `DistributedLock` contract promises a monotonic fencing token rejecting stale writes.
  The code read found no fencing token on the account/COB lock. A worker that pauses (GC,
  partition) past a silent lock expiry, then resumes and commits, is not fenced off; its
  stale write lands. The spec states the fencing obligation; the code does not meet it.

- **Hazard D — the periodic-accrual COB path bypasses the idempotency pipeline; a re-run
  can double-post.**
  `addPeriodicAccruals` is invoked directly from `AddPeriodicAccrualEntriesBusinessStep`
  (COB), not through the `CommandSource` / idempotency-key pipeline. It has only a weaker,
  conditional guard: for progressive loans it skips when a non-reversed ACCRUAL already
  exists on/after the date **and** `hasNoActiveChargeOnDate` (so with an active charge due
  that date the skip does not fire); for adjustments it dedups on same date + same amount.
  These in-domain checks are narrower than key-based dedup, so a COB re-run (retry after a
  partial failure, or a duplicated batch trigger) can double-post the same accrual. This is
  the idempotency contract's stated gap, confirmed.

- **Minor — accrual reversal matches by transaction id, not per leg.**
  Reversal (`createJournalEntryForReversedLoanTransaction`) finds all unreversed entries for
  a transaction id and posts opposite legs. There is no per-component cascade; a partial
  reversal per component type is not expressible. Not a violation of the four contracts,
  but relevant to any double-post cleanup after hazard D fires.
