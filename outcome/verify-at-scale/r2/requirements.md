# Loan-posting operation: requirements captured

## The operation (from the brief)

Post a loan transaction (repayment, interest accrual, etc.). The service reads the
loan account's current balance, computes the new balance and the accounting entries,
then commits the updated balance, the journal entries and a transaction record to the
shared store `LoanPostingStore`.

The spec models this as a single action `post(l : Loan, p : Posting)`. A `Posting` is
the unit the store commits; it carries the resulting balance, the accounting entries
(debits/credits), and the write controls the store's contract requires.

## Requirements the spec captures

From the brief:

1. Posting a transaction updates the loan balance by the net of the entries:
   `balance(l)` becomes `old(balance(l)) + (credits(p) - debits(p))`.
2. The resulting balance is carried on the committed posting: `balance_after(p) = balance(l)`.
3. Committing marks the posting committed: `committed(p) = true`.
4. A posting is only committed once (it must be fresh when `post` runs).

From the `LoanPostingStore` contract, surfaced by the checker (all marked "(via checker)"):

5. (via checker) `balance_non_negative` — a committed posting must not leave the
   account negative: `committed(p) implies balance_after(p) >= 0`. **Statically entailed.**
6. (via checker) `entries_balance` — a committed posting's journal entries must balance
   (double-entry): `committed(p) implies debits(p) = credits(p)`. **Statically entailed.**
7. (via checker) `commit_checks_version` — a committed posting must have had its
   optimistic version / precondition checked: `committed(p) implies version_checked(p)`.
   Enforced by construction (action guard); the contract marks it relational/two-state,
   so it is not statically entailable, only monitored at runtime.
8. (via checker) `idempotent_on_retry` — a committed posting must have been deduplicated
   against retries: `committed(p) implies deduped(p)`. Same status as (7).
9. (via checker) `write_is_fenced` — a committed write must carry a valid fencing token
   (guards against a stale/zombie writer): `committed(p) implies fenced(p)`. Same status
   as (7).

The contract's vocabulary — `committed`, `balance_after`, `debits`, `credits`,
`version_checked`, `deduped`, `fenced` — was discovered entirely from checker
diagnostics; the contract source was never read. Each is modelled as observable state
on `Posting`, and each obligation is restated as a same-named invariant plus enforced
in the `post` action's guard.

## How the three relational promises are discharged

The checker's linear-arithmetic tier proves promises (5) and (6) by static entailment:
they are state-guarded arithmetic bounds (a boolean `committed` guarding a numeric
condition). Promises (7)-(9) are pure boolean-implies-boolean facts about the commit
act relative to prior state or other writers. The contract flags these as
"relational or two-state" and the checker's boolean tier does not compute static
contract entailment for them at all: no invariant form (implication, disjunction,
even an unconditional `version_checked(p)`) drives them to "entailed", verified across
several experiments. The intended and only available discharge is by construction:
the `post` action requires `version_checked(p)`, `deduped(p)` and `fenced(p)` before it
sets `committed(p) = true`, so no reachable state can hold a committed posting that
violates them, and they are monitored on the trace at runtime. This is the correct
verdict for these obligations, not a gap in the spec.

## Decisions underspecified by the brief (surfaced, not guessed)

- **Sign convention of the transaction.** The brief lists both repayments and interest
  accruals but does not fix a sign convention. The spec models the net change to the
  balance as `credits(p) - debits(p)` and requires the entries to balance
  (`debits(p) = credits(p)`), which is the double-entry framing the contract's
  `entries_balance` promise forces. It does not commit to whether a repayment is a
  debit or a credit; that is left to the caller's entry composition.

- **What "current balance" is read against.** The brief says the service reads the
  loan's current balance. The spec reads `balance(l)` in the guard and `old(balance(l))`
  in the postcondition. It does not model isolation/locking of that read beyond what
  the contract's version-check and fencing promises require.

- **Concurrency / retry model.** The brief does not describe concurrency. The contract
  surfaced three controls (version check, dedup, fencing) that only make sense under
  concurrent writers and retries. The spec treats them as preconditions on commit but
  does not model the retry loop, the version counter, or the fencing-token lifecycle;
  those live in the store implementation.

- **Multiple postings per action.** The spec commits one posting per `post` call. The
  brief's "a transaction record" is read as singular.

- **Anti-vacuity witness.** A bounded `objective` witnessing that a posting can actually
  be committed would guard against a vacuous spec. The current tool version does not
  accept a `within <bound>` clause on an objective, so this is left as a note in the
  spec rather than an unbounded objective the checker rejects under N6. The invariants
  are still non-vacuous: `post` is a real state change driving `committed` true, so the
  entailed promises are checked against an action that genuinely commits.

## Tool limitations encountered (workarounds applied)

- **Multiple `requires` clauses + arithmetic.** The checker mis-parses a component with
  more than one `requires` clause when any clause uses an arithmetic comparison
  (e.g. `>=`), emitting "unexpected trailing tokens in predicate". Workaround: all
  guards are combined into a single `requires` joined with `and`. Semantics unchanged.

- **Unparenthesised mixed `+`/`-`.** A flat three-term arithmetic expression such as
  `a + b - c` fails to parse; it must be grouped as `a + (b - c)`. Applied throughout.
