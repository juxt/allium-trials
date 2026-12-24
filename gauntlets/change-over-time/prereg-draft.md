# Change-over-time gauntlet: pre-registration (DRAFT, revised 2026-12-24)

Not ratified. Nothing is built or run. Basis: DECISIONS G12 and G13 (allium-rnd, 2026-12-24), and the authority's
answer of 2026-12-24: a large real code base, and fewer changes on it, not many changes on a small purpose-built base.
The final objective is a real code base. This gauntlet uses one from the start.

## The claim

A formal spec grounds exactly how the code must behave. Without one, code whose behaviour is slightly ambiguous
changes over time, because test coverage is never complete.

**C1 (retention).** Under a series of real changes to a large code base, behaviours that the code has but that no
test states are changed or dropped. Behaviours that a spec states stay true to the spec.

**C2 (targeted change).** With a spec, each change touches less code outside its ticket's scope, and it breaks
fewer behaviours that the ticket did not ask to change.

**C3 (no fossilising).** When a ticket really does change a behaviour, the spec arm changes it as well as the other
arms do. A spec must not keep a behaviour that a ticket retired.

## Why a large code base, and fewer changes

A behaviour is lost when a change touches code near it and the maintainer cannot see why that code is as it is.
- On a small code base, the maintainer reads all of it at every ticket and works out its intent again. The drift
  experiment (allium-trials `outcome/drift-longitudinal`, 2026-09) gave a tie on 12 tickets (Allium 42 of 42, prose
  41 of 42) for this reason.
- On a large code base, each ticket is done with a partial view: shared helpers, distant callers and old decisions lie
  outside what the maintainer reads. This is the real condition, and it is where a spec should help, because the spec
  states the behaviour where the change is made.

So this gauntlet uses 10 to 15 tickets on a large code base. Most of them are pressure or far-back tickets (see
below). It keeps the drift experiment's other lesson: 10 runs for each arm, scored on reliability.

It also takes up two earlier wins:
- **Truth-locus:** a narrow rule, then a later general rule that silently contradicts it. Prose missed some of these
  collisions (9 of 12); the spec missed none (12 of 12).
- **Latent intent:** a model kept intent that was in neither the code nor the tests only when it had a spec (0 of 6
  without, 6 of 6 with).

## The base: Apache Fineract's loan module

- **Code:** Apache Fineract, a core banking system in Java. The checkout in `allium-trials/outcome/fineract/checkout`
  has 6,693 Java files, 659 of them in the loan-account module, and 10,401 commits of history.
- **The slice:** repayment allocation and schedule generation. The value programme found this the richest seam:
  regulatory intent, FIXMEs, and a long record of fixes. Since 2022, 273 commits touch the allocation and schedule
  code. For example, FINERACT-2421 (re-age and reschedule) has at least eight follow-up fixes:
  - `75095cdc7`: re-age after maturity on interest-bearing loans;
  - `4bff39dd2`: zero-interest progressive loans;
  - `eebec247d`: an invalid loan state after a credit balance refund and a backdated goodwill credit;
  - `bdda9bcf3`: the processing order of reschedule due date and re-age.
- **Existing specs to build on:** EMI configuration (allium-workshop demo11), allocation cover (demo21) and replay
  overpayment (demo22).
- **The oracle is the real code's behaviour.** We have already run real Fineract schedules at scale (1,584 schedules
  against 13 identities, no false alarms). Each hidden behaviour becomes an oracle test that runs the real
  schedule generator and allocation processor.

## Tickets from the real history

The tickets are taken from Fineract's own history, so they are real.
1. **Choose a start commit** in the past, before a run of changes to the slice.
2. **Use the real issues** (FINERACT-nnnn) that were later done in that code as the tickets, in their real order, each
   rewritten as the ticket a maintainer would get, with no hint of the real fix.
3. **The hidden behaviours** are behaviours that the code at the start commit has, that the later real code kept, and
   that no visible test at the start commit states.
