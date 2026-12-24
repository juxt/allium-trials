# Loan transaction posting — requirements captured

This is the behaviour my `spec.allium` pins down for posting a single loan
transaction (repayment or close-of-business interest accrual) to a shared store,
plus the decisions I could not settle from the brief and chose to surface rather
than guess.

## Requirements the spec captures

### State and structure
- A posting concerns one **loan account**, one **transaction** record, and one or
  more **journal entries**, all in a shared durable store.
- A transaction has a **kind** (repayment or interest accrual), an **amount**, and
  the **account** it applies to.
- A journal entry carries a **debit** leg, a **credit** leg, its **ledger**, and the
  transaction it belongs to.
- `posted` / `recorded` flags model durable visibility. The intent is that the
  balance change, the journal entries and the transaction record all become visible
  together.

### Atomicity and ordering
- The read-compute-commit sequence is treated as one **atomic action**. There is no
  intermediate observable state in which the balance has moved but the entries or the
  transaction record are missing. Steps 1-3 of the brief collapse into a single
  guarded transition; observables not named in `ensures` are unchanged.
- Entries must be computed and balanced **before** commit: the guard requires
  `balanced(t) and has_entries(t)`.

### Concurrency (shared store)
- Posting uses **optimistic concurrency**. The operation reads the account
  `version` at the start (`seen`) and may only commit if the version is still `seen`.
- A successful commit **increments** the version by one.
- Committing against a stale version is a fault (`lost_update`) that must be
  **prevented**, not merely reported. This is the guarantee against lost updates from
  concurrent posters reading the same balance.

### Idempotency
- A transaction may be posted **at most once**: the guard requires `not posted(t)`.
  Re-submitting the same transaction cannot double-apply the balance change.

### Accounting integrity (double-entry)
- Every **posted** transaction is **balanced**: total debits equal total credits.
- Every posted transaction has at least one journal entry.
- Debit and credit legs are **non-negative**; amounts are non-negative.

### Balance rules
- A loan balance is **never negative** (invariant `nonneg_balance`).
- **Repayment** reduces the balance by the amount; it is refused if it would take the
  balance below zero (`balance - amount >= 0`).
- **Interest accrual** increases the balance by the amount.
- Direction of the balance change is carried by the transaction **kind**, not by the
  sign of the amount.

## Decisions I could not determine — surfaced, not guessed

1. **Sign / balance convention.** I modelled the loan balance as the non-negative
   amount outstanding (owed by the borrower): repayment decreases it, accrual
   increases it. A system that stores the balance as a negative liability, or that
   separates principal from accrued interest into distinct balances, would need a
   different model. The brief does not say.

2. **Principal vs interest split.** I treated `balance` as a single figure. Real loan
   servicing usually tracks principal, accrued interest, fees and penalties
   separately, and a repayment is allocated across them by a waterfall (interest
   first, then principal, etc.). The allocation policy is unspecified and material.

3. **Overpayment handling.** I refuse a repayment that would drive the balance below
   zero. The alternative (accept it and create a credit balance / refund) is a real
   business choice the brief does not make.

4. **The full set of transaction kinds.** The brief lists repayment and accrual with
   "...". I enumerated only those two. Disbursements, fee charges, write-offs,
   reversals and adjustments likely exist and each has its own sign and ledger rules.

5. **Reversal / correction.** No mechanism for reversing or amending a posted
   transaction. If postings are immutable and corrections are done by compensating
   entries, that needs stating; if in-place edits are allowed, the idempotency and
   version model would change.

6. **Concurrency model choice.** I assumed optimistic concurrency with a version
   stamp because the brief stresses "shared store" and read-then-commit, which is the
   classic lost-update setup. The store might instead offer pessimistic locking or a
   serialisable transaction, in which case the version stamp is redundant. Some
   protection against the read-modify-write race is required; the mechanism is a
   choice.

7. **Idempotency key.** I made the transaction entity itself the unit of
   at-most-once. If clients retry with a fresh transaction id on timeout, the system
   needs a separate client-supplied idempotency key to deduplicate; the brief gives
   no retry semantics.

8. **What the journal entries actually are.** I require balanced double-entry but do
   not fix which ledgers move for each kind (e.g. accrual debits an interest-
   receivable ledger and credits interest income). Those ledger mappings are
   accounting policy the brief does not provide.

9. **Rounding and currency.** `Money` is treated as exact. Interest accrual in
   practice involves a rate, a day-count basis and rounding, and multi-currency
   accounts raise conversion. All out of scope of the brief as written.

10. **Value / accounting date.** No timestamp or business date is modelled. "Close of
    business" accrual implies a value date and possibly period-close ordering
    constraints that a correct implementation may need to guarantee.

## Notes on Allium usage
- `sum ... over` aggregate and `prevent` on a parameterised fault are used on the
  assumption they are available in v4; I could not run a checker. The stated meaning
  is given in comments so the requirement survives even if the surface form must
  change.
