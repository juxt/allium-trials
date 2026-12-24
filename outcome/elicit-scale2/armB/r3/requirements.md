# Loan-transaction posting: requirements captured

This records every requirement and decision the spec encodes, then, separately,
the decisions the brief leaves open that I surfaced rather than guessed.

## Requirements the spec captures

### The operation
- Posting one loan transaction is a single action, `post`. It reads the
  account balance, computes the signed movement for the transaction, and in one
  state change commits: the new balance, the transaction record, and the
  transaction's journal (accounting) lines. The three writes are one atomic
  transition. In a shared store this is the central guarantee: no observer sees
  the balance updated without the matching journal and transaction record, or
  vice versa.

### State model
- An account has a balance (`Money`), a fixed denomination currency, and an
  open/closed flag.
- A committed transaction records: its account, kind, the signed amount applied
  to the balance, the balance snapshot after posting, its committed flag, and
  the caller-supplied idempotency key.
- A journal entry records: its owning transaction, its side (debit or credit),
  its amount, and a committed flag.
- Transaction kind is a closed set of the two examples the brief names,
  `Repayment` and `Accrual`.

### Guarantees (invariants — hold in every reachable state)
- **No negative balance.** A loan balance is never below zero.
- **Balanced journal (double-entry).** Every committed transaction's debit
  total equals its credit total.
- **Idempotency.** No two distinct committed transactions share an
  idempotency key; a replayed key cannot create a second record.
- **Snapshot consistency.** A committed transaction's recorded after-balance
  equals the account balance it produced.
- **No orphan journal lines.** A committed journal line always belongs to a
  committed transaction.
- **Single currency.** A committed transaction's amount is denominated in the
  account's currency.

### Preconditions on posting (the action guard)
- The account must be open.
- The posted magnitude must be non-negative.
- The magnitude's currency must match the account currency.
- The transaction record must not already be committed (no double-commit /
  replay of the same record).
- The resulting balance must be non-negative (rejects overpayment).
- The idempotency key must not already be held by a committed transaction.

### Postconditions on posting (the action ensures)
- Balance becomes old balance plus the signed movement.
- The transaction is marked committed with its account, kind, signed amount,
  key, and after-balance snapshot set.
- The transaction's debits equal its credits.
- Every observable not named is unchanged (Allium frame rule), so other
  accounts and other transactions are untouched.

### Faults
- `post_to_closed` — posting to a closed/absent account.
- `overpayment` — a movement that would drive the balance below zero.
- Both are declared `prevent`, i.e. must never occur in a correct run; the
  action guard is what discharges them.

## Decisions I surfaced rather than guessed (UNDERSPECIFIED)

1. **Sign conventions and the interest formula.** The brief gives repayment and
   accrual only as examples and fixes neither the sign of each on the balance
   nor how an accrual amount is computed (rate, day-count, compounding). I left
   the signed movement as an opaque `given movement(TxnKind, Money)` and the
   posted magnitude as an input, so the spec constrains *that a movement is
   applied consistently* without inventing the arithmetic. A real spec needs the
   accrual formula and the direction of each kind pinned down.

2. **Concurrency / isolation mechanism.** "Shared store" implies concurrent
   posters. The spec states atomicity of the combined write and requires the
   read-modify-write to be consistent (the guard reads `balance(a)` and the
   ensures updates it), but it does not name the mechanism — optimistic version
   check, row lock, serialisable isolation, or a per-account single-writer.
   Whether concurrent posts to the *same* account may interleave, and how a lost
   update is prevented, must be decided.

3. **Idempotency-key scope and outcome on replay.** I assumed keys are globally
   unique across committed transactions and that a duplicate key is *rejected*
   by the guard. The brief does not say whether replay should instead return the
   original transaction's result (the usual idempotent-POST behaviour), nor
   whether keys are scoped per account or per kind. This changes the contract
   from "reject" to "return prior result".

4. **Chart of accounts / which ledgers the journal touches.** Double-entry is
   enforced (debits = credits) but *which* accounts the debit and credit land on
   (loan principal, interest income, cash/clearing) is not modelled. The brief
   says "accounting journal entries" without the account mapping. Number of lines
   per transaction is left open (only their balance is constrained).

5. **Rounding and precision.** `Money` is treated as exact. Interest accrual
   typically needs a rounding policy and a residual/remainder rule; the brief
   gives none, so the spec asserts no rounding behaviour.

6. **Overpayment policy.** I chose to *forbid* driving the balance negative
   (repayment cannot overpay into credit). A servicing system might instead
   allow overpayment and carry a credit balance, or split the excess to a
   suspense account. This is a genuine policy fork; I picked the conservative
   reading and flagged it.

7. **Balance floor semantics.** Related to (6): `no_negative_balance` assumes the
   outstanding balance is the modelled quantity and cannot go below zero. If the
   system models signed ledger balances (where credit is negative), this
   invariant is wrong. The brief's "balance" is ambiguous between "amount owed"
   and "signed ledger position".

8. **Ordering / effective date.** A close-of-business accrual implies dated,
   ordered posting. The spec does not model posting time, value date, or an
   append-only ordering of transactions per account. If order matters for
   correctness (it usually does for interest), that needs an explicit sequence.

9. **Failure / rollback surface.** The spec models only the success transition.
   What is observable on a rejected post (nothing committed, error surfaced) is
   assumed to be "no state change", but the store's partial-failure behaviour
   between the three writes is out of scope here and depends on decision (2).
