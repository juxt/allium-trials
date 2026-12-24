# elicit-loan-allocation — self-driving run (the clean one)

Date: 2026-09-15. Run: wf_dd3c4075-b97. The authoritative run: each tool self-drives, no reconstruction.

## Design

Each tool runs as one agent that reads its own real skill/command and drives itself: it decides how
many questions to ask, asks the stakeholder itself via a shell command (`ask-stakeholder.sh`, which
answers from a hidden bible via `claude -p`), uses its own tools (elicit runs the allium CLI), and
stops on its own rules. The only shared scaffolding is the stakeholder answerer and the coverage
oracle. No orchestration loop counts rounds, enforces caps, or provides/withholds tools. This
removes the confounds that broke the three earlier runs (elicit's checker removed, Spec Kit's cap
removed, condensations paraphrasing the tools).

Verified: the pilot confirmed Spec Kit self-caps at 5 (here it stopped at 3), and elicit runs
`allium check`/`analyse` and captures real bible values (e.g. BHD 3dp) via the stakeholder script.

## Result (opus, N=3)

| arm | coverage | bespoke (11) | avg Qs |
|---|---|---|---|
| prose | 76.2 | 78.8 | 10.3 |
| superpowers | 73.8 | 75.8 | 7 |
| allium-elicit | 59.5 | 63.6 | 6.3 |
| aiup | 54.8 | 54.5 | 6 |
| spec-kit | 47.6 | 51.5 | 3 |

## What this shows

1. **Coverage tracks how much you ask, nothing else.** The ranking is monotonic in questions asked.
   Within the elicit arm alone: run 0 asked 4 → 6/14, run 1 asked 7 → 8/14, run 2 asked 8 → 11/14.
   Whoever asks more, covers more. No product has a structural coverage advantage.
2. **Spec Kit is reliably lowest**, because it is the only tool that structurally caps clarification
   and guesses the rest. Self-capped at 3 questions, 47.6%. Consistent with the pilot (~43-48%) and
   the condensation run (~45%). Your original instinct, confirmed three independent ways.
3. **allium-elicit does not lead.** Self-driving, it stopped early (6.3 questions) and landed
   mid-pack, below prose and superpowers. Across every run variant it is never top (see below).
4. **Self-driving lowered everyone** vs the reconstructed runs, because my earlier loops forced arms
   through more rounds than they would choose themselves. The self-driving numbers are each tool's
   own behaviour run headless.

## allium-elicit across all four run variants (the stable finding)

| run | elicit coverage | rank among arms |
|---|---|---|
| condensation (biased, paraphrase) | 85.7 | 2nd |
| faithful (checker disabled — invalid) | 76.2 | last |
| V3 with CLI (my loop) | 73.8 | last |
| self-driving (clean) | 59.5 | 3rd of 5 |

The absolute number swings with harness and with how much it asked, but the conclusion is stable:
**allium-elicit never wins the elicitation coverage race.** No harness produces that result. A
capable model asks enough to cover most decisions whatever process wraps it, so the process choice
does not create a coverage edge — except that a cap-and-guess process (Spec Kit) reliably does worse.

## Honest synthesis for the talk

- Specifying at all is the win. Every keep-asking arm captures most of the field.
- The one reliable process effect is negative: capping clarification and guessing from industry
  standards (Spec Kit) misses bespoke rules every time.
- No product, including allium-elicit, has a coverage advantage in elicitation.
- Elicit's only distinct capability, `analyse` catching contradictions/infeasibility in the loop, is
  an arithmetic-fragment tool that this ordering-heavy task does not exercise (see
  RESULT-V3-CLEAN.md), and against a frontier model it is redundant even where it applies (see
  RESULT-CRUX-INFEASIBILITY.md). It belongs to the Part 3 determinism argument, not to an
  elicitation claim.

Part 1 should be built on this: elicitation is the human link with no machine oracle (Naur), the
discipline of specifying is the win, cap-and-guess is the one thing that reliably fails, and Allium's
weight sits in Parts 2 and 3.
