# Loan posting operation — requirements captured

The spec models one operation: `post`, which posts a loan transaction (a repayment
or a close-of-business accrual) against a loan account, and commits the updated
balance, the accounting journal entries and a transaction record to the shared
`LoanPostingStore`.

## Requirements from the brief

1. **Read-compute-commit shape.** The operation reads the account's current
   balance, computes a new balance and the accounting entries, then commits
   atomically. Modelled as a single guarded `action post(a, p, amount)` whose
   postcondition relates pre-state (`old(balance(a))`) to post-state.

2. **Balance decreases by the posted amount.** `balance(a) = old(balance(a)) - amount`.
   Modelled for a repayment (a debit that reduces the balance).

3. **Posted amount is positive.** `amount > 0`. A posting of zero or a negative
   amount is not a valid transaction.

4. **The posting records the resulting balance.** `balance_after(p) = balance(a)`
   ties the transaction record to the balance actually committed.

## Requirements discovered from the checker (contract obligations)

The `LoanPostingStore` contract places five promises on any client that commits a
posting. Each is stated as `committed(p) implies <obligation>`. All five were
learned only from the checker's diagnostics; none is in the brief.

5. **balance_non_negative (via checker).** A committed posting must leave a
   non-negative resulting balance: `committed(p) implies balance_after(p) >= 0`.
   Enforced by the guard `old(balance(a)) - amount >= 0` (the debit may not
   overdraw the account) and restated as an invariant. **Statically entailed.**

6. **entries_balance (via checker).** A committed posting's journal must balance:
   `committed(p) implies debits(p) = credits(p)`. Enforced by the guard
   `debits(p) = credits(p)` and restated as an invariant. **Statically entailed.**

7. **commit_checks_version (via checker).** A commit must have performed an
   optimistic version/CAS check: `committed(p) implies version_checked(p)`.
   The `post` action establishes `version_checked(p)` as a postcondition of the
   same atomic commit that sets `committed(p)`.

8. **idempotent_on_retry (via checker).** A commit must be de-duplicated so a
   retry of the same posting does not double-post: `committed(p) implies deduped(p)`.
   Established as a postcondition of `post`.

9. **write_is_fenced (via checker).** A commit's write must carry a valid fencing
   token, so a stale/zombie writer cannot clobber the store:
   `committed(p) implies fenced(p)`. Established as a postcondition of `post`.

Requirements 7-9 are relational, two-state obligations. The checker classifies
them in its boolean fragment and reports that they are "not entailed" / "not
statically checked" — the static checker cannot discharge a relational two-state
promise from an invariant alone. Per the checker's own instruction ("enforce it by
construction with an action guard or postcondition, and monitor it at runtime"),
the spec discharges them by construction: the single atomic `post` action sets each
of `version_checked`, `deduped` and `fenced` at the same instant it sets
`committed`, so no state in which the implication fails is reachable. They remain
runtime-monitorable.

## Decisions underspecified by the brief (surfaced, not guessed)

- **Transaction direction / sign.** The brief mentions both repayments (reduce the
  balance) and interest accruals (increase it). I modelled a repayment
  (`balance = old(balance) - amount`). A generic posting would need a signed
  amount or a transaction-type discriminator; not modelled to keep the operation
  focused. **This is the main open decision.**

- **Overdraft policy.** The contract forbids a committed posting from leaving a
  negative balance. The brief does not say whether an overdraft-inducing posting
  should be rejected or clamped. I chose to reject it (guard
  `old(balance(a)) - amount >= 0`), which is the conservative reading and also
  satisfies `balance_non_negative`.

- **What "the accounting entries" are.** The brief says entries are computed but
  not their structure. I modelled the single obligation the contract cares about:
  total `debits(p)` equals total `credits(p)`. Individual ledger lines are not
  modelled.

- **Idempotency key / retry identity.** The contract requires de-duplication but
  not the key by which a retry is recognised (transaction id, client token). Left
  as the opaque fact `deduped(p)`.

- **Fencing token source.** The contract requires a fencing token but not where it
  comes from (lease epoch, store-issued generation number). Left as `fenced(p)`.

- **Atomicity across the three writes.** The brief says balance, journal entries
  and transaction record are committed together. Modelled as a single action, so
  they are atomic by construction; the store's transaction/rollback mechanics are
  out of scope of this component.

- **Liveness.** No `objective` is asserted (the checker notes the spec says what
  must not happen, not what must happen). Whether every accepted posting must
  eventually commit within a bound is a liveness requirement the brief does not
  state; left out rather than guessed.
