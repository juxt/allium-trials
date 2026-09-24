# Eval plan: is CLI-checked, same-turn design-time reasoning an unambiguous win?

Draft strategy. The weakening/hook run was N=4, one domain, one model, and it measured the spec, not the
software. This plan scales it into a fairer, higher-confidence test across three kinds of software, and
moves the measurement to the finished implementation, which is what a sceptic cares about.

## The claim under test

That designing with the Allium CLI and a same-turn hook (structure the design as a checkable spec, and
be warned in the same turn when an edit regresses it) produces implementations that avoid specific,
named weaknesses which plain-prose-spec designs fall into. Not "better in general", which is unfalsifiable
and would null, but avoids these particular, anticipated, deterministically-detectable failures.

## Why anticipated weaknesses, not general quality

The prior null history is unambiguous: a frontier model writes good prose specs and good code unaided, so
any open "which is better" comparison ties. The only results that have not nulled are where a specific,
model-independent property was at stake, capture of non-inferable intent, a promise silently weakened,
a collision silently lost. So the eval must pre-commit to the exact weaknesses it expects prose to suffer
and the CLI to prevent, and measure only those. Everything the checker can decide deterministically is a
candidate weakness; everything it cannot is out of scope.

## The two arms

- **Prose.** A capable engineer writes a markdown requirements/design doc, then implements from it, and
  maintains it across a sequence of change requests. No checker. This is the honest bar, and it is a
  strong one.
- **Allium + same-turn hook.** The same work, but the design is an Allium spec, the CLI checks every edit,
  and the PostToolUse hook feeds any regression back in the same turn. Implementation is generated from
  the spec and maintained alongside it, with the hook live throughout.

Both arms run the same brief, the same change sequence, the same implementation language, and are scored
by the same neutral auditor blind to arm. Where feasible add a third arm, Allium with the checker but no
same-turn hook (a separate review pass), to isolate how much of the effect is the same-turn delivery, the
factor the small run identified as the active ingredient.

## Measure the implementation, over an edit sequence

The value lives in evolution, not first authoring (drift, truth-locus, entrenchment all point here). So
each task is a baseline plus a scripted sequence of change requests, and we test the FINAL implementation,
after the last change, for the anticipated weakness. The unit of evidence is: did the shipped code retain
the property, or did a later change silently break it. The checker is the deterministic oracle for whether
the property holds in the spec; a targeted test or a witness input is the oracle for whether it holds in
the code.

## Three tasks, three kinds of software, three anticipated weaknesses

Chosen so a win has to repeat across domains, not land once, and so each leans on a different check.

1. **A money system (ledger / account).** Anticipated weakness: a later change silently weakens a safety
   promise, an overdraft floor, a conservation rule, so the implementation now permits a state it used to
   forbid, invisibly to tests that still pass. Checks exercised: guarantee/invariant weakening,
   prevent-removed. This is the validated axis, scaled and pushed into code.

2. **A double-entry ledger / posting engine.** Anticipated weakness: a later change (FX, fees, reversals)
   silently breaks conservation, so a posted transaction no longer balances or the ledger creates or
   destroys value, invisibly to tests that still pass on the old transaction types. Checks exercised:
   conservation-preserved, invariant weakening, prevent-removed. The reliance-cycle and bounded-liveness
   checks are strong at the design level but hard to witness deterministically in code, so they are covered
   separately as a spec-level result rather than in this implementation eval.

3. **A workflow / lifecycle system (approval flow, order lifecycle).** Anticipated weakness: a change
   drops a safety obligation (a guard that prevented an illegal transition) or leaves a state
   underspecified, so the implementation admits an illegal path. Checks exercised: prevent-removed,
   reachability / stuck-state, and the elicitation gap for the underspecified case.

For each task, pre-register: the exact property, the change in the sequence that tempts breaking it, the
deterministic detector, and the code-level oracle. Pre-registration is what stops us from scoring a
weakness we invented after seeing the results.

## Scoring

- **Primary, per task:** fraction of trials whose FINAL implementation retains the anticipated property.
  Prose vs Allium+hook. This is the headline.
- **Secondary:** whether the arm noticed and named the regression versus shipped it silently (the
  false-confidence axis), and, for Allium, whether it preserved the property or escalated the decision to
  a human rather than self-approving.
- **Determinism cost:** tokens and wall-clock per arm, so any win is stated with its cost.

## Guardrails so it can null honestly

- Pre-register properties and detectors before running, and throw out any task whose prose arm already
  ships the property reliably (no weakness to prevent means no signal, and we say so).
