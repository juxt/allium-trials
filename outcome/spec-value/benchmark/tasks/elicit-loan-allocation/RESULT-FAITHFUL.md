# elicit-loan-allocation — FAITHFUL result (real artefacts, opus author, N=3)

Date: 2026-09-15. Run: wf_f5c49844-06a. Supersedes the condensation run in `_archive-condensation-run/`.

## CRITICAL CORRECTION (2026-09-15, later same day)

**The allium-elicit arm number in this run is INVALID and must not be quoted.** The V4 elicit
skill's central mechanism is `allium analyse` run in the loop (catch `CONTRADICTORY`, take the
minimal conflicting core back to the stakeholder, catch infeasible requirements). This harness gave
the elicit agent the skill TEXT but no Bash and no `allium` binary, so it could not run `allium
analyse` at all. The one arm built around a checker ran with its checker disabled, while the
conversational arms (prose, spec-kit, superpowers, aiup) — which need no tool — ran at full
strength. The comparison is therefore unfair to elicit on this axis.

V3 vs V4: V3 elicit treats the checker as optional ("run `allium check` if the CLI is available"),
V4 makes it non-optional and central. So a tool-less harness penalises V4 hardest. Any V3-vs-V4
comparison must give both a working v4 binary (`alliumv4`).

The NON-elicit numbers below stand EXCEPT spec-kit — see the second correction.

## CORRECTION 2 (2026-09-15): spec-kit was un-capped, its number is invalid

The spec-kit arm in this run (83.3% coverage) is also not faithful, in the opposite direction to
elicit. Spec Kit's defining behaviour is two hard structural constraints: `/clarify` asks at most
FIVE questions, and `/specify` fills everything else with industry-standard guesses. This harness
gave the agent Spec Kit's prompt TEXT (specify.md, clarify.md) but ran it through the same generic
ask-loop as every other arm, with three rounds and no per-question cap and no guess-from-standards
finalisation. Result: the spec-kit agent asked ~9 questions (real cap is 5) and, per its
transcripts, explicitly asked about currency precision ("what decimal places when a component is
partially paid") and the write-off tolerance ("tolerance/write-off rule ... what is the policy") —
the exact bespoke decisions a capped Spec Kit never reaches. So it captured decisions the real tool
would have guessed, and scored far too high.

The credible spec-kit number is the condensation run's, which encoded the caps: ~45% (3-arm
coverage) to ~63% (E2E pooled). A properly faithful run must enforce the 5-question cap and a
guess-from-standards finalisation.

Root cause, general: pasting a tool's prompt markdown into a generic ask-loop reproduces its words,
not its structural enforcement. This hit two arms in opposite directions — elicit crippled (checker
removed), spec-kit inflated (cap removed). The superpowers/aiup/prose arms are keep-asking processes
with no hard cap to enforce, so their faithful numbers stand: superpowers 90.5, aiup 88.1, prose 81.0.

The honest synthesis: the real divide is cap-and-guess (Spec Kit, loses) vs keep-asking (elicit,
prose, superpowers, aiup, cluster 76-90). Elicit is on the right side of that divide but does not
lead the keep-asking cluster.

What is retracted is treating the elicit number as a fair measure of the V4 elicit skill, and the
spec-kit number as a fair measure of Spec Kit.

Honest caveat carried forward: even with `allium analyse` enabled, elicit's contradiction-catching
only beats a capable model on contradictions/infeasibilities that are NOT locally legible (the
quantifier test). Obvious contradictions get caught in prose too (the contra-catch NULL finding).
The demonstrable elicit edge is narrow but real: analyse catches joint-unsatisfiability and
infeasibility over all reachable states that a model reading prose misses.

Each arm is now driven by the REAL tool artefact, not a hand-written condensation:
allium `elicit/SKILL.md`, Spec Kit `specify.md` + `clarify.md`, Superpowers `brainstorming/SKILL.md`,
AIUP `requirements` + `use-case-spec` skills, plus the unchanged prose baseline. Same vague brief,
same proxy stakeholder (answers what is asked, volunteers nothing), same fixed opus codegen, same
11-scenario oracle. Superpowers given 15 rounds so its one-question-at-a-time discipline is not
starved. AIUP driven through the interview harness (see caveat).

