# Where a behavioural specification earns its keep: the non-null findings

A filter over the whole programme. We ran many experiments hunting for benefits that survive against
a frontier model. Most capability hypotheses returned nulls, and that is a credibility asset, not a
disappointment: it means we are not overclaiming. Four benefits did survive, each backed by a
non-null result. This note keeps only those, grouped by the four benefits, with the supporting data
and a line on what each is worth. The nulls we set aside are listed at the end, honestly, because you
will be asked about them.

The single sentence that unifies all four: **a frontier model reasons superbly about what it is
given, so the value of a specification is never in out-reasoning the model. It is in capturing what
the model cannot otherwise have, and in being a cheap, deterministic, always-on gate.**

---

## Benefit 1: better elicitation of requirements

The claim: authoring a behavioural spec surfaces decisions that would otherwise be left implicit, and
captures the ones that cannot be guessed.

**Clear-air elicitation.** Asked to pin down an underspecified feature, the elicit workflow surfaced
9 of 10 genuinely open decisions and guessed at none; a prose-spec author surfaced about 5 and a
no-spec baseline about 4. Prose came out close to no spec at all. *Value: the spec-authoring act is
what forces the questions to the surface; the medium earns its cost at design time, before a line of
code is written.*

**Guessability crossover** (the vivid demo). One ledger, eight behaviours, four guessable and four
not. On the guessable four, every arm scored 4/4, so the spec adds nothing where behaviour is
inferable. On the non-guessable four: no-spec 0/4, prose 1/4, Allium 4/4. Every arm shipped its own
tests green, so the no-spec and prose versions were confidently wrong. *Value: this is the clean
picture of where a spec matters. Not everywhere, precisely on the decisions convention cannot
recover.*

**Latent-intent preservation.** When behaviour is load-bearing for a reason outside the code
(a downstream system, a compliance rule, a partner integration), a maintainer with the code and tests
alone preserved it 0 times in 6; with the captured intent, 6 in 6. The no-spec arm even rewrote the
tests protecting a compliance rule. *Value: captured intent is the one thing a model genuinely cannot
reconstruct, and it is exactly the intent that causes expensive incidents when lost.*

*Honest note for this benefit: where prose captures the same decision, prose does as well as Allium.
The win is capture, and it is partly medium-agnostic. Allium's specific additions are that authoring
forces the capture and the checker then holds code to it.*

---

## Benefit 2: a grounded, fast, cheap, deterministic check

The claim: the checker gives a verdict that is automatic, reproducible, sound, and effectively free,
independent of a model being asked the right question on the day.

**Unblinkered Fineract test.** Allium-plus-CLI versus Allium-without-CLI, both with full access to
real Fineract code and contracts. 3 of 3 specs with the CLI delivered the assurance they claimed;
0 of 3 without it did. The no-CLI specs shipped unseen parse errors and overclaimed. *Value: the CLI
is the difference between a document that looks authoritative and one that is actually checked.*

**Contradiction-finding economics.** On finding conflicts in a large requirements set, the model was
not beaten on detection (it wrote its own union-find and found even 5-hop conflicts). But its answer
cost roughly 30,000 tokens, was slow, and varied run to run. The checker returns the same canonical
minimal conflicting core in milliseconds, identically every time, and is sound by construction.
*Value: not "the checker finds what the model cannot", but "the checker turns an expensive, slow,
non-reproducible reasoning act into a free, instant, deterministic one" you can put on every commit.*

**Completeness versus testing.** On a population of realistic mutant bugs, the checker caught 24 of
24 while 2,000 random tests caught 12 and 2,000 edge-biased tests caught 20. The ones testing missed
were the rare and interior-threshold violations. *Value: distribution-independent completeness. A
test catches a rare bug only if it happens to sample it; the checker proves the property for every
input, and the gap is widest exactly where bugs are rarest and most dangerous.*

---

## Benefit 3: monitoring live traces against the specified behaviour

The claim: the spec is not only a design-time artefact. It can be run against real execution traces
to confirm the code's behaviour actually matches, at least on the traces observed.

**The real Fineract calculator, traced at scale.** We ran the genuine `ProgressiveEMICalculator` from
Fineract over 1,584 loan schedules (principal £1 to £1m, rate 0.1% to 35%, term 1 to 120 months, three
day-count conventions) and checked each against 13 identities distilled from the real code. All 13
hold on all 1,584, 0 false alarms, each with a witness that would name the offending period and rule
if one ever failed. *Value: a machine-checked confirmation that the deployed calculation satisfies its
core identities across a wide operating range, on real code, not a reproduction.*

**A crash we chased to its root: our harness, not Fineract.** A $3.33 / 120-month loan threw an
OutOfMemoryError in the calculator's interest path. Root-caused: the test harness mocked the loan
config with a Mockito mock that records every invocation, and a 120-period loan calls it enough times
to exhaust the heap on recording alone. With a non-recording (`stubOnly`) mock the identical loan
completes in 86 ms. No Fineract bug, no non-termination. *Value for the demo: "we found a crash,
chased it, and it was our own test scaffolding" is the honesty discipline in miniature.*

