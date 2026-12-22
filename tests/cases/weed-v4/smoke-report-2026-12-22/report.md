# Weed findings: spec/lending.allium against lending/

Baseline: `allium check spec/lending.allium` exits 4 (unsettled). Printed: `fine-is-policy  proved, assuming`; `desk.within-loan-limit  unknown within, vacuous: never triggered`; `audit.received-is-a-prefix-of-sent  proved, assuming, vacuous: never triggered`. The derived scope was 1 Member, 1 Book, numbers up to 1, runs up to 6 steps. The spec's header asks for `--size Book=4 --numbers 4 --steps 5`, but the file's own `@[check small := 6]` is what ran. The checker compares the spec only with itself; whether spec matches code is my reading.

### Fine amount is taken from the request, not fixed at the policy value
Spec: every `fine` sent to the audit log equals `DAMAGE-FINE` (4); guarantee `fine-is-policy` (spec/lending.allium:23-27), action `give-back-damaged` sends `fine(m, b, DAMAGE-FINE)` (spec/lending.allium:72).
Code: `POST /returns` passes `body.get("fine", DAMAGE_FINE)` into `give_back` (lending/app.py:23), which writes it as the fine amount unchanged (lending/desk.py:32). Any caller can record a fine of any size, including 0 or negative. The docstring ("the desk may enter the fine", desk.py:25) shows this is deliberate in the code, but it contradicts the absolute policy FP-1 (config.py:6-7).
Checker: scratch copy in /tmp with `give-back-damaged` taking a free `f : Natural` and sending `fine(m, b, f)`, nothing else changed. Printed: `fine-is-policy  fails  2 steps`; shortest counterexample `desk.borrow(m1, b1)` then `desk.give-back-damaged(m1, b1, 0)` giving `fine(m1, b1, 0)`. This is a search result in the derived scope. The baseline spec itself shows `proved, assuming`, which says nothing about the code.
Classification: code bug. The spec states the policy as absolute and the code breaks it. Fix: drop the `fine` parameter and always use `DAMAGE_FINE`. If the desk really may override, that is a policy change and the spec's claim would need the owner's decision.

### Loan limit allows one book too many
Spec: borrow only when `held(m) < MAX-LOANS` and refuse when `held(m) >= MAX-LOANS`, with MAX-LOANS = 3 (spec/lending.allium:13, 36, 39, 47).
Code: refuses only when `member.loans_held > MAX_LOANS` (lending/desk.py:12), so a member holding 3 books can borrow a 4th, and holds up to 4. `MAX_LOANS = 3` matches (lending/config.py:4).
Checker: scratch copy with the guards changed to `held(m) <= MAX-LOANS` and `held(m) > MAX-LOANS`, nothing else changed. At the default scope (1 Book) it printed `desk.within-loan-limit  unknown within, vacuous: never triggered`, the same as the baseline, because one book cannot reach the limit. Run again with `--size Member=1 --size Book=4 --numbers 4 --steps 8` it printed `desk.within-loan-limit  fails  4 steps`, with `fine-is-policy  proved, assuming` unchanged. The proof residue lists `desk.borrow / audit takes it(m, b)` among the actions it could not show preserve the claim. A shortest counterexample is in that run's output; I did not copy its steps here.
Classification: code bug (off-by-one; the policy comment CP-2 says "at most this many"). Fix: `>=`.

### Waivers are recorded in the audit log but the spec has no such event
Spec: `Audit` is `loan | returned | fine | refused | renewed` (spec/lending.allium:18-19); no action records a waiver.
Code: `waive` adds an `AuditEntry(kind="waiver")` for finance, reachable via `POST /waivers` (lending/desk.py:37-40, lending/app.py:28-33). It carries no amount and does not check that a fine exists. Finance "reverse" fines on these rows, so a waiver changes what reconciliation concludes about fines.
Checker: not run; the spec cannot express it. The three claims say nothing about waivers.
Classification: spec bug (omission). The spec's stated scope is the audit log finance reconciles, and this is a producer of it. Noted for the owner: whether waivers should be allowed to exceed or exist without fines is a policy question, and `fine-is-policy` currently has no counterpart for waivers.

### `renew` and the `renewed` event exist only in the spec
Spec: action `renew` sends `renewed(m, b)` when the member holds the book (spec/lending.allium:52-57), and `renewed` is in `Audit` (spec/lending.allium:19).
Code: no renew function, route or audit kind anywhere; `AuditEntry.kind` lists "loan", "return", "fine", "refused" (lending/models.py:25).
Checker: the ledger says `desk.renew / audit takes it(m, b)` occurs in every cell, but that is the spec's own model and does not show the code does it.
Classification: aspirational (or a spec bug if renewal was never planned). I found nothing in the code or README that says which.

### Spec event names differ from stored kinds
Spec: `returned` (spec/lending.allium:18). Code stores `"return"` (lending/desk.py:30, lending/models.py:25). Not a behavioural divergence if finance maps them, but the spec's `returned` and `refused`/`loan` naming is not the stored string for returns.
Checker: not run, not expressible.
Classification: intentional gap (naming detail the spec abstracts). Confirm finance's reconciliation does not match on the strings.

### Spec guard on return is stricter than the code in one case
Spec: `give-back` requires `holder(b) == some(m)` and `held(m) >= 1` (spec/lending.allium:60, 68).
Code: requires only `book.holder_id == member.id` (lending/desk.py:26); `loans_held` is not checked. The two agree as long as `loans_held` counts holdings, which the off-by-one above does not break. `loans_held` is a separate stored counter with no constraint tying it to the number of books with that holder.
Checker: not run.
Classification: intentional gap (the spec's `held >= 1` is implied by the invariant that held counts holdings). Worth an assertion if the counter can drift.

## Left out of the spec on purpose, matches code
Redis availability cache (lending/cache.py), email receipts (lending/mail.py), logging, and the reservations pilot (lending/reservations.py, `RESERVATIONS_ENABLED = False`, lending/config.py:11; `WaitlistEntry`, lending/models.py:31-36) are outside the spec as its header says. Nothing calls reservations. Not divergences.

## What to watch in production
From the ledger, each assumption a verdict rests on:
- The declared simplification that `audit` is an unbounded queue: a breach voids the proofs of `fine-is-policy` and `audit.received-is-a-prefix-of-sent`, and by footprint only could affect `desk.within-loan-limit`. In the code the audit log is a table, so watch for failed or lost `AuditEntry` writes (the commit is one `session_scope`, lending/db.py:11-15; a commit failure after the cache call leaves Redis ahead of the database).
- Alert on any `audit` row with `kind = 'fine'` and `amount != 4`.
- Alert on any member with `loans_held > 3`, and on any member whose `loans_held` differs from the count of books with that `holder_id`.
- Count `waiver` rows against `fine` rows per member and book.
- The code relies on things the spec does not state: `get_member`/`get_book` returning non-null (a missing id raises AttributeError in `borrow`, desk.py:12), concurrent requests not racing on `holder_id` and `loans_held` (no locking, so two simultaneous borrows of one book can both pass the check), and the cache and database staying in step.

## Open questions
- Is the request-supplied `fine` intentional for some desk workflow? If so FP-1 needs the owner's decision either way.
- Is renewal planned?
- Should the spec model waivers?
- `desk.within-loan-limit` is `unknown within, vacuous` even on the baseline: the default scope cannot exercise it, and two preservation obligations on the give-back actions are unproved. The spec should be checked at the scope its header records before relying on that claim.
