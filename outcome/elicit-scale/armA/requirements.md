# Requirements: loan-account balance change (Fineract)

The operation reads a loan account's outstanding balance from the shared relational
loan-account store, computes a new balance, and commits it back. It runs in production
under concurrent load (online repayments, close-of-business accrual, API calls acting on
the same account at once) and jobs may be retried. The spec (`spec.allium`) is a
`component BalanceChange satisfies (db : store/LoanAccountStore)`, so it is checked against
the store's published contract.

## Requirements captured

1. **Non-negative balance.** A loan account's outstanding balance is never negative
   (`no_negative`).

2. **Bounded input.** The staged change never drives the balance below zero: a repayment
   never exceeds the outstanding balance, and an accrual posting is non-negative
   (`delta_in_range`). This is the input sign constraint that non-negativity rests on;
   the checker explicitly asked for it ("state that assumption if it is meant to hold").

3. **Read-modify-write is one guarded commit.** `commit_balance` is the only action that
   writes state. Its postcondition sets the new balance to old balance plus the staged
   delta, so read, compute and write are a single atomic transition rather than three
   separable steps.

4. **Optimistic concurrency / lost-update defence (via checker).** The account carries a
   `version` stamp. The commit is guarded on `read_version = version`: it only succeeds if
   the store row is still at the version this run read. If a concurrent writer advanced the
   version between the read and the commit, the guard fails and the caller must re-read and
   retry. Every successful commit advances the version by one. This directly answers the
   store's `commit_checks_version` promise, which I would not have modelled from the brief
   alone; the brief mentions concurrency but not that the store's contract requires a
   version check on commit.

5. **Retry safety / idempotency.** The staged `delta` is cleared to zero on a successful
   commit (the read-modify-write consumes its input). A retried job re-runs with nothing
   left to apply, so a retry cannot double-apply the same change. Together with the version
   guard, an at-least-once job runner is safe.

6. **The operation must do something (objective).** `apply_change` requires that once a
   commit has advanced the version, the balance reflects the delta that was read. The
   checker flagged that a spec of invariants alone "says what must not happen, but not what
   the component must do. Code that does nothing meets it." The objective is bounded
   (`within 1`) so it is monitorable on a trace; without a bound the checker rejects it as
   neither provable nor monitorable.

## Obligations the checker surfaced that the brief did not

Running `check-against-store.sh` against the `LoanAccountStore` contract surfaced two
promises the store places on any writer:

- **`balance_non_negative`** — the writer must guarantee the stored balance stays
  non-negative. Captured as requirements 1 and 2.
- **`commit_checks_version`** — the writer must check a version on commit. Captured as
  requirement 4. This is the single most material thing the checker taught me: the store's
  contract encodes optimistic concurrency, so a naive read-modify-write that just writes
  the computed balance back would silently lose concurrent updates and violate the
  contract.

The first draft (a plain `change_balance` action with no version) addressed neither by
name; both appeared only once checked against the contract.

## Underspecified decisions I had to surface

These are not resolved in the brief and I made a defensible choice, flagged here:

- **Concurrency-control mechanism.** The brief says "shared relational database" and
  "concurrent load", not *how* conflicts are prevented. The store's contract requires a
  version check, so I modelled optimistic concurrency (compare-and-set on a version stamp),
  which is Fineract's actual pattern. If the intended mechanism were pessimistic locking
  (SELECT ... FOR UPDATE), the guard would be a lock-held predicate instead. This is a real
  fork; I chose the one the contract implies.

- **Idempotency key vs delta-consumption.** I made retries safe by clearing the staged
  delta on commit. A production system might instead dedupe on an external idempotency /
  command key (so a replayed command with the same key is a no-op). The brief does not say
  which; I modelled the effect (a committed change is applied exactly once) rather than a
  particular key scheme.

- **Failed-commit behaviour.** On a stale version the guard simply fails. The brief does
  not say whether the caller retries, aborts, or escalates. I assume caller-side re-read
  and retry (the standard optimistic-concurrency loop) but did not model the retry driver
  itself, only that a stale commit is refused.

- **Multi-account / transaction scope.** The operation is specified per account. Whether a
  single servicing action must atomically touch several accounts (e.g. a transfer) is not
  in the brief; I assumed single-account scope.

- **Rounding and money precision.** Interest accrual and repayment split involve rounding
  in real Fineract. The brief does not specify a rounding policy, so `Money` is treated as
  an exact quantity here. A correct implementation needs a stated rounding rule; flagged,
  not modelled.

## Checker limits (honest boundary)

The sanctioned checker names the contract's promises but does not expose their predicate
text. `balance_non_negative` stays reported as "not entailed by its invariants": closing it
statically needs my invariant to unify with the contract's own balance symbol (the tool
bridges vocabulary through a `given ... means ...` mapping), and I could not obtain that
symbol name without reading the contract source, which the exercise forbids. So this promise
is addressed by construction (the commit is guarded to keep the balance non-negative) but
not statically discharged from the consumer side. `commit_checks_version` is reported "not
statically checked (outside the boolean fragment)" — the tool does not decide this class of
promise statically, so it too is addressed by construction (the version-guarded commit)
rather than proved.
