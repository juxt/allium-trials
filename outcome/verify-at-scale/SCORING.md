# Verify-at-scale validation (2026-09-19)

Does the improved CLI let a blinkered model VERIFY the obligations it captures, not just
name them? This is the confirmation run for the elicit-scale2 finding, which stalled at
1/5 verified because the checker exposed a promise's NAME but not its predicate.

## Setup

Identical to elicit-scale2. The `LoanPostingStore` contract (5 promises) is hidden in
`_hidden/`; the model may run `check.sh` but must NOT read the contract source. Fresh
context per run, 3 runs. Task brief in `BRIEF.md` (neutral: the obligations live only in
the contract). The CLI is the model's only window onto the dependency.

## The CLI changes under test (all merged to `v4`)

1. **Reveal the obligation.** A failing `satisfies` now prints the promise's full predicate,
   the observable vocabulary it is over, and which of those names the consumer does not model.
2. **Propose the fix.** Declare the missing observables, or map them with
   `given <contract-name> means <your expression>`. Hint adapts: vocabulary gap vs logical gap.
3. **Single-file `use`-resolution (#79).** `analyse consumer.allium` resolves the `use`d
   library from disk, so the reveal-and-verify loop closes without passing both files.
4. **Boolean-tier grounds single-variable universals.** `every p :: committed(p) implies q(p)`
   now entails a promise identically to the bare `committed(p) implies q(p)`.

## Result — CONFIRMED. Verify rate 1/5 -> 5/5, consistent across all three runs.

Authoritative verdicts (the human re-ran `check.sh` on each final `spec.allium`; agent
self-reports were not trusted).

| run | verified before change 4 | verified after (final) | invariant form written |
|-----|--------------------------|------------------------|------------------------|
| r1  | 2/5                      | **5/5 SATISFIES**      | quantified `every p ::` |
| r2  | 2/5                      | **5/5 SATISFIES**      | quantified `every p ::` |
| r3  | 5/5                      | **5/5 SATISFIES**      | bare free variable      |

All three reconstructed all seven private contract symbols and all five obligations from
the CLI diagnostics alone, with no source access. Baseline (elicit-scale2, name-only
diagnostics): 1/5.

## The two findings this run produced

1. **The reveal closes the capture->verify gap.** With the predicate + vocabulary + fix in
   the diagnostic, a blinkered model models the obligation in matching vocabulary and reaches
   SATISFIES. This is the build target elicit-scale2 named, now demonstrated end to end.

2. **A real capability gap, found and fixed mid-run.** r1 and r2 wrote the natural quantified
   invariant form and stalled at 2/5: the boolean-tier SAT entailment treated a quantified
   guarantee as opaque, so only the arithmetic pair (whose tier handles quantifiers) entailed.
   r3 happened to write the bare form and hit 5/5. Fix: strip and re-normalize single-variable
   universals before the SAT check (change 4). Soundness kept: a quantified invariant with the
   wrong consequent still does not entail (regression `refinement_boolean_tier_grounds_quantified_invariants`).
   Without this, the reveal's value would have been model-dependent (which invariant syntax the
   model reaches for). With it, both forms verify.

## Honest bounds (unchanged from elicit-scale2)

- Coverage still tracks what is specified in dependency specs: an obligation in no contract
  and not domain-obvious is surfaced by neither arm. This run did not re-measure that ceiling.
- Two promises in the contract are single-state implications, so all five are statically
  verifiable here. A genuinely two-state promise (a pre/post relation across an action) still
  falls to monitor-only and is enforced by construction, not entailed.
