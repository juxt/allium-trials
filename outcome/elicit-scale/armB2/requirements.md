# Loan-account balance-change: requirements captured

## What the operation does

Apply a single change to one loan account's outstanding balance. The change is
one of a repayment, an interest posting, or a generic adjustment. The service
reads the current balance, computes the new balance from the change, and commits
the new balance to the store.

## Requirements the spec captures

1. **Single-account effect.** The operation targets one named account. No other
   account's balance changes. This falls out of the postcondition mentioning
   only `balance(a)`; every observable not named in `ensures` is held fixed.

2. **Balance is money and is stored per account.** `balance(Account) : Money` is
   the observable state read in step 1 and written in step 3.

3. **The committed balance is old-plus-delta.** The new stored balance equals the
   balance read at the start plus the signed delta computed for the change:
   `balance(a) = old(balance(a)) + delta(a, kind, amount)`. Using `old(...)`
   ties the value committed in step 3 to the value read in step 1, so the read
   and the write are anchored to the same starting point.

4. **Balance never goes negative.** A loan's outstanding balance is money owed;
   it cannot be negative. This is stated as an invariant that must hold in every
   reachable state, not merely as a postcondition, so it also constrains any
   other path into the store.

5. **Over-repayment is refused, not silently clamped.** The action guard
   requires `balance(a) + delta(...) >= 0`. A repayment larger than the
   outstanding balance would breach this guard and is therefore not permitted by
   this operation. The spec deliberately does not clamp to zero or route the
   excess anywhere, because the brief does not say what should happen to an
   overpayment (see open question O1).

6. **Amount is non-negative.** The presented change amount is a magnitude;
   direction comes from `kind` via `delta`. The guard `amount >= 0` rejects
   negative amounts.

7. **Only eligible accounts may be changed.** The guard requires
   `changeable(a)`. Whether an account is eligible (e.g. open, not written off)
   is assumed rather than defined, because the brief says nothing about account
   lifecycle.

8. **Direction of change is by kind.** Repayments decrease and interest postings
   increase the balance. This is carried by the sign of `delta`, left opaque
   because the brief does not give the arithmetic.

## Modelling choices worth noting

- `delta`, `changeable` are declared `given` (assumed, no body). This keeps the
  spec honest: it states the shape of the computation and the eligibility check
  without inventing rules the brief did not give.
- `ChangeKind` includes an `Adjustment` case because the brief lists repayment
  and interest posting only "for example", implying the operation is generic
  over change kinds.

## Decisions the brief does not determine (surfaced, not guessed)

- **O1 — Over-repayment handling.** If a repayment exceeds the outstanding
  balance, what happens to the excess? Options: reject the whole change (what
  this spec does, via the guard), clamp the balance to zero and refund/park the
  remainder, or allow a credit (negative-signed) balance. The non-negative
  invariant rules out the last unless the balance model changes. **Needs a
  decision.**

- **O2 — Concurrency and lost updates.** The read-compute-commit sequence is a
  read-modify-write. If two changes run concurrently against the same account,
  one commit can overwrite the other unless the commit is conditional on the
  balance still being the value that was read. The spec's `old(balance(a))`
  expresses the intended anchoring but does not by itself mandate optimistic
  locking, a version check, or serialisation. **What isolation/atomicity is
  required?**

- **O3 — Rounding and currency.** `Money` is treated as exact. Real interest
  postings involve rounding rules (half-up, banker's) and a currency/scale.
  Whether the amount and balance share a currency, and how fractional results
  are rounded, is undefined here. **Needs rounding policy and currency model.**

- **O4 — Failure and atomicity of the three steps.** If the commit (step 3)
  fails after the balance has been computed, what is the required behaviour: no
  change visible (atomic), retry, or a recorded failure? The brief does not say.

- **O5 — Existence and creation.** The operation assumes the account already
  exists in the store. Behaviour for an unknown account id is undefined.

- **O6 — Idempotency / replay.** If the same change request is delivered twice
  (e.g. a retried message), must the balance change once or twice? No request
  identity or dedup key is modelled, so replays would apply twice. **Needs a
  decision on idempotency.**

- **O7 — Audit and provenance.** A loan servicing system usually must record who
  applied the change, when, and why, and keep the prior balance. The brief only
  asks to change the balance, so no ledger/audit trail is specified. **Confirm
  whether an audit record is in scope.**

- **O8 — Upper bounds / limits.** Whether interest postings or adjustments are
  capped (e.g. cannot exceed a credit limit or a maximum principal) is not
  stated. Only the lower bound (zero) is enforced.

- **O9 — Change-kind set.** The exact, closed set of change kinds is not given.
  This spec assumes repayment, interest posting, and a generic adjustment; the
  real set may be larger (fees, waivers, write-offs) and each may have its own
  rules.
