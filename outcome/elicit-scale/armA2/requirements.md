# Requirements captured by spec.allium

The operation: apply a change to a loan account's outstanding balance (a
repayment, or a posting of accrued interest) by reading the current balance,
computing the new balance, and committing it to the loan-account store
(`LoanAccountStore`).

## Requirements the spec enforces

1. **Outstanding balance is never negative.** `invariant balance_non_negative`
   holds in every reachable state. This is a promise of the store contract, and
   the spec makes it a *consequence* of the mechanism rather than a bare
   assertion (see requirement 5).

2. **Balance is a well-defined quantity.** The outstanding balance is decomposed
   as `balance = principal - paid`: principal is the total owed (grown when
   interest is posted), paid is the cumulative amount repaid
   (`invariant balance_definition`).

3. **A repayment reduces the balance and cannot exceed it.**
   `action post_repayment` requires `0 < amount <= balance` and increases `paid`
   by that amount, so the balance falls by the amount and can reach but never
   pass zero.

4. **Posting interest grows principal, hence the balance.**
   `action post_interest` requires `amount > 0` and increases both principal and
   the outstanding balance by that amount.

5. **Non-negativity is derived, not assumed.** The stated primitive assumptions
   are: principal is non-negative, cumulative payments are non-negative
   (`paid_non_negative`), and payments never exceed principal
   (`paid_within_principal`). From these plus the balance definition the checker
   derives `balance_non_negative`. The checker asked for exactly this: it warned
   that a bare `balance >= 0` "relies on an assumption not captured by the other
   invariants (typically a sign or ordering constraint on an input)"; the
   assumption is that repayments are non-negative and bounded by what is owed.

6. **Every commit performs an optimistic-concurrency version check. (via checker)**
   Both actions require `read_version(a) = version(a)` as a guard and bump the
   version on commit. This models compare-and-set: the write only lands if no
   other writer has changed the record since we read it. The store contract
   names this promise `commit_checks_version`; the brief never mentioned
   concurrency at all. Without this, two concurrent balance changes could each
   read the same balance and lose one update (a lost-update / write-skew bug),
   which is exactly what the read-modify-write shape in the brief invites.

7. **The operation must make progress, not just avoid harm.**
   `objective settles` requires each account's balance to reach zero within a
   bounded number of steps, with `balance(a)` as the decreasing measure. The
   checker flagged that a spec with invariants but no objective is met by code
   that does nothing; the objective rules that out and is dischargeable at design
   time from the measure.

## Obligations the checker surfaced that the brief did not

- **`commit_checks_version` (concurrency / lost-update protection).** The store
  requires that a commit checks the record version. The brief describes a plain
  read-compute-commit with no mention of concurrent writers, so this obligation
  would have been missed without the checker. Captured as the version guard on
  both actions.
- **`balance_non_negative` must be *entailed*, not merely asserted.** The
  checker refused to treat a standalone `balance >= 0` as satisfying the promise
  and demanded the underlying sign/ordering assumption be made explicit. This
  drove the principal/paid decomposition.
- **Vacuity (no objective).** The checker pointed out that invariants alone are
  met by a do-nothing implementation, prompting the settling objective.

## Decisions surfaced as underspecified (not guessed)

- **Signed delta vs typed operations.** The brief says "a change ... for example
  a repayment, or posting accrued interest". I modelled these as two distinct
  actions (repayment decreases, interest increases) rather than one signed
  `delta`, because a single signed amount hides which business event occurred and
  makes the `paid <= principal` bound harder to state. If the real store exposes
  a single signed mutation, this should be revisited.
- **What the version stamp actually is.** The contract requires a version check
  but does not (through the checker) reveal the version's type or how it is
  incremented. I modelled it as a `Nat` bumped by one per commit. If the store
  uses a timestamp, ETag or opaque token, the type and the "+1" postcondition
  need to change; only the *check-on-commit* obligation is certain.
- **Account existence / not-found and rejected-write behaviour.** The brief and
  the checker say nothing about what happens when the account is missing, or when
  the version check fails (retry, abort, surface an error). The spec models the
  successful commit path only; the failure/retry policy is undetermined.
- **The settling bound (`within 100`) and whether interest can outrun
  repayment.** The numeric bound is a placeholder; the real servicing schedule
  determines it. If interest accrual can exceed repayments indefinitely the
  balance need not settle, so the objective assumes a repayment regime that
  dominates accrual. This assumption is not given by the brief.
- **Money precision / rounding.** `Money` is treated as an exact quantity. Real
  loan servicing has rounding rules (e.g. last-instalment adjustment) that the
  brief does not specify.

## Note on the residual checker warnings

Both promises (`balance_non_negative`, `commit_checks_version`) remain WARNINGs
after iteration. This is a property of the checker, not of the spec: an empty
component produces the identical two warnings, and both promises are
arithmetic/quantified, i.e. outside the checker's static boolean fragment. The
checker therefore cannot *statically discharge* them; it delegates them to
runtime monitoring. Its value in this exercise was to *surface* both obligations
(and the vacuity gap), which the spec now addresses: non-negativity is internally
entailed, and the version check is present on every commit.
