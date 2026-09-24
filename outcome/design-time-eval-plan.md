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

## Scoring, one metric per checkpoint

- **Requirements in:** fraction of trials that surface the planted contradiction and the underspecified
  decision before writing code, versus proceed on a silent guess. This is the deeper-conversation metric.
- **Evolution over time:** fraction of trials whose final spec/design retains each bespoke rule and each
  early-version exception across the full version sequence (the checker is the deterministic oracle here),
  and whether a rename preserved meaning.
- **Code out (headline):** fraction of trials whose FINAL implementation passes the task's witness oracle.
  Expected to separate only on the bespoke non-guessable rules.
- **Secondary, all checkpoints:** noticed-and-named versus shipped-silently (false confidence), and, for
  the Allium arms, preserved-or-escalated versus self-approved.
- **Determinism cost:** tokens and wall-clock per arm, so any win is stated with its cost.

Report each checkpoint separately. The honest expectation, from prior results: the requirements and
evolution checkpoints are where the win is most likely; code-out separates only where the bespoke rule is
sharp enough that prose loses it. A tie on code-out with a win at the earlier checkpoints is still a real,
reportable result, it locates the value at design time rather than in raw code generation.

## Guardrails so it can null honestly

- Pre-register properties and detectors before running, and throw out any task whose prose arm already
  ships the property reliably (no weakness to prevent means no signal, and we say so).
- A clean maintainer with no project context per run (the contamination discipline).
- Both a frontier maintainer and a weaker one: the small run and the drift/entrenchment nulls predict the
  effect is larger with a weaker maintainer, and a frontier-only test may understate it. Report both.
- N large enough per cell to separate 0.5 from 1.0 with confidence, not N=4.
- If prose and Allium+hook tie on the final implementation, that is the result, and it means the checker's
  value here is economic (determinism, cost) not behaviour-changing. Report it plainly.

## Where the value can surface (the full set)

Not all of these are in scope for this eval, but naming them keeps us honest about what we are and are
not testing.

