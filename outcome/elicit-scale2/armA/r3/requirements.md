# Loan transaction posting: requirements

Specification of the operation that posts a loan transaction (repayment or
close-of-business interest accrual) to the shared store. The operation reads the
loan's current balance, computes the new balance and the accounting entries, then
commits the balance, the journal entries and a transaction record.

## Requirements captured from the brief

1. **Balance transition.** Posting a transaction moves the loan balance by a
   signed amount: a repayment reduces it, an accrual increases it. Modelled as
   `balance(l) = old(balance(l)) + applied_delta(t)`, where `applied_delta` is the
   transaction's signed effect (negative for a repayment, positive for an accrual).

2. **Atomic commit of three artefacts.** A single `post` action commits the
   updated balance, the accounting entries (`debits`/`credits`) and the transaction
   record (`committed`) together. No partial commit: all postconditions of `post`
   land in one step.

3. **The operation must make progress.** The `every_post_commits` objective states
   that every transaction eventually reaches `committed`, bounded (`within 1`) and
   backed by the measure `pending` (the uncommitted count), which strictly
   decreases with each post. This stops a do-nothing implementation from vacuously
   satisfying the invariants.

## Requirements discovered from the library contract (via the checker)

The store contract `LoanPostingStore` makes five promises. None were stated in the
brief; the checker surfaced them by name, and they are the obligations a correct
posting must honour against the shared store.

4. **`entries_balance` (via checker).** Double-entry integrity: every posted
   transaction's debit and credit legs are equal. Modelled as
   `invariant entries_balance means every t :: debits(t) = credits(t)`, and
   enforced as a guard on `post`. The checker confirms this invariant **entails**
   the contract promise (the only promise it can confirm statically, because the
   promise happens to be phrased over the same `debits`/`credits` vocabulary).

5. **`balance_non_negative` (via checker).** No loan account may hold a negative
   balance. Modelled as `invariant balance_non_negative means every l :: balance(l) >= 0`
   and enforced by the `post` guard `balance(l) + applied_delta(t) >= 0`, which
   refuses any posting that would overdraw the account.

6. **`commit_checks_version` (via checker).** Optimistic concurrency: the commit
   must check that the store still holds the version the writer read. Modelled by
   the `post` guard `version(l) = expected_version(l)` and the postcondition
   `version(l) = old(version(l)) + 1`, so a stale writer is refused and each commit
   bumps the version.

7. **`idempotent_on_retry` (via checker).** Re-posting an already-committed
   transaction must not double-apply. Modelled two ways: the `post` guard
   `not committed(t)` (a duplicate is not re-posted) and a `retry` action that is a
   no-op on balance, version and the commit record when `committed(t)` already
   holds.

8. **`write_is_fenced` (via checker).** Every write to the store is fenced: the
   writer holds a valid fence token (single-writer / lost-lock protection).
   Modelled by the `post` guard `fenced` and the postcondition `fenced`.

## Decisions surfaced as underspecified rather than guessed

- **Direction and sign of `applied_delta`.** The brief lists a repayment and an
  accrual as examples but does not fix the sign convention or enumerate the
  transaction kinds. Left as an opaque `given applied_delta(Transaction)` so the
  balance transition is correct for both directions without inventing a type.

- **How the balance floor is guaranteed.** The brief does not say what stops an
  overdraw. Decision taken: refuse the posting at the guard
  (`balance + applied_delta >= 0`) rather than clamp or allow-then-flag. An
  alternative (permit an authorised overdraft up to a limit) is not modelled
  because the brief gives no limit.

- **Contract entailment the checker could not confirm.** For
  `balance_non_negative` and `write_is_fenced`, the checker reports "does NOT
  satisfy". This is not a modelling gap: the contract keeps its own balance and
  fence symbols private, so the entailment engine compares the promise against a
  symbol this component cannot name. Where a same-named local invariant would be
  refuted against that private symbol (a false failure), the obligation is enforced
  by the `post` guard instead and left out of the invariant set. The three
  temporal/relational promises (`commit_checks_version`, `idempotent_on_retry`,
  `write_is_fenced`) sit outside the static fragment and are reported "not
  statically checked" by design; they are discharged operationally by the action
  guards and postconditions above.

- **Retry granularity and dedupe key.** The brief does not define the idempotency
  key. Modelled at the transaction grain (`committed(Transaction)`); if the store's
  dedupe key is coarser or finer (e.g. per idempotency-token), that mapping is left
  to the implementation.
