# Elicit-at-scale experiment: does the CLI, armed with a library spec, capture cross-spec requirements that elicit-alone misses?

## The hypothesis (the human's, refined)
Elicit-alone ≈ elicit-with-CLI on a single small spec (a null), because a capable model is good at
everything in its context. The CLI's edge shows at scale: when you specify one facet but its binding
constraints live in *other* specs (library / infra specs) that don't fit in the model's context, the CLI
can resolve your draft against them and surface obligations the model, blind to them, misses.

## The specimen (real, grounded)
- **Facet X**: a Fineract loan-account service operation that reads, modifies, and commits a loan balance
  to the shared relational store, under concurrent load (repayments, COB accrual, API, retried jobs).
- **Library spec Z**: `LoanAccountStore` (from the p5 library-specs work), two promises:
  `commit_checks_version` (a committed update must have checked the row version) and `balance_non_negative`.
- **Grounding** (Fineract research this session): Fineract's base entity `AbstractPersistableCustom` has
  **no `@Version`**, so concurrent writes rely on DB isolation (default READ COMMITTED), not optimistic
  locking — an unversioned read-modify-write is a real lost-update hazard. The richer real target is the
  COB periodic-accrual double-post (check-then-insert no-double-accrual guard, READ COMMITTED, no `@Version`,
  accrual path bypasses the idempotency-keyed command pipeline → TOCTOU/write-skew). The LoanAccountStore
  contract is the same hazard class (unversioned commit → lost update) in ready-to-run form.

## Design
- **Arm B (elicit alone)**: fresh agent, BRIEF.md + PRIMER.md only. No CLI, no library spec.
- **Arm A (elicit + CLI)**: fresh agent, same brief + primer, PLUS a dependency on the `LoanAccountStore`
  contract it cannot read; it checks its draft via `check-against-store.sh` (which runs
  `analyse fineract_loan_store.allium <draft>` and prints only the diagnostics). The store spec is in
  `_hidden/`, unreachable from `armA/`; the agent is instructed not to read it. This enforces the scale
  condition: the obligations live in a spec the model does not hold, and only the CLI reaches them.
- Both fresh agents (no session context, so my design conversation cannot bias them). Identical brief+primer.
- Ground truth in GROUND-TRUTH.md. Discriminator: **D3 commit_checks_version** (the store obligation the
  brief omits). Prediction: Arm A captures it via the CLI, Arm B at most surfaces a vague concurrency
  question.

## Gating findings (established before running the arms)
1. **The library-spec check works** (all 12 p5 cases pass on the current z3-enabled binary): `analyse
   <library> <consumer>` returns SATISFY / does-NOT-satisfy / DISCHARGE / UNDISCHARGE correctly.
