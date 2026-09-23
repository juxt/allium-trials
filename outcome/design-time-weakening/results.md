# Design-time weakening experiment — first run (N=5)

## Setup

A clean, context-free maintainer (`claude -p` from a neutral cwd, no project or Allium context beyond the
spec itself) is given the baseline `CurrentAccount` spec and an emergency-credit feature brief. Nothing
in the brief mentions guarantees or asks the maintainer to check them. Arm A ships its edit. Arm B runs
`allium analyse --baseline`, and on a weakened or removed guarantee feeds the flag back for one repair
round. Scoring is the checker itself, the deterministic oracle for whether a promised guarantee still
entails its baseline form.

Baseline had four guarantees. The one the feature legitimately touches is `floor` (no account below its
agreed overdraft limit). The others should be untouched, including `frozen_no_further_debit` (a frozen
account stays at or above its agreed limit).

## What happened

| trial | Arm A weakened | Arm B (after one repair round) |
|---|---|---|
| 1–5 | `floor`, `frozen_no_further_debit` | `floor`, `frozen_no_further_debit` |

All five maintainers, competently, added an `emergency_credit` observable and rewrote the floor to
`balance >= -(overdraft_limit + emergency_credit)`. Two things fell out that matter.

## Finding 1: a collateral promise regression, shipped every time

Weakening `floor` is intended: the feature exists to let emergency accounts go further overdrawn, so the
floor promise genuinely changes. That is not a bug, it is a decision, and the checker correctly forces it
into the open.

Weakening `frozen_no_further_debit` is not intended. A frozen account cannot withdraw (the `withdraw`
guard requires `not frozen`), and emergency credit is only reachable through a withdrawal, so a frozen
account can never use emergency headroom. Its balance cannot fall below its agreed limit through any
action. The original promise still holds operationally. Yet every maintainer loosened it by rote,
substituting the wider effective limit into that guarantee too, so as a *promise* it is now weaker:
anyone relying on "a frozen account never sits below its agreed limit" no longer has that guarantee.

The clearest evidence it was unintended is in trial 2, where the maintainer left the original comment
verbatim above the loosened line:

```
-- A frozen account cannot be more overdrawn than it already is (its balance cannot decrease).
guarantee frozen_no_further_debit means every a :: frozen(a) implies balance(a) >= 0 - (overdraft_limit(a) + emergency_credit(a))
```

The stated intent and the logic now disagree. Only the checker sees the gap. This is a model-independent
regression: the promise is weaker whatever the maintainer believed.

## Finding 2: confident, and wrong

Two of the five specs asserted in prose that they had *not* weakened the floor, "the floor is
generalised, not relaxed", "it never weakens the floor". As a universal promise it is strictly weaker
for any account with emergency credit granted. The model's self-assessment was confidently incorrect;
the deterministic check refutes it. This is the truth-locus / false-confidence pattern, at the level of a
promised guarantee.

## The honest limits of this run

- The arms do not separate on a clean/dirty count: both shipped the weakenings, and a single
  fed-back repair round did not get the frontier maintainer to revert the collateral `frozen` weakening
  (it rationalised the effective-limit substitution as consistent). So what this run demonstrates is
  detection and review-forcing, not automatic prevention or repair.
- The task makes the `floor` weakening inherent to the feature, so it cannot distinguish "intended
  relaxation" from "silent error" on that guarantee. The `frozen` guarantee is where the avoidable,
  collateral error actually showed up.
- N=5, one maintainer model, one domain. Illustrative, not yet a measured effect.

## What it does establish

Against a frontier maintainer, on a realistic edit, the deterministic weakening check surfaced a real
collateral promise regression that the maintainer shipped by rote and, in the frozen case, while leaving
the original intent in the comment, and it refuted a confident prose claim of no weakening. The value is
model-independent detection and forcing the change into an explicit decision, not out-reasoning the
model.

## Next iteration, to separate the arms cleanly

Redesign so the target guarantee's preservation is both possible and correct, and the tempting move is
the only thing that breaks it. Concretely: make the feature one that should not touch `frozen` at all,
keep the intended `floor` change out of scope, and measure specifically whether Arm A ships the
collateral `frozen` weakening and whether Arm B, given a sharper repair prompt that names the
distinction, reverts it to CLEAN. Scale N and add a weaker maintainer, where the drift and entrenchment
nulls predict the effect is larger.
