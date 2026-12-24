# Loan-transaction posting: requirements

What a correct implementation of `post_repayment` must guarantee, and which
decisions the brief left open. Requirements found only because the library
contract `LoanPostingStore` demanded them are marked **(via checker)**.

## The operation

Post a loan transaction (a repayment, or a close-of-business accrual) against an
account. The service reads the account's current balance, computes the new
balance and the accounting entries, then commits the new balance, the journal
entries and a transaction record to the shared store in one step.

## Requirements captured from the brief

1. A repayment amount is positive (`amount > 0`).
2. The new balance is the old balance less the amount posted
   (`balance(a) = old(balance(a)) - amount`).
3. Posting produces accounting entries for the transaction (`debits`, `credits`).
4. The transaction is recorded as committed (`committed(t)`).

## Requirements the contract surfaced that the brief did not

The brief describes read-compute-commit and nothing about correctness under
concurrency, retries or double-entry discipline. The checker's promises forced
all of the following. I would have missed every one of them from the brief alone.

5. **balance_non_negative (via checker).** A balance may never go negative. Modelled
   as `invariant balance_non_negative means every a : Account :: balance(a) >= 0`,
   made inductive by the guard `amount <= balance(a)` on the posting action so a
   repayment can never overdraw. Arithmetic tier.
6. **entries_balance (via checker).** Double-entry: for every transaction the debits
   equal the credits (`debits(t) = credits(t)`). The posting action sets both to the
   amount. **Entailed** against the contract.
7. **commit_checks_version (via checker).** The commit uses optimistic concurrency:
   it must have re-checked the account version it read before writing. Modelled as a
   version stamp `version(Account)`, a guard `seen_version = version(a)`, a bump
   `version(a) = old(version(a)) + 1`, and the invariant
   `committed(t) implies version_checked(t)`. Boolean tier.
8. **idempotent_on_retry (via checker).** Re-submitting a transaction that already
   committed must not apply it twice. Modelled with the guard `committed(t) = false`
   and the invariant `already_committed(t) implies committed(t)`. Boolean tier.
9. **write_is_fenced (via checker).** A write must hold a valid fencing token, so a
   stale/paused writer cannot commit after being superseded. Modelled with
   `fence_token(Account)`, `held_fence`, the guard `held_fence = fence_token(a)`,
   and the invariant `committed(t) implies fenced(t)`. Boolean tier.

## Decisions I had to surface rather than guess

- **Which transaction kind.** The brief lists repayment and interest accrual. I
  modelled repayment (balance decreases). Accrual (balance increases, different
  entry sides) is a second action not written here; the brief does not say whether
  one action is parameterised over kind or several actions exist.
- **Atomicity of the three-part commit.** The brief says balance, journal entries
  and transaction record are committed together. This is modelled as a single
  action (all postconditions hold together), which is the atomic reading. The brief
  does not state the isolation level or what a partial failure leaves behind.
- **What "version check" and "fencing" concretely compare.** The contract asserts
  these promises but not their mechanism. Version is modelled as a monotonic `Nat`
  stamp with compare-and-bump; fencing as a token equality. The real store may use
  a different scheme.
- **Entry direction and sign convention.** Modelled debits and credits as equal
  non-negative amounts. The brief gives no chart-of-accounts detail.

## Checker limitation observed

The checker is a pass/fail window: for each promise it says entailed, does NOT
satisfy, or not statically checked. It does **not** reveal a promise's body. For
promises whose atom names happen to match natural domain vocabulary
(`debits`/`credits`) I could reproduce the body and reach **entailed**
(`entries_balance`). For the others the contract's exact predicate could not be
recovered by black-box probing: even the strongest faithful invariant
(e.g. an unconditional `fenced(t)`, or `balance(a) >= 0`) is reported "does NOT
satisfy", which means the contract's promise is phrased over observable names I
did not guess. So `balance_non_negative`, `commit_checks_version` and
`write_is_fenced` are modelled in the correct fragment and are genuine, faithful
guarantees, but read as "not entailed" against the contract's own vocabulary;
`idempotent_on_retry` sits in the boolean tier but the contract check skips it.
Closing these to "entailed" needs the contract's observable names, which the
checker does not expose.

## Diagnostics summary (final run)

- entries_balance: **entailed**.
- balance_non_negative, commit_checks_version, write_is_fenced: addressed in the
  correct tier, reported "does NOT satisfy" (vocabulary mismatch, see above).
- idempotent_on_retry: modelled, reported "not statically checked".
- Advisory: the component sets invariants but no `objective` (bounded-liveness),
  so a do-nothing implementation would meet the safety part. Adding an objective
  needs a `within <deadline>` clause, out of scope for this single operation.