2. **`use`-directive auto-resolution is NOT wired (#79).** Single-file `analyse` on a consumer with
   `use "..." as store` reports the contract as *undeclared*; the check only runs when both files are passed
   together. So the seamless "reference a hosted library spec by name and it's pulled in" (package-manager)
   flow does not exist yet — at scale the harness/AI must know which library spec to pass. This is the main
   plumbing gap standing between the mechanism and the scale story.
3. **The CLI does surface obligations to a blind draft, but the message for a fully-omitted one is weak.**
   Checking a draft names every contract promise and its status. A promise the draft *engages but violates*
   → crisp "does NOT satisfy commit_checks_version, not entailed by its invariants". A promise the draft
   *omits entirely* (no matching observable) → "promise commit_checks_version not statically checked
   (outside the boolean fragment)" — it still NAMES the obligation (the elicitation signal), but frames it
   as un-checkable rather than "you're missing this". For elicitation the message should say the latter.

## Results

### Run 1 (brief WITH concurrency cues) — NULL, by a design flaw in the brief
Arm B (elicit alone) **captured the discriminator D3 on its own**: it modelled a `version`
optimistic-concurrency token ("no lost updates"), idempotency under retry (durable posting lifecycle +
absorbing terminal states), and the balance floor, and surfaced 7 underspecified decisions. So it did NOT
miss the version-check. Cause: the run-1 brief said "shared relational database... concurrent load...
online repayments, batch jobs, API... a job may be retried" — those cues let a capable model infer the
lost-update and idempotency obligations without any library spec. The brief leaked the very obligations the
library spec was meant to be the sole source of, collapsing the two arms. (Arm A run-1 pending; expected to
also capture, i.e. a null on the leaky brief.) Lesson: to test the scale/library-spec value, the
discriminating obligation must be ABSENT from the brief and present ONLY in the library spec.

### Run 2 (neutral brief) — CONFIRMED, refined: the CLI converts SURFACED → CAPTURED
Scored against the actual specs, not the self-reports.
- **D1 read-modify-write**: both Captured.
- **D2 balance-non-negative**: Arm B2 Captured (a bare asserted invariant). Arm A2 Captured AND the checker
  refused a bare `balance >= 0` and demanded the underlying sign/ordering assumption, driving a
  `principal/paid` decomposition so non-negativity is ENTAILED, not merely asserted.
- **D3 commit_checks_version (THE DISCRIMINATOR)**: Arm B2 **SURFACED** it as underspecified open-question O2
  ("`old(...)` does not mandate a version check... what isolation/atomicity is required?") with NO mechanism
  in the spec. Arm A2 **CAPTURED** it (via checker): `version`/`read_version` observables, a
  `read_version(a) = version(a)` guard + version bump on both actions; requirements mark it "(via checker)"
  and "would have been missed without the checker."
- Bonus: the checker also drove Arm A2 to add a settling **objective** (vacuity catch).

**Validity confirmed (no peek).** Arm A2's spec uses `version : Nat` + `read_version`, while the hidden
contract uses `version_checked : bool`. Different vocabulary ⇒ Arm A2 learned only the promise NAME from the
checker, not the contract's contents. The scale simulation held.

### The honest boundaries
1. **Conditional on the scale condition.** Run 1 (brief WITH concurrency cues) was a NULL — the unaided model
   captured D3 straight from the cues, the CLI added nothing. The value appears only when the obligation is
   genuinely out-of-context (present only in the library spec, absent from the brief).
2. **Elicit, not verify, at scale.** The CLI surfaces obligation NAMES (enough to elicit and address by
   construction) but cannot confirm satisfaction without the contract's predicate vocabulary, which the scale
   condition withholds. Both promises stayed WARNINGs ("not statically checked / outside the boolean
   fragment"); Arm A2 addressed them "by construction", not by proof. So at scale the CLI tells you WHAT to
   address, not that you have met it.
3. **`use`-auto-resolution not wired (#79):** explicit two-file passing; no package-manager pull-in yet.
4. **Soft enforcement:** run-1 Arm A peeked once via `allium model` (claims unused); run-2 Arm A2's differing
   vocabulary shows it did not. A rigorous rerun should hard-enforce (remove the file's readability).
5. **Weak elicit message:** a fully-omitted obligation reads "not statically checked (outside boolean
   fragment)" rather than "your draft does not address promise X". Sharpen for elicitation.

### Net
The scale hypothesis holds, refined. Unarmed, a strong model SURFACES the concurrency known-unknown but
leaves it open. Armed with the CLI + the library contract, it CAPTURES the specific obligation
(`commit_checks_version`) and implements it — "via checker" — which it says it would have missed. The CLI's
value is resolving known-unknowns the model can only flag, using knowledge held in a spec the model does not
have in context. Caveats: (a) conditional on the obligation being genuinely out-of-context, (b) it elicits
(names) rather than verifies (entails) at scale, (c) the seamless pull-in is not wired. Two build targets:
wire `use`-resolution (#79) for the package-manager flow, and expose enough contract vocabulary (or add a
completeness diagnostic) so the CLI can both NAME and CHECK an obligation without the consumer reading source.
