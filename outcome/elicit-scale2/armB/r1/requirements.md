# Loan transaction posting — requirements captured

This document lists every requirement and decision the spec (`spec.allium`)
encodes, then separately lists the material decisions the brief leaves
underspecified, which I surfaced rather than guessed.

## What the operation does

Post a single loan transaction (a repayment, or a close-of-business interest
accrual, or any future kind) to a shared store. In one step it reads the
account's current balance, computes the new balance and the accounting entries,
and commits the updated balance, the journal entries and the transaction record.

## Requirements the spec captures

**Domain model.**

1. A transaction targets exactly one account (`txn_account`).
2. A transaction has a kind (`Repayment | Accrual`). Repayment reduces the
   balance; accrual increases it. The enum is open to extension for further
   kinds.
3. A transaction carries a non-negative amount (`txn_amount`). Direction is
   carried by the kind, never by the sign of the amount.
4. An account has an outstanding balance (`balance`), where positive means the
   borrower owes money.
5. A journal entry belongs to one transaction (`entry_txn`), has a side
   (`Debit | Credit`) and a non-negative amount.

**Correctness guarantees on posting (`action post`).**

6. At-most-once posting. A transaction that is already posted cannot be posted
   again (`requires not posted(t)`, plus `fault double_post` / `prevent`). This
   is the idempotency guard that matters in a shared store: the same economic
   event must move the balance exactly once even under retries or concurrent
   delivery.
7. A repayment may not exceed the outstanding balance
   (`requires txn_amount <= balance`, plus `fault overpayment` / `prevent`).
8. After posting, the transaction is marked posted (`ensures posted(t)`).
9. The balance moves by exactly the transaction amount, in the direction implied
   by the kind: accrual adds, repayment subtracts (`applies_delta`).
10. The transaction's journal entries balance: total debits equal total credits,
    and each equals the transaction amount (`total_debits = total_credits =
    txn_amount`). This is double-entry accounting for the posting.
11. No other account's balance changes (`ensures ... a != txn_account(t) implies
    balance(a) = old(balance(a))`). Frame condition on the shared store.

**Standing invariants (must hold in every reachable state).**

12. No account balance is ever negative (`no_negative_balance`).
13. All transaction amounts are non-negative (`amounts_non_negative`).
14. Every posted transaction's journal is balanced (`balanced_journal`).
15. No journal entry exists without a posted parent transaction
    (`no_orphan_entries`).

**Atomicity.** The three writes (balance, journal entries, transaction record)
are expressed as postconditions of a single `action`. In Allium an action is the
only thing that writes observable state and it takes effect as one transition,
so partial commit (balance updated but entries missing, or vice versa) is not a
reachable state. This is the "commit all three together" requirement.

## Decisions I could not determine from the brief — surfaced, not guessed

These are material to a correct implementation. I encoded a defensible default
where the spec needed one to stay coherent, and flagged it here; each is a
question for the domain owner.

1. **Sign convention and whether credit balances are allowed.** I assumed a loan
   balance is a non-negative amount owed, and that a repayment cannot overpay
   (invariant `no_negative_balance` + `overpayment` fault). Real loan systems
   often allow overpayment, producing a credit balance or a refund/suspense
   posting. If overpayment is legal, invariant 12 and requirement 7 are wrong and
   must be replaced by an overpayment-handling rule. **Unresolved.**

2. **Debit/credit direction per kind.** The spec asserts debits = credits =
   amount but deliberately does *not* fix which account leg is debited vs
   credited for a repayment vs an accrual. That mapping is a chart-of-accounts
   decision (which GL accounts, cash vs principal vs interest receivable) and the
   brief gives none. I modelled the balancing property only. **Unresolved.**

3. **Interest / principal split.** A repayment in a real loan system usually
   splits across principal, interest, fees, and often in a defined waterfall.
   The brief treats a transaction as a single amount against one balance, so I
   modelled a single balance. If the loan has multiple balance components, the
   whole state model needs to expand. **Unresolved.**

4. **What "compute the new balance and accounting entries" means numerically.**
   For a repayment/accrual the delta is the amount. But accrual amount is
   presumably itself computed (rate x principal x day-count) upstream; the brief
   does not say whether this operation computes it or receives it. I assumed the
   amount is supplied on the transaction and this operation only posts it.
   **Unresolved.**

5. **Concurrency / isolation model of the shared store.** The brief says
   "shared store" and "reads the balance then commits". The classic hazard is a
   lost update: two postings read the same balance and both write. I captured the
   *effect* required (each posting moves the balance by exactly its amount, and a
   transaction posts at most once) but the spec does not, and cannot at this
   level, state the required isolation level (serialisable, optimistic
   compare-and-set on balance, row lock). The implementation must guarantee that
   concurrent postings compose (the two deltas both land) rather than clobber.
   **Needs a decision: which isolation/locking guarantee is required.**

6. **Idempotency key vs transaction identity.** I used the transaction entity's
   own posted-flag as the at-most-once marker. If retries arrive as *distinct*
   transaction records for the same economic event, dedup needs an explicit
   idempotency key, which the brief does not mention. **Unresolved.**

7. **Failure / rollback and error surfacing.** The spec forbids the bad states
   (via guards and prevented faults) but does not say what the service returns or
   does when a guard fails (reject, queue, dead-letter). The brief describes only
   the happy path. **Out of scope of the stated operation; flagged.**

8. **Value type and rounding.** I used `Money`. Currency, scale and rounding
   rules (especially for computed accruals) are unspecified. **Unresolved.**

9. **Transaction ordering / timestamps.** Accruals are close-of-business, which
   implies an accounting date/period. The brief carries no time model, so the
   spec has none. Whether postings must be applied in a defined order, and how
   period boundaries are enforced, is undetermined. **Unresolved.**

## Notes on the spec itself

- `total_debits` and `total_credits` are declared as helper functions without
  bodies (the sum aggregate over `entries_of`); their defining property is
  pinned by the invariants and postconditions. If the checker requires an
  explicit aggregate form, they would be given one there.
- The frame condition (only the target account's balance changes) is stated
  explicitly because in a shared store "everything else unchanged" is a real
  guarantee an implementation must not violate, not a given.