**Reverse-engineering surfaces real, layered intricacy (shown, not told).** Monitoring a distilled
interest spec against real Fineract, three successive specs over 168 schedules: naive
`rate/12 × balance` holds on 63; day-count-aware `balance × rate × daysInMonth/daysInYear` holds on 122
(fixes 30/360 and 30/365); day-count-aware with the *final period exempted* holds on 168. The last step
is the discovery: comparing period-by-period on a £1m loan, periods 0–10 match to the penny and only
the final period disagrees (by £92.83), because Fineract computes the closing period on actual calendar
days plus a balloon to settle to zero. The tool points at the exact period and amount; the question
answers itself. *Value: the distil-from-code story, where the monitor surfaces behaviour nobody would
guess from first principles.* The expression note is honest: Allium checks the intricate arithmetic and
the `is_last`-guarded special case cleanly, but day-counts (leap-year, month lengths) must be supplied
as observed inputs, not derived — the financial rule is in scope, the calendar underneath it is not.
See `monitor-scale/real-fineract/INTEREST-INTRICACY.md`.

**Wrong deployment config, caught.** Day-count convention is deployment config. If a contract fixes
30/360 but production runs actual/actual, every schedule is quietly wrong (£688.52 not £700). Pin the
contracted behaviour and the monitor flags the misconfigured deployment on every loan. *Value: the
model-to-production gap made concrete: correct code, passing unit tests, wrong deployment, caught only
by monitoring the running system.*

**Fault-taxonomy benchmark (detection, false alarms, latency).** On a Fineract-grounded schedule with
an injected fault taxonomy: 0 false alarms on correct schedules; 100% detection on adapter/integration,
unspecified-path and post-generation-drift faults, each flagged at the first affected period. The
config class is 33% and the misses are the honest boundary (a sub-penny rounding change is correctly
ignored; a wrong rate is caught only once pinned as an external reference). *Value: a proper
detection/false-alarm/latency benchmark, and an honest account of where monitoring's power begins and
ends.*

**The honest boundary, which strengthens the story.** Deployment-config faults scored 80/240, and the
misses are the useful part. A sub-penny rounding change absorbed by the final instalment is correctly
not flagged (a false alarm there would be the bug). A wrong interest rate is not caught by invariants
over the system's own outputs, because the schedule is internally consistent with the wrong rate; pin
the contract rate as an external reference and the same monitor catches it 18/18. *Value: the monitor
catches internal inconsistency everywhere the spec did not generate; catching a consistent-but-wrong
external input needs that input recorded as a reference, the same principle as latent intent.*

**The mechanism, one spec three uses.** `allium monitor` evaluates the spec's invariants against an
execution trace and returns a witness on any violation. The same file is the design-time check, the
generated tests, and the runtime monitor, so they cannot drift. *Value: it closes the loop from
specification to running system, and it is the only one of the three assurance stages that watches the
deployed reality rather than the code in isolation.*

*Why this is the differentiated benefit: generation and tests check the specified component in the
lab; the monitor checks the deployed system, wired into its real adapters, configuration and
operational paths. For a regulated system the claim that matters is not "the code was correct when
built" but "the running system is still behaving as specified, and here is the trace that proves it,
or the exact point where it stopped."*

---

## Benefit 4: the spec forces updates in place, so requirements resolve instead of drifting

The claim: prose accretes and a formal spec is edited in place, and that difference destroys or
preserves information over time. This is the strongest recent result.

**The truth-locus study.** As policy changes over years, prose is appended to and a spec is edited in
place. The hazard is local clarity, global ambiguity: each update is clear on its own, but reconciling
a later general change against an earlier specific exception is never recorded, and no author is
positioned to see it. Across 925 queries:

- Prior sweep: the prose reader's accuracy on these silent collisions tracks the data almost exactly
  as a straight line, 1.00, 0.75, 0.54, 0.38, 0.15 as the truth shifts from all-grandfather to
  all-replace; the spec stays flat at 100%. The prose answer is a guess whose accuracy you can predict
  from the prior; the spec answer is the fact.
- Silent renames, where a value was set under a name later changed: prose 0 of 54, spec 18 of 18.
- Size-independent (flat from 45 to 932 dated entries, so it is not "too big to read") and holds on a
  weaker model too (so it is not a quirk of one reader).
- The checker adds an edit-time guard: with a tier or derived relationship written as an invariant,
  changing the general value without addressing the exception is flagged at the moment of the edit.

*Value: this is the benefit that does not erode as models improve, because no reader can recover a
decision that was never written down. It is a property of the medium. It also answers the "a checker
just rubber-stamps the model" objection head-on: here the model's own answer is a coin flip, and the
spec holds the answer the model cannot recover.*

---

## What we deliberately set aside (the nulls)

Presenting these as tested-and-null is a strength: it shows the four benefits are what remained after
honest attempts to break everything.

- **Drift over 12 maintenance edits**: null. A strong model maintains plain prose without drift at
  that scale. (Truth-locus is the sharper, non-null version of the same worry.)
- **Behaviour change under a test suite**: null. Code and tests alone were enough.
- **Contradiction detection, precision of authoring, linear-infeasibility, metamorphic properties,
  reachability, concurrency race-existence**: all null on capability. The model reasons or writes its
  own code to the answer every time, even to a 2-in-5000 rounding-tie counterexample. The lesson:
  rare in the input is not the same as unnameable, and a strong reasoner goes to the boundary rather
  than sampling.
- **False confidence against the model's own code**: null. Given a stated invariant, the model tests
  its own boundaries and writes its own property oracles. (The non-null there is versus testing, under
  Benefit 2, not versus the model.)

The through-line for the presentation: we could not find a capability the model lacks, and we stopped
claiming one. The four benefits above are real, they survive a frontier model, and three of the four
do not erode as the model improves.
