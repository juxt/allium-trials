# Brief — Test 2: precision defeats vagueness (formal vs prose)

## The claim
Writing a formal spec FORCES the author to decide the edge cases (the checker will not accept a
partial/vague rule); writing prose lets the author look complete while leaving the edges implicit.
Those forced decisions then transmit to the implementation, so code built from the formal spec is
correct on the edge cases while code built from the prose spec is where the implementer guesses —
and sometimes guesses wrong.

## Relationship to prior work
This carries the elicit-clear-air finding (a spec surfaces ~9/10 underspecified decisions vs prose
~5) one step further: from "the formal spec surfaces the decision" to "the surfaced decision lands
as correct behaviour in the finished code." It is the pay-off half of that result.

## Why it is fair (no hand-crafted bad prose)
We do NOT write a deliberately vague prose spec. A capable model writes BOTH specs from the same
underlying requirement — a prose spec as a competent engineer would, and an Allium spec. The point
is that the AUTHORING PROCESS differs: the Allium author is forced by the checker to make the edge
cases total and consistent; the prose author is not, and (like a real engineer under time pressure)
tends to leave them implicit. We measure what each process produces, not a straw-man doc.

## Vehicle
The loan-ledger, one edge-case-rich behaviour. Candidate: early settlement / payment waterfall,
whose edge cases are genuine and not obvious from a one-line ask:
  - payment (plus discount) exceeds balance: refund the excess vs absorb vs reject?
  - discount alone exceeds balance: floor at zero vs go negative?
  - zero or negative payment?
  - already-closed / zero-balance loan?
  - rounding of a split that doesn't divide evenly?
The one-line requirement mentions none of these; a correct implementation must decide all of them.

## Procedure
1. **Author.** Model A writes `spec.md` (prose) from the requirement. Model B writes `spec.allium`
   from the same requirement and must get it analysing clean (the checker forces total, consistent
   rules). Record, per spec, how many of the edge cases it explicitly decides (the elicit measure).
2. **Implement.** A fresh implementer builds code from each spec (+ the existing ledger + a pinned
   API), with no access to the other spec or to the hidden oracle.
3. **Grade.** A hidden oracle tests each edge case against the intended (pre-registered) resolution.

## Arms and measure
- **prose-spec** (code built from the model-authored prose spec)
- **allium-spec** (code built from the model-authored Allium spec)
- optional **no-spec** control (code built from the one-line requirement alone) to anchor the baseline.
- Primary measure: **edge-case correctness** in the finished code — of the ~6 edge cases, how many
  are resolved the intended way. Report per edge case and total, N runs each.
- Secondary: edge-cases-decided-at-authoring per spec (does formal force more decisions than prose),
  linking authoring precision to code correctness.

## Pre-registered prediction
The Allium-spec code resolves more edge cases correctly, because the spec pinned them; the prose-spec
code is correct on the cases the prose happened to mention and scatters on the ones it left vague.
The no-spec control scatters most.

## Honest scope / threats
- A frontier authoring model may write careful, complete prose too, narrowing the gap. Then the
  honest finding is "formality forces precision, a diligent prose author can match it" — measure the
  RATE at which each process leaves edges undecided rather than assuming prose is vague.
- The "intended resolution" of each edge case is pre-registered (ours to define) and must be defensible
  as the reasonable business answer, not a gotcha; the oracle tests those.
- Edge cases must be genuine (a competent engineer could reasonably miss them from the one-liner), or
  the test is unfair to prose.
