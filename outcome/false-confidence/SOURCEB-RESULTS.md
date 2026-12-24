# Test 4, Source B — checker vs sampling on a mechanical mutant population

2026-09-20. Fully mechanical, non-cherry-picked: 6 guarded linear behaviours × 7 mutation operators
= 42 mutants. Each mutation is injected identically into the Python semantics and the Allium spec.
Three detectors, none used to define ground truth for another. Ground truth = exhaustive integer
grid search for a guard-passing, invariant-violating point. Reproducible: fixed seed, no network,
`_meta/rig.py`.

## Result

| detector | recall on violating mutants (n=24) | false positives on safe mutants (n=18) |
|----------|-----------------------------------|----------------------------------------|
| PBT, 2000 uniform-random samples | 12/24 | n/a |
| PBT, 2000 boundary-biased samples | 20/24 | n/a |
| `allium analyse` (LRA preservation) | **24/24** | **0** |

## What each layer shows

- **Fat bugs (dropped guard, flipped relation): everyone catches them.** Both samplers and the
  checker find these; the violating region is most of the input space.
- **Thin bugs (off-by-one on a guard threshold): naive random testing misses all of them.** 2000
  uniform samples over a 10^6 domain never hit the single violating slice `amt = balance + 1`.
  Uniform recall is 12/24 — it catches exactly the fat half.
- **Boundary-biased testing catches thin bugs only when the boundary is at a coordinate edge.** For
  guards relating two variables, the minimal witness is `balance=0, amt=1` — an edge — so edge
  heuristics find it. Recall climbs to 20/24.
- **When the threshold is a constant deep in the domain, even boundary-biased testing misses.** For
  "minimum balance 100" and "cap 1000," the off-by-one violates only at `balance=100` /
  `used+req=1001` — not a coordinate edge, so edge heuristics never sample it. Those 4 mutants are
  caught by the checker alone.
- **The checker caught all 24 and false-alarmed on none of the 18 safe mutants.** Despite reasoning
  over rationals (LRA), it produced no integer-relaxation false positive on this population.

## The honest reading

The checker's advantage over sampling is real and it is **completeness that does not depend on
guessing the right inputs**. A sampler catches a rare-input violation only if its distribution
happens to cover the violating region; the checker proves the property over all of it. That is the
model-independent core benefit, and it is largest exactly where a violation is rare or sits at an
unguessed interior threshold.

The load-bearing caveat, which Source A must probe: the 4 interior-threshold bugs that boundary
sampling missed are exactly the cases a **spec-aware** tester would cover, because the spec names the
threshold ("minimum balance 100") and a competent tester tests named thresholds. Uniform and
boundary samplers are spec-blind. A frontier model reading the spec is not. So Source B bounds the
benefit against *sampling*; whether it survives against a *frontier model that reads the spec and
writes its own targeted tests* is the separate question Source A answers.