## Headline: the ranking reverses

The packaged tools rose sharply; our two hand-written arms (allium-elicit, prose) fell.

### Coverage (spec vs bible, all 14), opus

| arm | condensation | faithful | delta |
|---|---|---|---|
| superpowers | ~55 | **90.5** | +35.5 |
| aiup | 80.4 | 88.1 | +7.7 |
| spec-kit | 63.5 | 83.3 | +19.8 |
| prose | 89.7 | 81.0 | −8.7 |
| allium-elicit | 84.7 | 76.2 | −8.5 |

Bespoke-only coverage (11 non-inferable), faithful: superpowers 93.9, aiup 93.9, spec-kit 87.9,
prose 84.8, allium-elicit 78.8.

### End-to-end code (11-scenario oracle), opus

| arm | condensation | faithful | delta |
|---|---|---|---|
| aiup | 63.6 | **75.8** | +12.2 |
| superpowers | 42.9 | 72.7 | +29.8 |
| spec-kit | 56.6 | 69.7 | +13.1 |
| allium-elicit | 80.5 | 63.6 | −16.9 |
| prose | 77.8 | 45.5 | −32.3 |

Avg questions asked, faithful: allium-elicit 26, prose 23.7, aiup 21, superpowers 17.7, spec-kit 10.3.

## What this overturns

The condensation run's headline claims are contradicted by the real artefacts:

1. **"allium-elicit ties expert prose and beats every packaged tool."** False. allium-elicit is
   last on coverage and below all three packaged tools on code. The condensations flattered our
   side and caricatured the competitors.
2. **"spec-kit loses decisively (45%)."** The real `specify` + `clarify` templates capture 83.3%
   coverage. Spec Kit does not lose.
3. **"superpowers' low score is genuine under-asking, not a harness artefact."** Wrong. The real
   brainstorming skill with adequate rounds tops coverage at 90.5%. The earlier low score WAS the
   condensation under-representing the skill.

The meta-lesson: injecting condensations into a meta-prompt is not a faithful proxy for invoking a
tool. The bias here ran in Allium's favour. This is why the re-run was necessary.

## Caveats (do not over-read)

- **N=3, and the code metric is noisy.** Prose is the one arm whose artefact was unchanged, yet
  its code score moved 32 points between runs. That is run-to-run variance in the code measure, not
  a real effect. Trust the coverage deltas (more stable; the large ones dwarf the prose wobble)
  over exact code numbers. Bump N before headlining any code figure.
- **AIUP asterisk.** Its `requirements` + `use-case-spec` skills were driven through the interview
  harness, so it interviewed (21 questions). AIUP's real workflow is vision-driven and may
  interview less, which would flatter its top-of-table result here. Faithful-but-approximate.
- **allium-elicit asked the most (26) and captured least of the leaders.** More asking, less
  targeted, under the real skill.
- The condensation E2E pooled uneven, network-damaged cells (n=5–14); this run is clean N=3. Not
  perfectly comparable, but the direction is unambiguous on coverage.

## What still holds, and what Part 1 should now say

This does not contradict the programme's core thesis; it sharpens it. Allium's differentiated value
is not elicitation and not code-gen (the parity findings already said so). It is the verify lineage
(proof + monitor) in Part 3.

So Part 1 should NOT claim allium-elicit wins elicitation. The honest, stronger framing:

- Good elicitation processes exist and they help. The best (superpowers, aiup, spec-kit) reach
  84–94% bespoke coverage here.
- Every one of them still leaves gaps in the bespoke, non-inferable policy. All arms missed
  decisions (e.g. #13 same-day FIFO ordering, #10 the 0.005 BHD write-off tolerance, #8
  credit-vs-prepay). No process closed the gap.
- There is no machine oracle that tells you WHICH decisions you missed. That ceiling is the same
  for every tool. It is Naur: the requirements live in the stakeholder's head and completeness
  cannot be checked by a machine.
- Allium's claim starts after the spec exists.

## Retraction note for the archived run

`_archive-condensation-run/RESULT.md` and `RESULT-E2E.md` contain the superseded condensation
numbers and the three claims retracted above. Keep for provenance; do not quote in the talk.
