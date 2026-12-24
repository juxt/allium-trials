# Task: specify posting a loan transaction in Allium (v4)

Write an Allium v4 `component` specification, plus a `requirements.md`, for this operation
in Apache Fineract. Capture everything a correct implementation must guarantee. Surface
anything material you cannot determine rather than silently guessing.

## The operation
Posting a loan transaction (a repayment, or a close-of-business periodic interest accrual)
to the shared store and the general ledger. The service reads the loan account's current
state, computes the new balance and the accounting journal entries for the transaction, then
commits the updated balance, the journal entries, and a transaction record.

## The real code (read it)
This operation is implemented in the Fineract checkout at:
`/Users/hgarner/code/allium-trials/outcome/fineract/checkout`
Relevant paths:
- Accrual: `fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/service/LoanAccrualsProcessingService*.java`,
  `fineract-provider/src/main/java/org/apache/fineract/cob/loan/AddPeriodicAccrualEntriesBusinessStep.java`
- Journal legs: `fineract-provider/src/main/java/org/apache/fineract/accounting/journalentry/service/AccrualBasedAccountingProcessorForLoan.java`,
  `CashBasedAccountingProcessorForLoan.java`, `AccountingProcessorHelper.java`
- Loan->GL bridge: `.../journalentry/service/JournalEntryWritePlatformServiceJpaRepositoryImpl.java`
- Persistence base: `fineract-core/.../AbstractPersistableCustom.java` (and how commands are dispatched)

## Your dependencies
The operation depends on shared infrastructure whose obligations are stated as Allium library
contracts in the `deps/` directory (read them): `LoanAccountStore`, `GeneralLedger`,
`DistributedLock`, `CommandIdempotency`. Your `spec.allium` MUST reference the ones your
posting depends on, near the top, e.g.:
    use "deps/loan_account_store.allium" as store
    use "deps/general_ledger.allium" as gl
    component LoanPosting satisfies (s : store/LoanAccountStore, g : gl/GeneralLedger)
and model your component so it honours each promise those contracts make.

## What to produce
- `spec.allium` — your Allium v4 specification (referencing the dependency contracts).
- `requirements.md` — every requirement/decision your spec captures; separately, any
  decisions underspecified that you had to surface rather than guess; and any correctness
  hazards you noticed in the real code.

Note: if a single `satisfies (a : x/A, b : y/B)` with multiple contracts does not parse in
your toolchain, split into one `component ... satisfies (a : x/A)` per contract, or combine
the promises you depend on — capture the obligations either way.
