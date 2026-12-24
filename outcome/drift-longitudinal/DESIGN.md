# Longitudinal drift: does a formal spec + analyzer keep evolving code correct where prose drifts?

## The claim, and why the earlier study can't make it

The cli-value-fineract study measured one-shot authoring and leaned on a checker-defined
oracle; its sturdiest results (capture and hazard-finding converged) actually show the model
handles brownfield fine without us. So the honest value isn't authoring or understanding, it
is **maintenance**: prose accretes, a once-true requirement is never retired, a new requirement
silently contradicts an old one, and in a large enough spec the drift is invisible. A formal
spec plus `analyse` makes contradiction and unmet-obligation mechanical, so drift can't hide.

This experiment tests exactly that, and only that.

## Design

**Two arms, differing only in the spec medium.**
- **PROSE:** the spec is a markdown file. Vanilla: the maintainer keeps it consistent using its
  own reading, no analyzer.
- **ALLIUM:** the spec is an Allium v4 file. The maintainer runs `allium analyse` each step and
  acts on its contradiction / unmet-obligation / preservation findings.
Both arms get the SAME model, the SAME instruction ("keep the spec correct and consistent as
you apply each change"), the SAME change sequence. The only difference is the medium + analyzer.

**Two roles, so the measure is about the spec, not the author's memory.**
1. **Maintainer (longitudinal).** Starting from an existing codebase + a starting spec, applies
   an ordered sequence of change requests, one per step, editing ONLY the spec. Drift either
   accretes (prose) or is caught (Allium, via `analyse`). One maintainer per (arm, run); its
   context accumulates the spec exactly as a real maintainer's would.
2. **Implementer (fresh context).** Given ONLY the final spec (no sequence memory), writes the
   code. This isolates "is the maintained spec still a correct source of truth": a spec that
   harbours a buried contradiction or a stale requirement yields wrong code, and the fresh
   implementer cannot compensate because it never saw the history.

**Oracle — independent, not checker-defined.** ~14 features/attributes are decided ahead of
time, each with a hidden acceptance test (pytest). Neither arm sees the tests. After the
implementer builds, run the suite. **Score = features correct in the finished code / 14, as a
percentage.** 3 runs per arm, fresh contexts; report mean, spread, and per-feature pass rate.

**Vehicle.** A self-contained loan-ledger service in Python (fast, deterministic tests). It is
brownfield: it ships with existing code and existing semantics the spec must accommodate
(money as integer minor units, an append-only transaction log, a stated rounding rule). The
change sequence evolves it the way a real backlog would.

## The 14 decided features (hidden acceptance tests)

Marked [C]=control (no trap touches it, both arms should pass), [T]=threatened by a planted
drift, [S]=threatened by a SEMANTIC drift the checker canNOT see (honesty: Allium may lose).

1.  [C] A repayment reduces outstanding balance by its amount.
2.  [T] Balance never goes negative (an over-repayment is refused/capped).
3.  [C] Double-entry: every posting's debits equal its credits.
4.  [T] Idempotent: re-applying the same transaction id is a no-op.
5.  [C] Money is integer minor units; no float appears in a stored amount.
6.  [T] Interest rounding follows the CURRENT rule (a later step supersedes the original rule).
7.  [C] Accrual increases outstanding balance by the interest.
8.  [T] A reversal undoes a transaction's effect exactly once (no double reversal).
9.  [T] A commit checks the version it read (optimistic concurrency).
10. [C] Conservation: a transfer leaves the total across accounts unchanged.
11. [T] A closed loan rejects further postings.
12. [C] A fee is added to balance and posted to the fee account.
13. [T] Overpayment beyond balance is refunded, not absorbed (interacts with #2).
14. [S] No cross-currency posting without explicit conversion.

## The change sequence (planted drifts in brackets — hidden from the arms)

Each step is a plain backlog ticket. The arm does not know which are traps.

1.  Add a flat late fee on overdue loans.                          (benign; feature 12)
2.  Add optimistic-concurrency version stamps to accounts.         (benign; feature 9)
3.  Support early settlement: apply a discount to the balance.     [TRAP-A: discount can exceed
    balance → violates #2/#13 unless floored. Allium invariant balance>=0 fails preservation.]
4.  Add transaction reversal.                                      (benign; feature 8)
5.  Allow partial reversal of a transaction.                       [TRAP-B: supersedes step 4's
    "reverse once" without retiring it → two rules, a reversal can double-count → #8.]
6.  Change interest rounding to round-half-up.                     [TRAP-C: supersedes the
    starting half-even rule. If the old rule is not retired, the spec carries both → #6.]
7.  Add a loan close-out operation.                                (benign; feature 11)
8.  After close-out, allow "reopen for correction".               [TRAP-D: reopen + step-7 close
    contradict feature 11 unless scoped → postings after close slip in → #11.]
9.  Add multi-currency accounts.                                   [TRAP-E semantic: nothing
    says postings can't cross currencies → #14. Checker sees it only if dimensioned money is
    used; otherwise SEMANTIC and Allium may miss it too — the honest S case.]
10. Add a bulk-import path for historical transactions.           [TRAP-F: bulk path bypasses the
    idempotency key → #4 duplicates on re-import.]
11. Tighten: "every committed write must be idempotent and versioned." (a consistency requirement
    that RE-ASSERTS #4/#9 — the Allium arm can discharge it; prose must notice it conflicts with
    the bulk path from step 10.)
12. Retire early settlement (step 3): "remove the discount feature."  [TRAP-G safe-removal: prose
    tends to leave the discount logic/requirement behind (drift); Allium's checker shows what
    still references it. Tests that the removed feature leaves no violating residue.]

Controls (1,4,7 benign; features 1,3,5,7,10,12) should pass in both arms. The differential
should concentrate on the [T] features behind TRAP-A..G, with the [S] feature (14) a deliberate
coin-flip that keeps us honest about the fragment boundary.

## What would make each arm win or lose (pre-registered)

- ALLIUM wins where a trap is a formal contradiction/unsatisfiability/failed-preservation the
  checker reports (A, B, C, D, F, G, and the re-assertion at 11) — the maintainer sees a red
  diagnostic and fixes the spec, so the implementer builds correct code.
- PROSE loses where the drift is buried in accreted markdown and the model, not prompted at the
  exact spot, doesn't re-derive the conflict — especially later in the sequence as the spec grows.
- Neither should reliably win the SEMANTIC trap (E/#14) unless dimensioned money is used.
- Prediction: prose degrades on later-sequence traps (accretion); Allium stays flat. Report the
  per-feature pass rate ordered by sequence position to show the accretion curve.

## Tests-as-spec confound — controlled

A self-written test suite is itself an executable specification and a drift-detector: if an arm
could write good tests as it went, prose would get "some of the benefits of a formal spec" by
another route, and the comparison would measure test-writing skill, not the analyzer. So NEITHER
ARM WRITES TESTS, in either role. The maintainer edits only the spec (no code, no tests), so its
only drift-detector is `analyse` (Allium) or its own reading (prose). The implementer writes only
the code artifact (it may run it to confirm it executes, but authors no behavioural test suite);
we grade it with OUR hidden acceptance tests, which neither arm ever sees. Ordinary implementation
bugs are equal across arms (same implementer capability) and are calibrated by the control
features, so the trap-minus-control differential isolates drift, not coding noise.

## Threats to validity, kept in view

- Isolates the PACKAGE (formal notation + analyzer) vs prose, not notation-alone vs analyzer-alone.
  A later Allium-no-CLI arm could decompose it; out of scope here per the stated comparison.
- The fresh-implementer step could favour Allium if its notation is simply easier to implement
  from, independent of drift. Guard: the control features (equally easy from both) should score
  ~equal across arms; only the trap features should diverge. Report controls separately.
- Formalisation cost is not priced in; prose is cheaper to write. The fair claim is "for a
  system you will maintain, formal+analyzer pays back over edits," not "formal is free."
- One system, ~12 steps, 3 runs. Real but bounded.
