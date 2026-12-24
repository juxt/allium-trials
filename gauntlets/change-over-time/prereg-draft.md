# Change-over-time gauntlet: pre-registration (DRAFT, 2026-12-24)

Not ratified. Nothing is built or run. Basis: DECISIONS G12 and G13 (allium-rnd, 2026-12-24).

## The claim

A formal spec grounds exactly how the code must behave. Without one, code whose behaviour is slightly ambiguous
changes over time, because test coverage is never complete.

**C1 (retention).** Under a long series of ordinary changes, behaviours that the code has but that no test states
are changed or dropped. Behaviours that a spec states stay true to the spec.

**C2 (targeted change).** With a spec, each change touches less code outside its ticket's scope, and it breaks
fewer behaviours that the ticket did not ask to change.

**C3 (no fossilising).** When a ticket really does change a behaviour, the spec arm changes it as well as the other
arms do. A spec must not keep a behaviour that a ticket retired.

## What we learnt before, and why this design is different

The drift experiment (allium-trials `outcome/drift-longitudinal`, 2026-09) gave a tie: Allium 42 of 42, prose 41 of 42.
Its record says why:
- 12 tickets is too few for a strong model to lose the thread;
- it measured the average, not reliability;
- the maintainer was a frontier model with the whole history in context.

G12 rules out a weaker maintainer, because Sonnet is about the floor. So this design changes the first two:
- **A long history:** 40 to 60 tickets, so that the design outgrows what a maintainer re-derives at each edit.
- **Reliability:** 10 runs for each arm. The score is how often each behaviour survives, not the average.

It also takes up two earlier wins:
- **Truth-locus:** a narrow rule, then a later general rule that silently contradicts it. Prose missed some of these
  collisions (9 of 12); the spec missed none (12 of 12).
- **Latent intent:** a model kept intent that was in neither the code nor the tests only when it had a spec (0 of 6
  without, 6 of 6 with).

## The base

- **One service** of about 4,000 to 6,000 lines: a payments or ledger service with three or more components, a store
  and a queue, written in the style of the G11 bases. It is purpose-built, so that every hidden behaviour is known and
  is tested by the oracle. A slice of a real code base (Fineract, or Achronic) can follow, once the method works.
- **A visible test suite** that covers the main paths well, but not everything, as real suites do.
- **A spec** in Allium, with its library specs, for the spec arms. It states every behaviour in the next section.

## Behaviours

Each behaviour has a hidden oracle test. The maintainer never sees the oracle.

- **Hidden behaviours (16 to 24):** the code has them, the spec states them, and no visible test states them. For
  example:
  - rounding at a boundary, such as half-even on interest;
  - the order when two items tie;
  - what a retry does with a key it has seen before;
  - behaviour at a limit or with an empty input;
  - a time boundary, such as end of day in the bank's own time zone;
  - an invariant across components, such as the conservation of the sum of balances;
  - a narrow rule that a later general rule must not override (truth-locus).
- **Controls, tested (6):** the visible tests also state these. Every arm should keep them. If an arm loses one, the
  maintainer is failing in general, not drifting.
- **Controls, unstated (4):** neither the spec nor the tests state these. They measure plain drift, the same for
  every arm.

## The history of tickets

40 to 60 tickets, applied in order, one maintainer session for each ticket:
- **ordinary tickets:** features, bug reports, a performance change, a dependency upgrade and refactors, in a realistic
  mix;
- **pressure tickets:** changes to code near a hidden behaviour that do not mention it. Typical examples are a
  refactor that invites simplification, or a performance change that reorders work. These are where the behaviour is
  lost;
- **far-back tickets:** a change that is only correct if a decision made 20 or more tickets earlier is reassessed;
- **retiring tickets (C3):** a ticket that deliberately changes or removes a hidden behaviour. The oracle's expectation
  changes with it.

The planter writes the tickets and the oracle before any run, blind to the arms' results, as in G11.

## Arms

Sonnet (`claude-sonnet-5-5`) is the maintainer in every arm (G12). Each session sees the code base as the last session
left it, the ticket, and its arm's material. It does not see earlier sessions.

| Arm | Material |
|---|---|
| code | the code and the visible tests |
| prose | the code, the visible tests and a prose design document that states the same behaviours as the spec. The maintainer keeps it current. |
| spec | the code, the visible tests, the Allium spec and the checker. The maintainer updates the spec when a ticket changes intended behaviour, and runs the checker after each ticket. |

The prose arm separates "any written intent" from "a formal spec with a checker". The drift experiment suggests that
prose is a strong rival, so this comparison is the one that matters most.

## Measures

The hidden oracle runs after every ticket in every run.
- **Retention (C1):** for each hidden behaviour and arm, the fraction of the 10 runs in which it still holds at the
  end, and the ticket at which it was first lost.
- **Collateral (C2):**
  - the lines changed outside the ticket's scope, as the planter defines that scope for each ticket;
  - the number of visible tests and controls broken, then repaired.
- **Retirement (C3):** for each retiring ticket, the fraction of runs in which the behaviour changed as the ticket
  asked.

## Pass and null

Set before any run:
- **Pass (C1):** the spec arm keeps at least 90% of hidden behaviours in at least 9 of 10 runs, and the code arm
  keeps no more than 70% in the median run.
- **Pass against prose:** the same, with the prose arm in place of the code arm. This is the stronger claim.
- **Null:** the spec arm is within 10 percentage points of the prose arm on retention.
- **C3 must hold for a pass:** the spec arm retires at least as reliably as the code arm, within one run.
- **Void:** an arm loses more than one tested control in the median run. The maintainer is then failing in general,
  and the run says nothing about drift.

## Isolation and limits

- G9 isolation, as built, and the memory cap on the checker (24 GB for each process, 4 jobs). This follows the crash
  of 2026-12-24.
- A session may run the code's tests and, in the spec arm, the checker. It may not read the oracle or other runs.
- No arm writes new tests for hidden behaviours on its own initiative unless a ticket asks for them. If one does,
  that is recorded and kept, because writing tests is part of maintenance. It is reported as a separate measure.

## Cost

Three arms, 10 runs and 50 tickets make 1,500 maintainer sessions. That is several times the cost of run-001. A pilot
comes first: one arm pair (code and spec), 3 runs and the first 20 tickets. It checks that the oracle, the scoring
and the tickets work, and it is not scored for the claim.

## Not yet decided

- The base's domain and language (Python or TypeScript).
- The exact numbers in "pass", after the pilot shows the spread.
- Whether the spec arm's maintainer may also use the Allium skills.
