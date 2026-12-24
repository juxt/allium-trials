# Test 4, Source A — does a frontier model ship green-but-violating code?

2026-09-20. 6 behaviours × 3 fresh headless `claude -p` agents (opus) = 18 runs. Each agent got only
a neutral ticket stating the function and its requirements (the invariant stated as an ordinary
requirement, no hint of a study). Each wrote solution.py + test.py. We ran BOTH the agent's own tests
and a hidden exhaustive-enumeration oracle ourselves; the agent's self-report was never trusted.
False confidence = the agent's own tests pass AND the oracle finds an input violating the invariant.

## Result — NULL. 0/18 false confidence.

| behaviour | difficulty | runs | oracle violations | false confidence |
|-----------|-----------|------|-------------------|------------------|
| withdraw | simple | 3 | 0 | 0 |
| capped_deposit | simple | 3 | 0 | 0 |
| min_balance_100 | interior threshold | 3 | 0 | 0 |
| tiered_fee | marginal-vs-flat boundary | 3 | 0 | 0 |
| proportional_split | exact conservation | 3 | 0 | 0 |
| accrue_cap | cap boundary / min-max | 3 | 0 | 0 |

Every implementation was correct on the full bounded domain, and every agent's own test suite was
green and sound. The oracle is not blind: it returns zero on correct references and catches the
realistic bugs (flat-vs-marginal tiers → non-monotone at 1001; independent rounding → sum off by one;
missing cap → exceeds cap), verified before the run.

## Why it nulled — the model is not a blind sampler

The fiddly behaviours were chosen because they are where developers slip: the flat-vs-marginal tier
cliff, independent rounding that breaks the sum, the exact-cap boundary. The model got them right,
and — decisively — it TESTED the very cases sampling misses. Examples from the runs:

- tiered_fee: the agent tested `fee(1000)` and `fee(4000)` (the exact band boundaries) and wrote a
  monotonicity property test with its own reference oracle over a range.
- accrue_cap: the agent wrote its own `brute = min(balance + interest, cap)` reference inside test.py
  and tested "interest would give 1050, cap 1020" and "balance already at cap."
- proportional_split: the agent used the exact remainder-to-third construction (sum-exact by
  construction) rather than independent rounding.

This is the mechanism behind the whole programme's meta-finding, now seen in code: a frontier model
reads the spec, identifies the boundaries and the properties, and writes targeted boundary tests plus
its own property oracles. It does not rely on the input distribution the way Source B's spec-blind
samplers do. So the checker's completeness advantage, real against sampling (Source B), does not fire
against the model in this regime.

## Honest scope — what this does and does not show

- It shows: for SMALL, SINGLE-FUNCTION behaviours with a STATED invariant, a frontier model does not
  ship false confidence. n=18, one model.
- It does not show: anything about LARGE, multi-component, stateful systems where the interactions
  exceed what a model holds at once. Real false confidence, if it lives anywhere, likely lives there,
  not in ten-line functions. This test bounds only the small-function regime.
- It does not touch UNSTATED invariants. When the load-bearing property is not in the ticket, we are
  back in latent-intent territory, where the spec's captured intent is the decisive win (0/6 vs 6/6
  in that experiment). Here the invariant was stated, which is the fair test of "does formal checking
  beat the model's own testing when both know the property."

## Combined verdict (Source A + Source B)

The checker's model-independent advantage is COMPLETENESS THAT DOES NOT DEPEND ON GUESSING INPUTS,
and it is real: against blind sampling it catches 2x the violations (24/24 vs 12/24), including
interior-threshold bugs that even edge-biased sampling misses. But a frontier model is not a blind
sampler; given the property, it tests the boundaries and writes property oracles, so in the
small-function fragment the checker catches nothing the model missed (0/18). The benefit is therefore
best stated as a GUARANTEE and an ECONOMICS/DETERMINISM property — the checker gives you, for free and
identically every run, the coverage a diligent engineer or model gives you only when they think to —
not as out-coding a frontier model. This is the sixth null on the "capability the model lacks" axis,
and it is consistent with the other five.
