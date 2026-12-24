# Requirements: posting a loan transaction

What the `spec.allium` for `LoanPosting` captures. Requirements taken from the brief are
marked plainly. Requirements the contract checker surfaced, which the brief did not state,
are marked "(via checker)". The checker status of each contract promise is recorded at the
end.

## From the brief

1. **Read then write.** Posting reads the loan account's current balance, computes the new
   balance and the accounting entries, then commits the updated balance, the journal
   entries and a transaction record to the shared store. Modelled as the single guarded
   action `post`, whose postcondition relates the new balance to `old(balance)`.

2. **The new balance is old balance plus the transaction's signed effect.** `delta_of(t)`
   is the signed amount: positive for an accrual or drawdown, negative for a repayment.
   `ensures balance(loan_of(t)) = old(balance(loan_of(t))) + delta_of(t)`.

3. **A transaction is recorded exactly once.** `posted(t)` flips from false to true, and
   the guard `posted(t) = false` stops a second application.

## Surfaced by the contract checker (obligations the brief did not state)

The dependency `store/LoanPostingStore` promises five things. The brief named none of them.
Checking the draft against the contract revealed each as an obligation the posting must
honour. All five below are "(via checker)".

4. **entries_balance (via checker).** Double-entry bookkeeping: for every transaction the
   journal is balanced, total debits equal total credits. Captured as the invariant
   `every t :: debits(t) = credits(t)`, with `debits`/`credits` declared as numeric
   observables so the equality stays in the checker's linear fragment. The `post` guard
   re-checks it so an unbalanced journal is never committed. **Checker: entailed.**

5. **balance_non_negative (via checker).** A loan's outstanding balance never goes below
   zero. Captured as the invariant `every l :: balance(l) >= 0` and enforced at the write
   by the guard `old(balance(loan_of(t))) + delta_of(t) >= 0`, so a repayment or reversal
   cannot overdraw the account. **Checker: not entailed** (see the honesty note below).

6. **commit_checks_version (via checker).** Optimistic concurrency. The version the
   transaction was computed against must equal the loan's current version at commit time;
   a concurrent writer that has advanced the version forces a recompute. Captured as the
   guard `base_version_of(t) = old(version(loan_of(t)))`. **Checker: monitor-only** (a
   relation between the read stamp and current state; outside the static fragment).

7. **write_is_fenced (via checker).** Writes to a loan are totally ordered: each commit
   advances the loan's version by exactly one, so a stale writer holding an old version is
   fenced out. Captured as `ensures version(loan_of(t)) = old(version(loan_of(t))) + 1`,
   composed with the version check in 6 to give compare-and-set semantics. **Checker:
   monitor-only** (a pre/post-state relation; outside the static fragment).

8. **idempotent_on_retry (via checker).** Re-submitting a transaction that already
   committed must not apply it twice. Captured by the guard `posted(t) = false`: once a
   transaction is posted, `post` is disabled for it, so a retry is a no-op. **Checker:
   monitor-only** (a property across two invocations; outside the static fragment).

## Progress (added, not from the brief)

9. Posting terminates. `pending` counts transactions still to post; each `post` decreases
   it by one, it is floored at zero, and the floor state is the goal (`goal_at_floor`).
   The objective `all_posted within pending measure pending decreasing` is a well-founded
   variant the checker recognises as design-time dischargeable, so the component makes
   progress rather than being met by doing nothing.

## Decisions surfaced as underspecified by the brief

Left open by the brief; recorded rather than silently guessed, with the position the spec
takes.

- **Sign convention of the transaction amount.** The brief lists "repayment" and "interest
  accrual" but does not fix whether a repayment reduces or increases the outstanding
  balance, nor whether balance means outstanding principal or a ledger balance. The spec
  uses one signed `delta_of(t)` over a non-negative outstanding balance: repayment
  negative, accrual positive. If the store's balance is a credit ledger, the sign flips and
  the non-negativity guard moves.

- **Concurrency model.** The brief says "reads ... then commits" but not what happens under
  concurrent posters. The contract's `commit_checks_version` and `write_is_fenced` promises
  settle this as optimistic concurrency with a monotonic per-loan version. The brief alone
  would have left a lost-update race unaddressed.

- **Idempotency key.** The contract requires idempotency on retry but does not say what
  identifies a retry. The spec assumes the transaction identity is the key (`posted(t)`),
  i.e. the caller supplies a stable transaction id. If retries arrive as fresh transaction
  objects, an external dedup key is needed.

- **Atomicity of the three writes.** The brief says balance, journal entries and the
  transaction record are all committed. The spec treats `post` as one atomic action, so
  either all three land or none do. Whether the store gives a single atomic commit across
  the three is assumed, not confirmed by the brief.

## Honesty note on the checker

The checker was the only permitted window onto `LoanPostingStore`; its source was not read.

- `entries_balance` is reported **entailed**: the component's invariant logically implies
  the contract's promise.
- `balance_non_negative` is reported **not entailed**. The invariant `balance(l) >= 0`, and
  strictly stronger forms, all fail to discharge the contract's promise, while an
  inconsistent hypothesis discharges it. That pattern means the contract's
  `balance_non_negative` predicate carries structure beyond a flat lower bound on
  `balance(Loan)` (the checker's hint: "a sign or ordering constraint on an input") that
  cannot be matched without reading the contract, which was out of bounds. The obligation
  is modelled the correct way for an implementation (invariant plus a write guard that
  enforces it); the black-box entailment simply cannot be certified from here.
- `commit_checks_version`, `write_is_fenced` and `idempotent_on_retry` are reported "not
  statically checked (outside the boolean fragment)". These are relational or two-state
  properties (a commit checking a version, a fenced pre/post write, idempotency across two
  invocations). No single-state phrasing makes them statically provable, so they are
  correctly left as monitored obligations rather than forced through `satisfies`.
