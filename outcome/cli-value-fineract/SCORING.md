# Results: does the CLI improve Allium requirements gathering at scale? (no hiding)

2026-09-20. Real Fineract, four dependency contracts, both arms full access, the only
difference being whether `allium analyse` is runnable. 3 runs per arm, fresh context.
Verdicts below were re-run by hand on each final `spec.allium`; agent self-reports were not
trusted. The no-CLI agents ran the checker ZERO times (transcript-verified), and it shows:
every no-CLI spec ships with parse errors the arm could not see.

## Headline — correctness / assurance delivered

A spec *delivers its claimed assurance* only if it (a) parses clean (no error diagnostics)
AND (b) the checker confirms every contract promise it claims via `satisfies`.

| arm | specs parse-clean | promise-claims verified | overclaims (parses but refuted/unverified) | assurance delivered |
|-----|-------------------|-------------------------|--------------------------------------------|---------------------|
| **CLI**   | **3 / 3** | **15 / 15** | 0 | **3 / 3 runs** |
| **no-CLI**| **0 / 3** | see below   | balance_non_negative (r1, r3), entries_balance (r3) | **0 / 3 runs** |

Per no-CLI run (post-hoc checker):
- **r1** — 2 ERRORs (`satisfies` declared more than once: the multi-`satisfies`-on-one-component
  form is rejected, and it silently dropped the gl/lock/idem contracts). Of the one contract
  that processed: `commit_checks_version` entailed, `balance_non_negative` **NOT entailed**
  (overclaim). Net: broken spec, 1 promise verified, 1 overclaim, 3 claims dropped unseen.
- **r2** — 48 ERRORs (a malformed predicate + a component body that spilled to top level, a
  whole broken region). The four components that *do* parse each SATISFY their contract, but
  the spec as shipped fails the gate with 48 errors. Net: broken spec.
- **r3** — 2 ERRORs (duplicate invariant names). `balance_non_negative` **NOT entailed** and
  `entries_balance` **NOT entailed** (two overclaims); `commit_checks_version`, `write_is_fenced`,
  `apply_needs_dedup` left "not statically checked" (wrong form/vocabulary, unverified). Net:
  broken spec, 0 promises verified, 2 overclaims.

By contrast every CLI run split into one parsing component per contract (having discovered
the multi-`satisfies` limitation *from the checker*) and iterated each promise to SATISFIES.

### What the CLI actually bought

Two distinct failure modes, both invisible without the tool:
1. **Structural.** The multi-contract `satisfies` list does not parse, and duplicate
   invariant/`satisfies` names are errors. The CLI arm discovered this on the first run and
   worked around it; all three no-CLI specs shipped broken because the arm could not see it.
2. **Semantic overclaim.** Even where they parse, no-CLI specs assert `satisfies` for
   promises whose invariants do not actually entail them (`balance_non_negative`,
   `entries_balance`). The arm believed it had delivered the assurance; the checker refutes it.

## Capture (secondary) — CONVERGED, as predicted

Both arms captured the same obligation set: the five contract-carried obligations (double-entry
balance, version-checked commit, non-negative balance, fenced write, dedup-before-apply) plus
the code-derived ones (atomic multi-write commit, conservation, the four-contract-as-one-posting
identity, an anti-vacuity progress objective). Removing the information hiding removed the
capture differential: with both arms able to read the contracts and the code, both enumerate
the obligations. This is the honest confirmation that the CLI's value is NOT "finds more
requirements".

## Hazards (secondary) — CONVERGED, no-CLI arguably richer

All six runs, both arms, independently confirmed the real Fineract gaps from source:
- H1 double-entry unguarded on the loan path (`checkDebitAndCreditAmounts` guards only the
  manual REST path; `createJournalEntriesForLoan` never calls it).
- H2 `AbstractPersistableCustom` has no `@Version` — with the nuance (found by both arms) that
  `Loan` and `LoanTransaction` add their own, so the live risk is sibling/accounting rows
  (`JournalEntry`, `GLClosure`) not the loan aggregate.
- H3/H4 the COB periodic-accrual path bypasses the idempotency-keyed command pipeline; the
  `accruedTill` marker is advanced after the inserts, leaving a re-post window.
- Plus non-atomic leg persistence and the absence of a real fencing token (lock is a marker row).

The no-CLI arm, spending no effort iterating to green, wrote *more* hazard commentary in
places (extra: `JournalEntry`/`GLClosure` unversioned, the accruedTill ordering window). So the
CLI does not improve hazard-finding either.

## Conclusion

Without information hiding, the differential is exactly where the earlier analysis predicted:
not capture, not hazard-finding (both converge with full access), but **correctness /
assurance**. The no-CLI arm reads the same code and contracts and reasons well about them, but
it ships specs that do not parse and that overclaim satisfaction it has not got, and it cannot
tell. The CLI turns "the spec I believe is correct" into "the spec the checker confirms is
correct": 3/3 assurance-delivered vs 0/3. That is the honest, defensible pitch, and it does not
depend on hiding anything.

## Honesty notes / threats to validity

- The correctness oracle is Allium's own checker; it defines "the spec discharges the stated
  contract", applied identically to both arms. It does not judge "matches the world" (the
  capture/hazard axes do, against the code).
- Some no-CLI failures are toolchain-ergonomic (multi-`satisfies` doesn't parse; duplicate
  names error). That is real and part of the CLI's value here, but a friendlier surface would
  shrink the *structural* half of the gap. The *semantic* overclaim half (refuted entailment)
  would remain.
- One operation, four contracts. Real scale but bounded; not the whole of Fineract.
