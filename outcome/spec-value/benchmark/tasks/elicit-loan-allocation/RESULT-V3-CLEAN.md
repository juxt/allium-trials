# elicit-loan-allocation — V3 clean run (elicit with the CLI live, opus, N=3)

Date: 2026-09-15. Run: wf_f4d5cd4a-819. Answers the V3-vs-V4 and tool-access confounds raised after RESULT-FAITHFUL.md.

Elicit arm = the V3 skill (`skills/elicit/SKILL.md`), run as a real tool-using agent with Bash and the v4-capable binary, writing `-- allium: 3` specs and running `check`/`analyse` in the loop. Other arms driven by their real artefacts, no tools (they need none). Same under-specified brief, same cooperative stakeholder, same coverage oracle.

## Coverage of the 14 decisions

| arm | coverage | bespoke (11) | avg Qs | spec length |
|---|---|---|---|---|
| spec-kit | 88.1 | 93.9 | 9 | 22505 |
| prose | 85.7 | 90.9 | 26.7 | 12064 |
| superpowers | 83.3 | 87.9 | 20 | 9552 |
| aiup | 81.0 | 84.8 | 17.3 | 13144 |
| **allium-elicit (V3, CLI live)** | **73.8** | **72.7** | 24.7 | 28854 |

allium-elicit is last, below the V4 crippled run (76.2). Consistent across both runs: elicit does not lead the coverage race, version and tool access do not change that.

## The CLI ran, but analyse did not engage (verified)

- The binary was invoked (314 `allium check`/`analyse` calls across the elicit transcripts). The final specs `check` clean (0 errors).
- Running `analyse` directly on the three produced specs: none gets the `linear-arithmetic tier` coverage line. `analyse`'s contradiction/feasibility proving never engaged.
- Why: this task's rules are ordering and structure (component priority, oldest-first, strict fill, surplus-to-credit), not arithmetic identities. `analyse` reasons over the linear-arithmetic fragment (balances, sums, reserves). The double-entry and balance-sheet demos work because they are arithmetic; loan-allocation is not.
- Independently, `analyse` checks consistency, not completeness. It cannot surface a decision that was never asked about, so it cannot lift coverage even in principle.

## Why elicit scores low here

- It scoped tighter: accrual (#7, #12) and penalty assessment were excluded as "external inputs" to the allocation function. Defensible as scoping, but the bible expects them, so it costs coverage.
- Like every arm, it never asked about the write-off tolerance (#10).
- Its specs are far longer (28.8k vs 9-22k) yet capture fewer of the 14. Length is not coverage.

## Conclusion

Elicitation is not allium-elicit's differentiated strength. The coverage race rewards asking enough, which a capable model does regardless of process, so all arms cluster 74-88%. Elicit's real differentiator, `analyse` catching contradictions and infeasibility in the loop, is an arithmetic-fragment capability that this ordering-heavy task does not exercise, and it addresses consistency not coverage.

To find an elicit-specific win you need an arithmetic-heavy elicitation task where two captured requirements are jointly infeasible and `analyse` catches it while prose does not. Note the standing caveat: a capable model already catches obvious contradictions in prose (the contra-catch NULL), so any win is confined to contradictions that are not locally legible.

## Status of the three runs

- Condensation run (`_archive-condensation-run/`): superseded, biased toward Allium, do not quote.
- Faithful run (`RESULT-FAITHFUL.md`): elicit arm invalid (checker disabled); other arms valid.
- This run: fair for the coverage question. Elicit last. The checker ran but had nothing to prove on this domain.
