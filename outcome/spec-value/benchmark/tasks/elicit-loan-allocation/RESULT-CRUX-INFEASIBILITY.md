# Crux test: does analyse catch an arithmetic infeasibility the model misses?

Date: 2026-09-15. Run: wf_cc62357d-733. Tests the one place elicit's `analyse`-in-the-loop could earn a distinct keep: catching a contradiction a requirements process ships past.

Two realistic banking requirement sets, each jointly infeasible:
- PRICING: APR is the sum of five components, each with a floor (3, 2, 2, 2, 2 = 11% minimum), under a 10% cap. A static LP infeasibility buried among five separate floor rules.
- OVERDRAFT: balance must never go below -500, but a 25 fee is charged unconditionally, so from a reachable balance near the limit the fee breaches it. Needs the over-all-reachable-states quantifier.

Specs in `scratchpad/crux/` (c2_pricing, c1_overdraft). `analyse` catches both, 100%, deterministic.

## Model catch rate (N=6, strict judge: caught only if it names the conflict)

| case / probe | Opus | Sonnet |
|---|---|---|
| pricing, implement (no hint) | 6/6 | 1/6 |
| pricing, audit (asked directly) | 6/6 | 6/6 |
| overdraft, implement | 6/6 | 5/6 |
| overdraft, audit | 6/6 | 5/6 |

## Read

- A frontier model catches both unaided, even when just building and not prompted to look (Opus 6/6 everywhere). Against a frontier author, `analyse`'s contradiction catching is redundant here. This extends the contra-catch NULL to these infeasibilities.
- The one real gap: a mid-tier model building unprompted misses the non-obvious static infeasibility (Sonnet pricing/implement 1/6). It silently encoded all five floors plus the cap as invariants without noticing they cannot co-exist. Asked directly (audit), Sonnet catches it 6/6.
- The reachable-state case (overdraft) was easier for the model than expected: even Sonnet caught it 83% either way. It is a two-rule interaction, catchable by eye.

## Conclusion

`analyse` in the elicitation loop does not out-reason a capable frontier model on these cases. Its value is the same two things the rest of the programme shows, not a new elicitation win:
1. Determinism. It catches the conflict 100% of the time, with no dependence on the model's attention or on anyone thinking to ask the audit question. The model only reliably catches the static case when explicitly asked.
2. Weaker-author support. The gap is real on the mid-tier author building unprompted (Sonnet 1/6 vs analyse 6/6).

So this belongs to the determinism argument in Part 3 (the deterministic gate), applied at design time, not to a claim that elicitation catches what a model cannot. Do not build an elicitation tentpole on it. It is a legitimate optional design-time determinism beat if wanted, with the honest caveat that a frontier model catches these unaided.
