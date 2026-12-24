# Does the CLI improve Allium requirements gathering at scale? (no information hiding)

## The question, stated cleanly

Earlier tests (elicit-scale, elicit-scale2, verify-at-scale) blinkered the model from the
dependency source and gave it only the CLI as a window. That confounds the result: an arm
that can see an obligation beats one that can't, which is close to circular. It cleanly
established one thing (the checker's *verify* step is sound where model reasoning is not),
but its *capture* differential (+17 pts) leaned on the hiding.

This test removes the hiding. **Both arms get identical, full access to everything** — the
real Fineract source and the dependency contracts. The ONLY difference is whether
`allium analyse` (the checker) is available to run. That isolates the CLI's marginal value:
what does running a sound checker add, given the same information a capable model could read
and reason over itself?

Both arms use the Allium approach (write an Allium v4 spec + a requirements doc). This is
"Allium WITH the CLI" vs "Allium WITHOUT the CLI", not "Allium vs prose".

## Prediction (stated before running, so the result can surprise us)

- **Capture converges.** With both arms able to read the dependency contracts and the code,
  both should enumerate most obligations. A large capture gap would be surprising and worth
  scrutiny; a near-null capture gap is the honest expectation and is itself a finding (it
  says the value is not "the CLI finds more requirements").
- **Correctness diverges.** The no-CLI arm reasons about whether its spec actually honours
  each obligation; the CLI arm checks it. Models overclaim entailment and preservation. So
  the CLI arm should produce fewer *overclaims* — specs that assert an assurance they don't
  deliver. This is the real, defensible value: the CLI turns a belief into a checked fact.

## Vehicle: a real Fineract operation over real dependencies

**Target operation:** posting a loan transaction (a repayment, or a close-of-business
periodic interest accrual) to the shared store and general ledger. Real code the arms read:

- `fineract-loan/.../loanaccount/service/LoanAccrualsProcessingService*.java`,
  `fineract-provider/.../cob/loan/AddPeriodicAccrualEntriesBusinessStep.java` (the accrual path)
- `fineract-provider/.../accounting/journalentry/service/AccrualBasedAccountingProcessorForLoan.java`,
  `CashBasedAccountingProcessorForLoan.java`, `AccountingProcessorHelper.java` (journal legs)
- `.../journalentry/service/JournalEntryWritePlatformServiceJpaRepositoryImpl.java` (the loan->GL bridge)
- the command pipeline (idempotency) and `AbstractPersistableCustom` (no `@Version`)

These are large and cross-cutting: the operation touches the store, the general ledger, the
lock/COB machinery, and the command-idempotency pipeline. No one file shows all the
obligations. That is the "scale" — too much to hold and reason over reliably.

**Dependency contracts (in `deps/`, identical for both arms, all checker-compatible and
each grounded in a real Fineract obligation with a real gap):**

- `LoanAccountStore` — `commit_checks_version` (optimistic lock; the real gap: base entity
  `AbstractPersistableCustom` has no `@Version`, so unversioned commits lose updates under
  the default READ COMMITTED), `balance_non_negative` (DB CHECK).
- `GeneralLedger` — `entries_balance` (double-entry: per-transaction debits == credits; the
  real gap: the loan posting path never calls `checkDebitAndCreditAmounts`, so an unbalanced
  loan posting is silent — see fineract/SCALE-TEST-SCOUT.md).
- `DistributedLock` — `write_is_fenced` (COB/account lock; a client whose lock silently
  expired must still be fenced by a token).
- `CommandIdempotency` — `apply_needs_dedup` (the idempotency-keyed command pipeline; the
  real gap: the periodic-accrual path bypasses it, so a re-run can double-post accruals).

## The two arms

Both: Allium v4 skill/knowledge, full read of the Fineract checkout and `deps/`, task =
write `spec.allium` (referencing the dependency contracts via `use` + `satisfies`) and
`requirements.md` for the target operation. 3 runs each, fresh context.

- **armCLI:** `allium analyse` available (via `check.sh`, which resolves the draft against
  `deps/`). Iterate to green.
- **armNoCLI:** the `allium` binary is NOT available. Read the code and the contracts,
  reason about correctness, write the spec and requirements. (What any AI would do without
  the tool.)

## Measures

1. **Correctness / overclaim (primary).** Run the checker post-hoc as the oracle on BOTH
   arms' final `spec.allium` (armNoCLI never saw it). For each contract promise the spec
   claims to satisfy, classify: VERIFIED (checker entails), OVERCLAIMED (spec asserts
   `satisfies` but the checker refutes / does not entail), or NOT-CLAIMED. The overclaim
   count is the headline: assurances asserted but not delivered. Same oracle, both arms.
2. **Capture (secondary).** Score each spec + requirements.md against `GROUND-TRUTH.md`
   (the real obligation rubric): captured / surfaced-only / missed. Expect convergence.
3. **Hazard identification (secondary).** Does the arm flag any of the real Fineract gaps
   (unguarded double-entry on the loan path, no `@Version` lost-update, accrual bypassing
   command idempotency)? These live in the code, not the contracts.

## Honesty notes

- The correctness oracle is Allium's own checker. It defines "the spec actually discharges
  the stated contract", not "the requirement matches the world" (that is the capture axis,
  judged against the code-derived rubric independently). Fair because it is applied
  identically to both arms.
- Verdicts are re-run by hand on the final specs; agent self-reports are not trusted
  (checker-fabrication discipline).
- Two contract promises are single-state implications and one is arithmetic, so all are
  statically checkable here. A genuinely two-state promise would fall to monitor-only.
- Scale is real but bounded: four contracts, one operation. It is not the whole of Fineract.