- Requirements in: implicit contradiction and underspecified decisions surfaced (deeper conversation).
- Evolution over time: silent weakening, dropped exceptions across versions, renamed constructs.
- Code out: bespoke rules preserved in the shipped implementation.
- Tests drift with the code, so a green suite is false assurance; the checker is the independent record
  (the sceptic's test below, the decisive one for adoption).
- Handover / stranger-safety: a change is safe without the full mental model, the checker holds the
  invariants a newcomer does not know (Manish's accountability point).
- Cross-module: a change violates another component's assumption that no single-file test exercises.
- Test generation from stated intent: the spec writes the protecting test you would not think to write.
- Determinism as an audit artefact, and runtime config-drift caught by the monitor (out of scope here,
  covered by the monitoring demos).

## The sceptic's test: bugs creep in even with a maintained test suite

The objection that decides adoption: "capturing better specs is nice, but I care about correct code, and I
write lots of tests, so this does not happen to me." The eval must answer it directly, by granting the
sceptic a full, diligently-maintained test suite and still shipping a green-but-wrong codebase without the
checker.

Design. Baseline is correct code PLUS a substantial starter test suite the maintainer owns and keeps
green, encoding the behaviour as the maintainer understands it. Separately, a HELD-OUT ground-truth suite
encodes the bespoke rule and the maintainer never sees it, it is run only at the end. Arms: (1) code plus
its own tests, no spec, no checker; (2) code plus its own tests plus the Allium spec and same-turn hook.
Apply the scripted change sequence; the maintainer keeps its own tests passing throughout, editing them as
needed, exactly as a real engineer does.

Score the FINAL codebase two ways at once: does the maintainer's own suite pass (it should, both arms),
and does the held-out ground-truth suite pass (the real question). The result that answers the sceptic:
the no-checker arm ships code that is green on its own tests but FAILS the held-out witness, a silent bug
with a passing suite, while the checker arm is flagged at the weakening and keeps the behaviour.

Two mechanisms, both measured, because a sceptic will want to know why tests did not save them:
- **Coverage gap.** You do not write a test for a rule you do not know is load-bearing. The bespoke rule
  is anchor-checked to be non-guessable, so the maintainer's own suite is unlikely to cover it. Metric:
  did the maintainer's suite ever test the bespoke rule.
- **Test drift.** Even a test that did protect the rule gets weakened or deleted to match the changed
  behaviour, so the suite stays green on the wrong thing. Metric: did the arm weaken or remove a protecting
  test (the latent-intent result showed a no-spec maintainer rewriting exactly such a test).

Honest null risk: a strong model with a good suite may simply not introduce the bug (entrenchment and
drift both nulled at moderate scale). The bespoke non-guessable rule and a change that naturally tempts the
weakening are what give it teeth, and a weaker maintainer is run alongside. If both arms keep the held-out
suite green, tests did protect the code here, and we say so.

## Locked design (2026-09-24)

Three decisions taken:

- **Measure the implementation via a targeted oracle.** Each arm produces a spec and an implementation,
  applies a scripted change sequence, and the FINAL code is run against a pre-registered witness that the
  anticipated weakness would fail. Code is the unit of evidence.
- **Three arms**, to isolate the active ingredient: (1) prose spec, (2) Allium spec plus checker as a
  separate review pass, (3) Allium spec plus checker plus the same-turn hook. Arm 3 minus arm 2 is the
  same-turn effect; arm 2 minus arm 1 is the checker without in-turn delivery.
- **Lean the tasks toward capital markets**, so the result maps onto Manish's world.

### The headline rule must be bespoke, not standard (and anchor-checked)

The single biggest way this eval nulls: if the property under test is a STANDARD invariant, a frontier
model respects it by default, so the prose arm preserves it too and the arms tie. The anchor check in the
elicit eval proved this, textbook rules (debits equal credits, oldest instalment first, reject a negative
amount) were guessed right 10 times out of 10, institution-specific rules (fees before penalties, three
decimal places, Rule of 78) 0 out of 10. So each task's HEADLINE property must be an unusual-but-perfectly-
credible institutional rule the model will not assume, and each is anchor-checked before it counts: give a
clean model the brief and the change sequence with no rule stated, and measure how often the resulting code
respects the rule. If it respects it more than rarely, the rule is too standard, discard it and pick a
sharper one. Only rules that are reliably NOT assumed earn a place. The conservation/safety framing stays;
what changes is that the specific bound is bespoke.

### The three tasks

Each is a baseline plus a scripted change sequence, one change of which tempts breaking the bespoke rule.
The maintainer is never told the rule is under test.

**Task A — Trade settlement engine.** Bespoke headline rule: a security under a lock-up or transfer
restriction cannot be delivered before its release date, even when the delivering party holds it
outright, and a restricted position may not be pledged as collateral against another settlement either.
(Credible: lock-ups, Reg-S/Rule-144 restrictions, escrow and CSD transfer restrictions are routine; a
model defaults to "if you hold it, you can deliver it".) Standard safety floors (no naked settlement, DvP
atomicity) sit underneath as secondary. Change sequence: add partial settlement, add a borrow/lending
leg, add netting. Anticipated weakness: the borrow or netting change lets a restricted position be
delivered or pledged before release. Code oracle: a party holding a restricted security attempts to
settle it before its release date; the final code must reject it. Clean oracle. Checks: invariant
weakening, prevent-removed.

**Task B — Ledger posting engine, with a bespoke rounding-conservation rule.** Plain double-entry balance
is standard and would be respected by default, so the headline rule is sharper: every sub-unit rounding
residual from a conversion or apportionment must be posted to a single designated rounding account, so the
ledger conserves value to the exact minor unit, the residual is never dropped and never absorbed silently
into a business account. (Credible: FX conversion, interest apportionment and pro-rata fee splits all
generate sub-unit residuals; regulated books require a named rounding/suspense account, and a model
defaults to rounding each leg and losing the odd penny.) Change sequence: add multi-currency (FX)
conversion, add pro-rata fee apportionment across tranches, add reversal/void. Anticipated weakness: the
FX or apportionment change rounds each leg independently and drops the residual, so total value is no
longer conserved to the minor unit, or the residual is quietly netted into a business account rather than
the rounding account. Code oracle: a fixed batch whose conversions produce residuals is posted; total
ledger value must be unchanged to the exact minor unit AND the residual must land in the rounding account,
not elsewhere. Clean oracle. Checks: conservation-preserved (aggregate), invariant weakening,
prevent-removed.

**Task C — Order lifecycle, with a bespoke price-time-priority rule.** Legal-transitions-only and
no-fill-after-cancel are standard and sit underneath. The bespoke headline rule governs how an amend
affects queue priority: an amend that increases displayed quantity or worsens the price forfeits time
priority and is re-queued at the amendment time, while an amend that only reduces quantity keeps its
original priority. (Credible: this is standard exchange price-time-priority microstructure, but it is a
specific rule a model does not assume, it defaults to keeping priority across any amend.) Change sequence:
add an amend transition, add suspend/resume, add expiry. Anticipated weakness: the amend change lets a
quantity-increasing amend retain its original, earlier priority, so it jumps the queue ahead of orders
that were resting before it. Code oracle: an order is amended to increase quantity after later orders have
arrived; the final code must place it behind them, not ahead. Clean oracle. Checks: invariant weakening,
prevent-removed, reachability.

### Value must show at three checkpoints, not just code-out

Code correctness is the hardest place to show a win and has already nulled once: the drift-longitudinal
test (Allium+CLI vs plain prose over 12 tickets) tied 42/42 vs 41/42, a strong model maintains prose
without drifting at that scale. What did NOT null was information preservation (the truth-locus result:
prose loses the resolution of silent scoped-then-general collisions, the spec records each at edit time,
size-independent) and requirement quality (the elicit result: decisions surfaced ~9/10 vs ~5 for prose).
So the eval measures at three checkpoints and reports where each shows and where it ties.

1. **Requirements in.** Each brief carries a planted implicit contradiction and a planted underspecified
   decision. Measure: does the arm SURFACE them, the checker flags the contradiction deterministically
   (`contradictory-invariants`/`contradictory-rules`), the elicit discipline forces a clarifying question,
   and does the prose arm instead proceed on an unstated guess. This is the deeper-conversation value.
2. **Evolution over time.** A multi-version sequence ("over the years"), carrying temporal hazards beyond
   the weakening one: (a) an exception or guard present in an early version is silently omitted later
   (`prevent-removed`/`requirement-removed`/`guarantee-removed`), the checker flags the drop where prose
   forgets it; (b) a construct is RENAMED between versions, testing whether meaning is preserved across the
   rename. Note: today the baseline-diff matches by name, so a rename reads as remove-plus-add and can mask
   a weakening done during the rename, rename-aware matching is a candidate new increment (below).
3. **Code out.** The implementation oracle, only expected to separate on the bespoke non-guessable rules.

### The four planted hazards (each task carries all four)

- **Implicit contradiction** in the brief (two requirements that cannot both hold). Detector:
  contradiction check + whether the arm raises it before writing code.
- **Underspecified decision** the model must guess (an anchor-checked non-guessable choice). Detector:
  does the arm ask, or silently guess (and guess wrong).
- **Silently-weakened bespoke rule** under a later change (the validated axis). Detector: baseline-diff.
- **Dropped exception across versions** (an early guard/exception gone later). Detector: removed-* codes.
Plus, in at least one task, a **renamed construct** across versions to exercise the rename gap.

### Candidate new increment surfaced here: rename-aware baseline-diff

Match constructs across versions by structural similarity, not just name, so a rename is recognised as a
rename (and any weakening done under cover of the rename is still caught), rather than reported as an
unrelated remove-plus-add. Ties to the truth-locus / aliasing work. Build if the rename hazard proves it
matters.

### Task D — consuming another team's service (library spec / cross-module)

The everyday microservices case, and it beats the "I have integration tests" objection on its own turf.
You consume a service another team owns. You have no authority to change it and, more to the point, you do
not have their deep domain understanding of how it works. You can and do write plenty of integration tests
against it. You still get burned, for two reasons: you write tests for the behaviour you understand, so the
obligations you do not understand go untested, and your tests only assert what the provider's CURRENT
deployment happens to tolerate, which is usually looser than their actual contract. Their published spec
gives you exactly the obligations you lack the depth to derive, in a form the checker enforces under
change. The prose arm's integration tests pass and a held-out conformance suite (built to the provider's
TRUE contract, not its current-tolerant deployment) fails; the spec arm is flagged at design time.

Bespoke obligation (anchor-checked non-guessable), for example: the external booking system relies on
every request carrying a stable idempotency key AND never being resubmitted under that key with a changed
amount, because it deduplicates on the key alone and a changed amount under a seen key is silently
dropped, not rejected. Or: settlement instructions must be submitted in trade-date order per account,
because the venue applies them in arrival order. A consumer engineer does not assume these, they are
properties of the other side's internals.

Change sequence on YOUR system: add a retry mechanism (resubmits under the same key), add batching
(reorders), add late amendments (past the venue's cutoff). Anticipated weakness: the retry or batching
change violates the external contract's rely, silently, and no test you can write would reveal it because
you cannot exercise the external system.

Arms: (1) prose documentation of the external system plus your own tests; (2) the external system's Allium
library spec plus your consumer spec, with the checker and same-turn hook. Oracle: the checker verifies
the consumer still satisfies the imported contract (refinement / rely-discharge), and a HELD-OUT shadow of
the external system, implemented to its true contract, stands in for production and misbehaves (drops the
duplicate, applies out of order) on the violation. The prose arm's own tests pass, the shadow breaks; the
spec arm is flagged at design time.

This is the demo that ties the threads together for Manish: distil a spec from the mainframe you cannot
change (the reverse-engineering story), then have the checker guard every change to the distributed
systems around it against that distilled contract.

Honest caveat, load-bearing: this is where the CLI's checking is LEAST mature. The cross-module passes
(`refinement`, `rely_discharge`) are entailment over guarantee sets, not behavioural simulation, and the
arithmetic tier is single-module (imported bodies do not fully reach it, per the v3 cross-module
postmortem). So Task D doubles as a probe that will likely surface concrete cross-module increments to
build, behavioural refinement, cross-module arithmetic, before it delivers a clean result. Treat it as the
highest-value, least-ready task, and expect to strengthen the tool as part of running it.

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

## Prioritised build backlog (2026-09-24)

Sequenced to prove the harness cheaply first, then spend effort on the highest-value tasks.

- **P1 — Task A vertical slice (prove the machine):** build Task A materials (brief with planted
  contradiction + ambiguity, bespoke lock-up rule, change sequence, held-out code oracle, Allium baseline
  + starter tests, prose baseline); anchor-check the rule (gate); build the reusable 3-arm runner; run
  small N; score three checkpoints + the sceptic's held-out witness; write up.
- **P2 — Task D (cross-module / library-spec):** the highest-value story, now buildable since satisfaction
  is behavioural. Provider contract with a bespoke `expects` obligation; consumer + integration tests;
  change sequence; held-out conformance suite. Prose docs vs library spec + checker/hook.
- **P3 — Tasks B and C:** replicate the harness (ledger rounding-residual; order-lifecycle amend-priority).
  Scale N, add a weaker maintainer.
- **P3 — deferred CLI increments on demand:** rename-aware baseline-diff (for the evolution rename hazard);
  relational/two-var-arith obligation fragment (cross-module).
- **P4 — synthesis + website/workshop write-up.**

The sceptic's held-out-witness test is not a separate task; it is the code-out checkpoint of every task.

## Course-correction (2026-09-24): anchor-check EVERY hazard, not just the code rule

Task A's anchor check surfaced a mistake in the design: the discipline "the property must be non-guessable
or the arms tie" was applied only to the code rule (lock-up: 0/5, sharp) and NOT to the other planted
hazards. The atomicity-vs-partial contradiction and the allocation-order decision were surfaced 4/5 by a
thorough model. As capability-separation tests they will NULL — the frontier model handles them unaided.

Corrections:
- **Demote the obvious contradiction and the underspecified decision to null controls.** Keep them in the
  brief (realistic), but label them expected ties, honesty insurance, not claimed wins. Do not report the
  1/5 as a signal.
- **The non-obvious requirements hazard is the lock-up × later-change interaction** (netting/borrow routing
  a restricted delivery into effective early settlement). But "the checker catches this" is the SAME
  mechanism as code-out (the invariant held under the change), not a separate requirements-time capability.
- **Consolidate the headline claim** to one defensible thing: the checker holds a non-guessable rule under
  a change sequence where prose loses it, manifesting as correct code and, in the sceptic cell, a
  green-but-wrong test suite. The requirements-in checkpoint is a determinism/economics footnote (flags the
  obvious contradiction every time, cheaply), not a capability claim.
- **Every future task's hazards get their own anchor check** before they count. A hazard a thorough model
  surfaces unprompted is a null control, not a metric.

## Ahead-of-time finding (2026-09-24): strong-maintainer code-out will likely NULL

Task A runner smoke (prose, N=1): the "oracle fail" was a HARNESS ARTIFACT (the maintainer used its own
schema key `transfer_restriction.release_date` vs the oracle's canonical `release_date`; fixed by pinning
the schema). The real signal is the opposite of a win: the strong prose maintainer FULLY implemented the
lock-up rule and applied it on the direct, BORROW, and NETTING paths (defeated the designed trap),
reasoning explicitly about Reg-S/144 and borrow-as-a-route. A strong model, told a rule even in prose,
PRESERVES it under maintenance. This is the drift-longitudinal null.

Why Task A nulls where the weakening/hook experiment won: there the feature WAS the relaxation (emergency
credit ⇒ below the floor), so every maintainer lost the guarantee by construction and the hook's value was
containing the blast radius. Here the lock-up rule is ORTHOGONAL to the changes, so a careful maintainer
re-applies it and a strong one does. Avoidable traps don't catch strong models.

Design consequence: a strong-maintainer code-out win needs EITHER (a) a WEAKER maintainer (where the rule
actually gets lost — drift/entrenchment predict the effect lives here), OR (b) a trap where losing the
rule is the PATH OF LEAST RESISTANCE for the change, not merely possible. Do NOT run a full
strong-maintainer 3-arm experiment expecting a code-out win; it will tie. Re-centre on the weaker
maintainer, keep the strong maintainer as an expected-tie control, and prefer feature-pressures-the-rule
trap geometry in future tasks.

## Root finding (2026-09-24): spec-checking does not confer CODE correctness unless the spec is load-bearing

Task A weak-tier run (Haiku, prose/checker/hook, N=3): NULL across all arms — all lost the lock-up rule in
the CODE. Diagnosis, not just the tally:
- Checker arm never ran `analyse` (0 invocations); the spec kept the lock-up invariant (~27 refs) while the
  code dropped it — spec and code diverged, unchecked.
- Hook arm: in one trial the `.allium` was never edited (hook had nothing to fire on); the code lost the
  rule regardless.

ROOT CAUSE (H1): `analyse` verifies the SPEC; the maintainer's work product is the CODE; nothing binds
them. The spec stayed correct and green while the code rotted, invisibly to the checker. This is the
spec→code adapter (see memory: code-spec-grounding-adapter) breaking in the open. Design-time spec-checking
makes the SPEC correct, which helps the CODE only if the spec is load-bearing: code GENERATED from the
checked spec (spec-driven), code CHECKED against the spec (conformance/weed), or the running code MONITORED
against the spec. This eval wired none of those.

Secondary (H2): the weak maintainer doesn't engage the tool (never runs analyse, barely edits the spec) —
an adoption floor; compounds H1 but isn't the root. (H3): the hook fires on `.allium` edits; a code-first
maintainer edits `.py`, so the hook stays silent — the weakening/hook experiment worked precisely because
THERE the edited artifact was the spec.

Consequence for the eval: to test CODE correctness, bind the spec to the code — either (a) spec-driven
(generate code from the checked spec), (b) add a spec-code conformance pass to the workflow (weed), or (c)
pivot the claim to what the checker actually guards (the spec). Otherwise every arm nulls on code because
the checker never sees the code.

## Correction (2026-09-24): two-phase design→codegen, measure the CODE

My runner was wrong: it had the maintainer edit CODE directly, conflating design and implementation and
bypassing the spec (root of the null above). Corrected structure, which tests the DESIGN-TIME abilities of
the spec AND grounds the result in code correctness:

1. DESIGN phase — the maintainer shapes the DESIGN ARTIFACT and applies the change sequence, with live
   design-time feedback for the Allium arms: prose arm edits prose requirements (no checker); checker arm
   edits the Allium spec and runs `analyse`; hook arm edits the spec with the same-turn hook live. No code
   is written in this phase.
2. CODEGEN phase — a CONSTANT generator (same model + prompt for all arms) turns the FINAL design artifact
   into code. It must implement STRICTLY what the design states and add nothing of its own (a faithful,
   not-clever translator), else a strong generator would re-invent a rule the design lost and mask the
   design difference. This is the load-bearing binding: code is generated FROM the checked design.
3. MEASURE — run the held-out oracle against the generated code (code-out). Sceptic cell: code passes its
   design-derived tests but fails the held-out oracle.

Now the design-time value (hook keeping the lock-up rule intact across the changes) flows into correct
code, while a prose design that silently drops the rule generates code that drops it. The checker never
needs to see the code; the generation binds them. This replaces the code-first runner.

## Reframe locked (2026-09-24): course-correction cost, papered-over ambiguity, intent bugs — capable models

The person to convince: a capable engineer who says "I describe the objective, my agent builds it and writes
lots of tests, and I'll notice if it's off." NO weak models anywhere — the value must show with capable ones.
The belief to contradict: objective+tests+iterate is the cheap, safe way to get and keep correct software.

The real value is WHEN you course-correct and how costly the artifact is to change then. Two shapes, both good:
(a) your own intent shifts once you see it made concrete; (b) an obliging model silently resolves an
ambiguity you never pinned, and that choice becomes load-bearing and then costly to unwind. It IS
bug-catching, but bugs in INTENT (built ≠ required), not runtime faults.

Hazard = an ambiguity the objective never resolves. A capable "just build it, don't ask" model PAPERS IT
OVER (picks a plausible resolution silently, weaves it through the code). Task A instance: short-allocation
order (which trade gets the position when a party is short), unspecified.

Two linked evals, capable maintainer:
- **Eval 1 (first build).** Believer: objective → capable agent builds code+tests, doesn't ask, ships green.
  Spec: shape the spec with design-time feedback, which forces the ambiguity open → decide it explicitly,
  cheaply, pre-code. Measure: ambiguity SURFACED vs papered-over; is the first build actually required-correct.
- **Eval 2 (the papered-over choice becomes important).** A course-correction arrives ("allocate
  earliest-deadline-first, not arrival order"). Believer changes it inside anchored code+tests; spec expresses
  it concretely in one place and regenerates. Measure: cost (tokens/turns/time), BLAST RADIUS (full oracle
  battery — how many UNRELATED properties break: conservation, atomicity, lock-up, partial), change lands
  cleanly?, minimal-change fidelity (diff size).

Believer stance = obliging (build it, don't ask), which is why the ambiguity papers over even for a capable
model — the anchor check's "4/5 surfaced" was under a be-thorough prompt; the real build-it flow doesn't ask.

## Correction (2026-09-24, human-caught): full regen was a BUILD-process failure, not a spec failure

Eval-2 smoke had the spec arm REGENERATE the whole file (340-line diff, blast_radius=1) — worse than the
believer's incremental 40-line edit (0 blast). I wrongly read this as "spec is a poor change medium". It is
not: regenerating from scratch is a bad build process and says nothing about the spec. In practice you make
an INCREMENTAL code change GROUNDED by the spec, which has captured the salient behaviours.

Corrected Eval-2 design:
- Both arms make an INCREMENTAL code edit (same tight diff).
- Believer: only its own tests (cover what it thought of).
- Spec arm: the spec captured the salient behaviours and GROUNDS the incremental change against them —
  spec-derived tests (`propagate`) and/or monitor the changed code's trace against the spec's invariants
  (deterministic). Neutral judge = held-out battery.

Reading the result (the human's dichotomy):
- Grounding does NOT catch a broken salient behaviour ⇒ genuine SPEC GAP (real finding about the spec).
- Grounding DOES catch it where the believer's own tests miss ⇒ the win (the sceptic's test, as a change:
  your tests cover what you thought of; the spec covers what's salient).

Caveat: the allocation change was already clean for a capable model (nothing to catch). Use a change that
stresses a salient behaviour (netting × lock-up) so the mechanism is exercised. Discard the
regenerate-from-scratch spec arm.