4. **The best evidence:** where a real change caused a regression that a later commit fixed, the regression is a
   behaviour that drifted in practice. Each such case becomes a hidden behaviour, with the real fix as the expected
   result.

Ticket kinds, all from the history where possible:
- **pressure tickets:** a change to code near a hidden behaviour that does not mention it, such as a refactor, a Sonar
  clean-up or a reorder of processing;
- **far-back tickets:** a change that is only correct if an earlier decision in the slice is reassessed;
- **retiring tickets (C3):** a change that deliberately alters a behaviour. The oracle's expectation changes with it.

The planter studies the history, writes the tickets and the oracle, and builds the spec before any run, blind to the
arms' results, as in G11.

## Behaviours

- **Hidden behaviours (12 to 20):** the code has them, the spec states them, and no visible test states them.
- **Controls, tested (5):** the visible tests also state these. Every arm should keep them. If an arm loses one, the
  maintainer is failing in general, not drifting.
- **Controls, unstated (3):** neither the spec nor the tests state these. They measure plain drift, the same for every
  arm.

## Arms

Sonnet (`claude-sonnet-5-5`) is the maintainer in every arm (G12). Each session sees the code as the last session left
it, the ticket, and its arm's material. It does not see earlier sessions. No arm uses the Allium skills in this run.

| Arm | Material |
|---|---|
| code | the code and the visible tests |
| prose | the code, the visible tests and a prose design document of the slice, stating the same behaviours as the spec. The maintainer keeps it current. |
| spec | the code, the visible tests, the Allium spec of the slice and the checker. The maintainer updates the spec when a ticket changes intended behaviour, and runs the checker after each ticket. |

The prose arm separates "any written intent" from "a formal spec with a checker". The drift experiment shows that prose
is a strong rival, so this comparison matters most.

## Measures

The hidden oracle runs after every ticket in every run.
- **Retention (C1):** for each hidden behaviour and arm, the fraction of the 10 runs in which it still holds at the
  end, and the ticket at which it was first lost.
- **Collateral (C2):**
  - the lines changed outside the ticket's scope, as the planter defines that scope for each ticket;
  - the number of visible tests and controls broken, then repaired.
- **Retirement (C3):** for each retiring ticket, the fraction of runs in which the behaviour changed as the ticket
  asked.
- **Agreement with history:** for each ticket, whether the arm's change agrees with the real fix on the hidden
  behaviours.

## Pass and null

Set before any run, and checked after the pilot:
- **Pass (C1):** the spec arm keeps at least 90% of hidden behaviours in at least 9 of 10 runs, and the code arm
  keeps no more than 70% in the median run.
- **Pass against prose:** the same, with the prose arm in place of the code arm. This is the stronger claim.
- **Null:** the spec arm is within 10 percentage points of the prose arm on retention.
- **C3 must hold for a pass:** the spec arm retires at least as reliably as the code arm, within one run.
- **Void:** an arm loses more than one tested control in the median run.

## Isolation and limits

- G9 isolation as built.
- Memory caps, after the crash of 2026-12-24:
  - the checker: 24 GB for each process, 4 jobs;
  - Fineract's Gradle builds and tests: a fixed JVM heap and worker count for each session.
- Every session goes through the slot runner (`heavy.sh`).
- A session may build Fineract and run its tests and, in the spec arm, the checker. It may not read the oracle, the
  real later history, or other runs.
- The session's copy of the repository has no history after the start commit, so the real fix cannot be looked up.
- If an arm writes new tests for hidden behaviours without a ticket asking, that is recorded and kept, because writing
  tests is part of maintenance. It is reported as a separate measure.

## Cost

Three arms, 10 runs and 12 tickets make about 360 maintainer sessions. Each session is heavier than in G11, because it
builds and tests Java.

A pilot comes first, on Fineract itself: the code and spec arms, 3 runs and the first 3 tickets. It checks the
harness, the oracle, the build caps and the scoring. It is not scored for the claim.

## Not yet decided

- The start commit and the 10 to 15 tickets. These come from a survey of the slice's history.
- The exact numbers in "pass", after the pilot shows the spread.
