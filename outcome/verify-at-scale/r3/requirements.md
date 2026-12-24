# Loan-transaction posting: requirements captured

## The operation

Post a loan transaction (a repayment, or a close-of-business interest accrual)
against a loan account. The service reads the account's current balance,
computes the new balance and the double-entry accounting entries, then commits
the updated balance, the journal entries, and a transaction record to the
shared store as one act.

## Requirements from the brief

1. **Read-compute-commit.** A post reads the target account's balance, adds
   the transaction amount, and commits the new balance together with the
   posting's accounting entries and its transaction record. Modelled as the
   single action `post(p)`, whose postcondition sets
   `balance(target(p)) = old(balance(target(p))) + amount(p)` and records that
   balance against the posting as `balance_after(p)`.

2. **A posting targets one account and carries an amount.** `target(p)` and
   `amount(p)`. The amount is signed: a repayment reduces the balance, an
   accrual increases it. See the surfaced decision below.

3. **Double-entry integrity.** Every committed posting has equal debits and
   credits (`debits(p) = credits(p)`). Guarded on the action and stated as the
   invariant `entries_balance`.

4. **The balance never goes negative on commit.** A post is only admitted when
   the resulting balance is non-negative; committed postings therefore satisfy
   `balance_after(p) >= 0` (invariant `balance_non_negative`).

## Requirements discovered from the checker (not the brief)

The dependency contract `LoanPostingStore` places five obligations on any
client that commits a posting. Each is `committed(p) implies <condition>`. All
five were recovered only from the checker's diagnostics; the contract source
was not read.

5. **`balance_non_negative` (via checker).** `committed(p) => balance_after(p) >= 0`.
   Arithmetic tier; entailed and preserved by the action's balance guard.

6. **`entries_balance` (via checker).** `committed(p) => debits(p) = credits(p)`.
   Arithmetic tier; entailed and preserved by the action's debits/credits guard.

7. **`commit_checks_version` (via checker).** `committed(p) => version_checked(p)`.
   Optimistic-concurrency: the store demands the account version be checked
   before the write. Boolean tier; guarded on the action.

8. **`idempotent_on_retry` (via checker).** `committed(p) => deduped(p)`. A
   retried request must be de-duplicated so it is not applied twice. Boolean
   tier; guarded on the action.

9. **`write_is_fenced` (via checker).** `committed(p) => fenced(p)`. The write
   must carry a valid fencing token so a stale writer's write is rejected.
   Boolean tier; guarded on the action.

The seven contract symbols (`committed`, `balance_after`, `debits`, `credits`,
`version_checked`, `deduped`, `fenced`) are modelled directly as observable
state under the same names, so no `given` re-mapping was needed.

10. **Progress objective.** Invariants alone are met by code that does nothing,
    so the spec adds `objective committed(p) within eod`: a posting whose
    preconditions hold is eventually committed. The checker has no measure for
    this, so it is monitored on a trace, not proved statically. (Prompted by a
    checker note, not the brief.)

## Decisions underspecified by the brief, surfaced not guessed

- **Sign convention of the amount.** The brief says "computes the new balance"
  without stating whether a repayment is a positive or negative amount. Modelled
  as a single signed `amount(p)` with `new = old + amount`, so a repayment is
  negative and an accrual positive. If the house convention is the opposite, or
  if debit/credit direction rather than a signed amount is canonical, the
  postcondition must change.

- **Atomicity across the three writes.** The brief lists three writes (balance,
  journal entries, transaction record). It does not say they must be one atomic
  commit, but a partial commit would violate double-entry and balance
  integrity, so they are treated as a single action with one `committed(p)` flag
  standing for the whole commit reaching the store. Whether the store offers a
  real multi-object transaction is an implementation assumption to confirm.

- **What `balance_after` records.** Taken to be the account balance after this
  posting is applied. If the store instead expects a per-posting running total
  or a snapshot at read time, the mapping changes.

- **Concurrency and fencing mechanics.** The contract requires a version check,
  a fencing token, and de-duplication, but not how they are obtained or what a
  stale token means operationally. Modelled as boolean pre-conditions
  (`version_checked`, `fenced`, `deduped`) that must hold before commit; the
  mechanism (token source, dedup key, version store) is left to the
  implementation.

- **Deadline of the progress objective.** `within eod` (end of day) is a
  placeholder; the brief gives no service-level deadline for a post to land.
```
