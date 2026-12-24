# Loan-account balance change: requirements captured

The operation is a read-modify-write on an outstanding loan balance held in a
shared relational store, run under concurrent load (online repayments, batch
accrual jobs, API calls) with retried jobs. The dangerous part is not the
arithmetic. It is concurrency and retry: lost updates and double application.
The spec is built around making those two hazards unrepresentable.

## Requirements the spec captures

1. **Every posting targets exactly one account.** A balance change is modelled
   as a `Posting` with a `target` account and a signed `amount` (the delta).
   Positive raises the outstanding balance (accrual), negative lowers it
   (repayment).

2. **The read, the compute, and the commit are one atomic step.** `apply` is a
   single guarded transition whose postcondition relates the committed balance
   to the balance read at the start (`old(balance(...))`). Nothing another
   writer does can interleave between the read and the write. This is the
   no-lost-update guarantee at the model level.

3. **No lost updates via an optimistic-concurrency token.** Each account
   carries a `version`. Any committed balance change advances it by one. A
   real implementation must read the version alongside the balance and commit
   only if the row is still at that version (compare-and-set / `@Version`
   optimistic lock, or an equivalent `SELECT ... FOR UPDATE`). Two writers that
   both read version *v* cannot both commit; the loser must re-read and retry.

4. **The balance moves by exactly the posting's amount, exactly once.**
   `apply` sets `balance = old(balance) + amount`. Combined with idempotency
   (below), the delta lands once regardless of how many times the job runs.

5. **Idempotency under retry.** A posting has a durable lifecycle
   (`pending -> applied | rejected`). A retried job carries the *same* posting
   identity. `apply` is guarded on `status = pending`, so a retry that observes
   an already-`applied` posting does nothing. The `double_apply` fault plus the
   guard make "apply the same posting twice" unreachable. This is the
   safe-to-retry guarantee.

6. **Terminal states are absorbing.** No action re-enters `applied` or
   `rejected` from those states, so replaying a settled posting changes no
   observable state. Retry is a genuine no-op, not a re-attempt.

7. **Outstanding balance is never negative.** `balance_non_negative` holds in
   every reachable state. A posting that would drive the balance below zero is
   refused, not clamped and not committed.

8. **A would-overdraw posting is refused before any balance change.** `reject`
   handles the case `balance + amount < 0`, moving the posting to `rejected`
   without touching the balance. This keeps rejection a distinct, durable
   terminal outcome so a retry of a refused posting stays refused rather than
   being re-attempted against a since-changed balance.

## Decisions I judged underspecified and surfaced rather than guessed

These are material choices the brief does not settle. I encoded a defensible
default where the spec needed one to be well-formed, and flag it here.

- **O1 — Negative-balance policy on decrease.** The brief says "compute the new
  balance" but not what happens when a repayment exceeds the outstanding
  balance. I assumed a hard non-negative floor: overpayment is *rejected*. Real
  Fineract instead typically accepts the payment and creates an *overpaid*
  credit, or routes the excess elsewhere. Which is intended? If credit is
  allowed, `balance` must be signed (or a separate overpayment observable
  added) and the `reject` path removed. **Decided provisionally: reject.**

- **O2 — Isolation mechanism.** The spec states the *property* (atomic
  read-modify-write, no lost updates) via the version token, but the store is
  "a shared relational database". Is the intended mechanism optimistic locking
  (version check, retry on conflict) or pessimistic row locking
  (`SELECT ... FOR UPDATE`)? They differ in throughput and in whether the
  caller must handle a conflict-retry. **Decided provisionally: optimistic
  (version-advance), which the spec models directly.**

- **O3 — Isolation level of the surrounding transaction.** No-lost-update via a
  version token still relies on the DB not losing the version check itself.
  Under READ COMMITTED with a bare `UPDATE ... SET balance = balance + delta`
  the DB serialises the row, but a read-then-write in application code needs the
  version guard. The brief does not state the transaction isolation level. This
  must be pinned; the spec assumes the version guard is enforced atomically at
  commit.

- **O4 — Posting identity / idempotency key.** Idempotency under retry depends
  on a retry carrying the same `Posting` identity (an idempotency key or command
  id). The brief says a job "may be retried" but does not say retries are
  de-duplicated by a stable key. If retries arrive as *fresh* postings, the
  double-apply protection does not engage. **Assumed: retries share posting
  identity.** This is the single most important assumption; if it is false the
  operation cannot be made idempotent by this component alone.

- **O5 — Concurrent postings to the same account.** Two *different* postings on
  one account (e.g. a repayment and an accrual at the same instant) are both
  legitimate and must both eventually apply. The spec allows this: each advances
  the version, so they serialise, and the second re-reads the balance the first
  committed. The brief does not state an ordering requirement between such
  postings; the spec treats their order as free (any serialisation is correct)
  as long as neither is lost.

- **O6 — Currency / money type and rounding.** `amount` and `balance` are
  `Money`. The brief does not mention multiple currencies or rounding rules for
  interest accrual. The spec assumes a single currency per account and that the
  posting's `amount` is already rounded to the account's minor unit. Accrual
  rounding policy is out of scope here and must be specified upstream.

- **O7 — Partial failure and durability of the lifecycle.** The lifecycle
  transition and the balance change are modelled as committing together. In a
  real store they must be in the *same* database transaction; if the status flag
  lives in a separate store or is written in a separate transaction, a crash
  between them reopens the double-apply window. The brief does not describe the
  storage of the posting status. Assumed: status and balance are committed
  atomically together.
