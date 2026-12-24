# Table of contents: supporting write-ups by benefit

An index into the write-up for each finding behind the four benefits. Paths are relative to
`allium-trials/outcome/`. The synthesis that draws these together is
[`FINDINGS-for-presentation.md`](FINDINGS-for-presentation.md).

## Benefit 1: better elicitation of requirements

- **Clear-air elicitation** (9/10 decisions surfaced vs ~5 prose, ~4 none) —
  [`elicit-eval/ELICIT-FINDINGS.md`](elicit-eval/ELICIT-FINDINGS.md)
- **Guessability crossover** (non-guessable: no-spec 0/4, prose 1/4, Allium 4/4) —
  [`guessability/WRITEUP.md`](guessability/WRITEUP.md)
- **Latent-intent preservation** (0/6 vs 6/6 with captured intent) —
  [`latent-intent/SCORING.md`](latent-intent/SCORING.md)
- **Library-spec elicitation at scale** (surface then capture; 1/5 to 5/5) —
  [`elicit-scale/EXPERIMENT.md`](elicit-scale/EXPERIMENT.md),
  [`verify-at-scale/SCORING.md`](verify-at-scale/SCORING.md)

## Benefit 2: a grounded, fast, cheap, deterministic check

- **Unblinkered Fineract** (assurance delivered 3/3 with CLI vs 0/3 without) —
  [`cli-value-fineract/SCORING.md`](cli-value-fineract/SCORING.md),
  [`cli-value-fineract/GROUND-TRUTH.md`](cli-value-fineract/GROUND-TRUTH.md)
- **Contradiction-finding economics** (null on detection; win is ms/canonical/reproducible vs ~30k
  tokens) — [`consistency-at-scale/SCORING.md`](consistency-at-scale/SCORING.md)
- **Completeness versus testing** (checker 24/24 vs random 12, edge-biased 20) —
  [`false-confidence/SOURCEB-RESULTS.md`](false-confidence/SOURCEB-RESULTS.md),
  overview in [`false-confidence/WRITEUP.md`](false-confidence/WRITEUP.md)

## Benefit 3: monitoring the running system against the spec

Ordered strongest first. This is the most-developed benefit and the one grounded in real Fineract.

- **Live deployment: a database setting breaks consistency under load, the monitor catches it (the
  dream result).** Real Postgres, 20 concurrent workers; identical correct code, and a single DB
  isolation setting is the whole difference between silent £1,900 lost-update corruption and
  correctness — caught live every trial, passed on the correct configs —
  [`live-deployment/WRITEUP.md`](live-deployment/WRITEUP.md)
- **The real Fineract calculator, traced at scale** (genuine `ProgressiveEMICalculator`, 1,584
  schedules, 13 identities, all hold, 0 false alarms) —
  [`monitor-scale/real-fineract/RESULTS.md`](monitor-scale/real-fineract/RESULTS.md)
- **Reverse-engineering surfaces layered intricacy** (a distilled interest spec, naive holds 63/168 →
  day-count-aware 122 → final-period-exempt 168; the day-count oddity is also a wrong-deployment-config
  detector; honest account of where Allium strained) —
  [`monitor-scale/real-fineract/INTEREST-INTRICACY.md`](monitor-scale/real-fineract/INTEREST-INTRICACY.md)
- **Fault-taxonomy benchmark** (0 false alarms; 100% detection on adapter, unspecified-path and drift
  faults; honest config boundary + external-reference fix) —
  [`monitor-scale/WRITEUP.md`](monitor-scale/WRITEUP.md), data in
  [`monitor-scale/RESULTS.md`](monitor-scale/RESULTS.md)
- **One spec, three uses** (design-time check, test generation, live-trace monitor from a single
  artifact) — [`capstone-monitor/DEMO.md`](capstone-monitor/DEMO.md)
- **Interleaving prototype** (monitor over read-check-write orderings; passes safe, flags the overdraw
  with a witness) — [`concurrency/WRITEUP.md`](concurrency/WRITEUP.md)

## Genuine findings in real Fineract code

Two real things monitoring surfaced in Fineract 1.15.0, both found by treating embedded documentation
as the intent oracle (independent of the code), confirmed on execution.

- **HeavensFamily allocation order** — the strategy's javadoc says "interest, then principal" twice,
  but the code (and its own inline comment) pays principal first; three sibling strategies are
  consistent, HeavensFamily is not. A long-standing documentation defect, material for anyone
  choosing/auditing the strategy — [`monitor-scale/allocation/FINDING.md`](monitor-scale/allocation/FINDING.md)
- **Interest day-count / final-period rule** — the naive interest law fails on real output; the true
  behaviour depends on day-count convention and computes the final period specially (see the intricacy
  write-up under Benefit 3).

## Benefit 4: updates in place, not accretion and drift

- **Truth-locus study** (prior sweep line 1.00 to 0.15 for prose, spec flat 100%; silent renames
  0/54 vs 18/18; size- and model-independent; checker edit-time guard) —
  [`truth-locus/WRITEUP.md`](truth-locus/WRITEUP.md)
- **The loss has teeth + the mechanism isolated** (Test 1: prose-built code ships green but wrong on
  silent collisions 5/5 runs, spec 0/5; Test 2: spec = well-maintained prose = 1.00, append-only prose
  = 0.69, so the value is edit-in-place discipline, which the formal medium enforces via the
  duplicate-field error and contradiction flag) —
  [`truth-locus/strengthen/WRITEUP.md`](truth-locus/strengthen/WRITEUP.md)

## Methodology, lessons and integrity

- **Presentation synthesis** (the four benefits drawn together) —
  [`FINDINGS-for-presentation.md`](FINDINGS-for-presentation.md)
- **Contamination red-team** (why the results are clean: no answer leakage, zero-context agents) —
  [`RED-TEAM-contamination.md`](RED-TEAM-contamination.md)
- **Distillation blind-spot + the adequacy check** (a rich-looking suite can be hollow: 13 identities
  all green on 1,584 real schedules yet none checked the interest value; the fix is to separate
  consistency invariants from value/order invariants and enforce it with a value-mutation adequacy
  test — relational-only caught 0/12 wrong-rate mutants, +1 absolute law caught 12/12) —
  [`monitor-scale/_meta/adequacy_harness.py`](monitor-scale/_meta/adequacy_harness.py); the lesson is
  wired into the distill skill (`skills-v4/distill/SKILL.md`, "absolute not only relational" + the
  step-4 value-mutation requirement).

## Set aside as null (tested, referenced, not supporting)

The presentation acknowledges these honestly; the nulls are what make the four benefits credible.

- Drift over 12 edits — [`drift-longitudinal/SCORING.md`](drift-longitudinal/SCORING.md)
- Behaviour change under a test suite — [`entrenchment/SCORING.md`](entrenchment/SCORING.md)
- Precision of authoring — [`precision-vs-vagueness/SCORING.md`](precision-vs-vagueness/SCORING.md)
- Linear-inequality infeasibility — [`inequality-feasibility/SCORING.md`](inequality-feasibility/SCORING.md)
- Metamorphic + reachability (reasoning probes) — [`metamorphic/RESULTS.md`](metamorphic/RESULTS.md)
- Metamorphic on the real calculator (0 violations across the grid) — in
  [`monitor-scale/allocation/FINDING.md`](monitor-scale/allocation/FINDING.md) (final section)
- Concurrency race-existence (abstract) — [`concurrency/WRITEUP.md`](concurrency/WRITEUP.md)
- False confidence versus the model's own code — [`false-confidence/SOURCEA-RESULTS.md`](false-confidence/SOURCEA-RESULTS.md)