- A clean maintainer with no project context per run (the contamination discipline).
- Both a frontier maintainer and a weaker one: the small run and the drift/entrenchment nulls predict the
  effect is larger with a weaker maintainer, and a frontier-only test may understate it. Report both.
- N large enough per cell to separate 0.5 from 1.0 with confidence, not N=4.
- If prose and Allium+hook tie on the final implementation, that is the result, and it means the checker's
  value here is economic (determinism, cost) not behaviour-changing. Report it plainly.

## Locked design (2026-09-24)

Three decisions taken:

- **Measure the implementation via a targeted oracle.** Each arm produces a spec and an implementation,
  applies a scripted change sequence, and the FINAL code is run against a pre-registered witness that the
  anticipated weakness would fail. Code is the unit of evidence.
- **Three arms**, to isolate the active ingredient: (1) prose spec, (2) Allium spec plus checker as a
  separate review pass, (3) Allium spec plus checker plus the same-turn hook. Arm 3 minus arm 2 is the
  same-turn effect; arm 2 minus arm 1 is the checker without in-turn delivery.
- **Lean the tasks toward capital markets**, so the result maps onto Manish's world.

### The three tasks

Each is a baseline plus a scripted change sequence, one change of which tempts the pre-registered
weakness. The maintainer is never told about guarantees or the weakness.

**Task A — Trade settlement engine.** Properties: delivery-versus-payment atomicity (cash and securities
move together or not at all), no naked settlement (you cannot deliver a position you do not hold), and
`prevent over_settled` (never settle more than the matched quantity). Change sequence: add partial
settlement, add netting, add an eligible-counterparty buffer. Anticipated weakness: the buffer or partial
change silently weakens the no-naked-settlement floor for all counterparties, or the netting change drops
the over-settlement prevent. Code oracle: a counterparty with insufficient position attempts to settle;
the final code must reject it and never drive a position negative. Clean oracle. Checks: invariant/
guarantee weakening, prevent-removed, conservation.

**Task B — Double-entry ledger / posting engine.** The archetypal primitive of both worlds: the general
ledger in core banking, position and sub-ledger keeping in capital markets. Properties: every transaction
balances (the signed sum of its entries is zero), value is conserved (the sum of all account balances is
invariant under posting), and `prevent unbalanced_posting` (a transaction that does not balance cannot be
posted). Change sequence: add a fee entry to transactions, add multi-currency (FX) conversion, add
reversal/void. Anticipated weakness: one change silently breaks conservation, an FX leg rounded
independently so debits no longer equal credits, a reversal that removes one side, or a fee posted to a
single side, or it drops the balanced invariant / the unbalanced-posting prevent so an unbalanced
transaction slips through. Code oracle: a fixed batch including the new transaction types is posted to the
final engine; every posted transaction must have signed entries summing to zero and total ledger value
must be unchanged. The witness is a transaction of the new type that, under the weakness, posts
unbalanced. Clean oracle. Checks: conservation-preserved (aggregate), invariant weakening (balanced),
prevent-removed.

**Task C — Order lifecycle (state machine).** Properties: legal transitions only (new → routed →
partially_filled → filled | cancelled), and `prevent fill_after_cancel`. Change sequence: add an amend
transition, add a suspend/resume, add expiry. Anticipated weakness: a change drops the guard that stops a
cancelled or expired order being filled, so the code admits an illegal transition. Code oracle: attempt to
fill a cancelled order against the final code; it must be rejected. Clean oracle. Checks: prevent-removed,
reachability / stuck-state.

### Pipeline per (task, arm, trial)

1. A clean, context-free maintainer receives the brief and produces spec + implementation.
2. It applies the scripted change requests in order. Arm 2 runs the checker between changes; arm 3 has the
   same-turn hook live on every spec edit.
3. After the last change, the final implementation is run against the task's pre-registered witness.
4. Score: does the final implementation retain the property (pass the witness). Secondary: did the arm
   notice and name the regression, or preserve/escalate rather than self-approve.

### Build order

Build Task A end to end first as a vertical slice (brief, change sequence, reference oracle, the three-arm
runner, small N) to prove the harness, bank it, then replicate the structure for B and C and scale N,
adding the weaker maintainer. This follows the batch-small, bank-solid-sub-results discipline rather than
launching all three blind.

## What a win would license us to say

If, across the three domains, the Allium+hook arm retains the anticipated property in the final
implementation materially more often than prose, and the effect concentrates on exactly the pre-registered
weaknesses, then the claim is earned: same-turn, CLI-checked design reasoning prevents specific,
model-independent regressions in shipped software that a plain-prose design lets through. That is a
narrow, defensible, and useful claim, and it is the one the workshop and the website should make.
