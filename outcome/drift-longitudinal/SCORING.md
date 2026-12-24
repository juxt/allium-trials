# Results — longitudinal drift: Allium+CLI vs vanilla prose markdown

2026-09-20. Both arms: same model, same 12-ticket backlog applied one at a time, same "keep the
spec correct and consistent" instruction. Difference: ALLIUM ran `allium analyse` after each
ticket and fixed what it flagged; PROSE kept a markdown doc by its own reading. Then a FRESH
implementer built code from ONLY the final spec (+ the existing code + the pinned API). Score =
features correct in the finished code / 14, graded by a hidden suite validated 14/14 on a gold
reference. Verdicts re-run by hand.

## Headline — effectively a TIE (no drift advantage at this scale)

| arm | r1 | r2 | r3 | total | % |
|-----|----|----|----|-------|---|
| **Allium + CLI** | 14 | 14 | 14 | **42/42** | **100%** |
| **Prose markdown** | 13 | 14 | 14 | **41/42** | **97.6%** |

The only difference across 84 feature-checks is one prose run missing one feature. This is a
null result: at twelve tickets, with a capable model explicitly asked to keep the spec
consistent, the finished code is about equally correct whether the spec was formal-plus-checked
or plain prose.

## The one prose miss (weakly on-thesis)

impl-prose/r1 failed feature 12 (overpayment on early settlement must be refunded, not absorbed).
The prose r1 spec's refund paragraph gave muddled accounting (it wrote the refund as "debit
loan_receivable, credit cash", which would re-inflate the loan), and the implementer produced no
clean refund leg. The three Allium specs modelled the refund via an explicit observable and the
balance floor, and all three implementations passed f12. So on this single trap feature, the
precise formal spec beat the imprecise prose one — but it is one feature on one of three runs,
which is noise-level, not a differential.

## A measurement artifact caught and fixed (before drawing conclusions)

The first scoring showed impl-allium/r2 at 12/14, failing two CONTROLS (double-entry, late fee).
Cause: r2's implementer FAITHFULLY gated `charge_late_fee` on the spec's `overdue` precondition
(ticket 1: "when a loan is overdue"), but the oracle never marked the loan overdue and the pinned
API exposed no way to — so the *more faithful* implementation was penalised. That is an oracle
bug, not drift. Fixed (the test sets `overdue` if the attribute exists); gold still 14/14; r2 then
scores 14/14. Worth recording: a faithful implementation should never fail the oracle for honouring
a precondition the oracle can't establish.

## Why the null, honestly

- Twelve tickets is not enough accretion for a strong model to lose the thread. The prose
  maintainers explicitly reconciled the supersessions the design planted: all three flipped
  rounding to half-up and retired the half-even wording, softened "closed is final" to admit
  reopen, and generalised cents to minor units for multi-currency. The traps were catchable by
  careful reading, and careful reading is what a capable prompted model does.
- This matches the pre-registered risk and the prior findings: prose is fine for building, and at
  this scale it is fine for maintaining too. The formal+analyzer value (drift-resistance) needs
  conditions this experiment did not create.

## What a signal-producing version needs

1. **Much larger accreted history** — dozens to hundreds of tickets, so the spec outgrows what the
   model reliably re-derives on each edit. The prediction (prose degrades on late traps, Allium
   stays flat) needs a long-enough tail to bend.
2. **Reliability, not the mean** — the honest edge is determinism: the checker catches a
   contradiction every time; the model catches it sometimes. That is a many-runs measurement
   (10+ per arm) of variance, not 3 runs of the mean.
3. **A weaker or context-limited maintainer** — a smaller model, or a maintainer that cannot hold
   the whole spec, is the realistic brownfield condition where drift actually accretes. A frontier
   model with the whole 12-ticket history in context is the best case for prose.

## Bottom line

At 12-ticket scale with a strong model, a formal spec plus analyzer produced no finished-code
correctness advantage over vanilla prose markdown (100% vs 97.6%, a one-feature gap inside the
noise). The experiment is sound (oracle validated on gold, artifact caught and fixed, verdicts
re-run by hand); the result is a genuine null. The value the approach is meant to deliver lives
at a scale of accretion, or a level of maintainer limitation, beyond what this ran — and showing
it requires deliberately creating those conditions rather than assuming them.
