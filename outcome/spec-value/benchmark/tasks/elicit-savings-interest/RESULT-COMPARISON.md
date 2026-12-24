# Task 3 comparison — does the 12-class sweep generalise? (savings-interest, out-of-sample)

Date: 2026-09-15. Run: wf_2915f38a-b83 (first attempt wf_8ecc3947-f44 died on a session limit; discarded).
The decisive out-of-sample test of the two classes added after task 2 (core method, lifecycle), whose
examples were loan-specific. Savings method/lifecycle decisions share no content with those examples.

## Result (opus, N=3)

| arm | all 14 | bespoke 10 | in-focus method/lifecycle 5 | avg Q |
|---|---|---|---|---|
| allium-elicit (12-class) | 71.4 | 70.0 | 40.0 | 9 |
| aiup | 69.0 | 63.3 | 40.0 | 9.7 |
| prose | 64.3 | 63.3 | 33.3 | 9.7 |
| superpowers | 52.4 | 56.7 | 33.3 | 8.7 |
| spec-kit | 40.5 | 50.0 | 33.3 | 4.7 |

bespoke 10 = [1,2,3,4,5,6,7,8,10,14]; in-focus 5 = [1,2,3,8,10] (all 0/10 in the guess check).

## Honest read: partial generalisation, not the clean win of task 2

1. **The overall discipline transfers.** Elicit leads all-14 (71.4) and bespoke (70) on a third
   independent domain it was not tuned on. Asking across every class until the material decisions are
   settled is a real, transferable edge; that survives.

2. **But the in-focus lead nearly vanishes.** On the method/lifecycle five, elicit scored 40, AIUP
   matched it exactly, everyone else 33.3. This is NOT the decisive lead task 2 showed (where elicit led
   the outside/in-focus column by 20+ points). The classes the task was built to probe did not cleanly
   generalise.

3. **The split within the in-focus five (the real finding):**
   - Method decisions (#1 avg daily balance, #2 daily compounding, #3 quarterly-anniversary posting):
     elicit got these when it asked enough (one run 3/3), but inconsistently across runs. The core-method
     class partly transfers.
   - Lifecycle decisions (#8 dormancy, #10 escheatment): consistently MISSED across runs. The lifecycle
     class, whose examples are loan events (early settlement, prepayment, restructure, default), did not
     prompt elicit to ask about savings lifecycle events (dormancy, escheatment). This is the class that
     failed to generalise.

## Why the lifecycle class failed here (mechanism, honest)

The brief is "build the interest engine, `post_interest(account, period)`". Dormancy and escheatment are
arguably account-lifecycle, not interest-posting, so elicit scoped them out. That is a defensible scoping
call, EXCEPT the sweep's scope-boundary class (class 11) requires every exclusion to be surfaced as a
boundary question for the operator to confirm. Elicit did neither reliably: it neither asked about them
under the lifecycle class nor flagged them as an explicit out-of-scope boundary. So it is a genuine miss,
readable as either a lifecycle-class failure (examples too loan-bound) or a scope-boundary failure.

## What this licenses us to claim, and what it does not

- CLAIM (supported, three domains): the sweep discipline gives elicit a real, transferable edge in overall
  and bespoke decision coverage over prose and every packaged tool.
- DO NOT CLAIM: that the method/lifecycle classes reliably surface out-of-domain method/lifecycle
  decisions. They do not yet. On savings the in-focus lead was marginal and tied with AIUP.
- N=3, marginal differences on the in-focus column; do not over-read the exact numbers.

## The arc, told straight

Task 1: fix validated (in-sample). Task 2: fix generalised on overall/bespoke; found the method/lifecycle
gap. Task 2 v2: closed the gap in-sample. Task 3: the closure did NOT hold out-of-sample for lifecycle.
So the honest story is a discipline that measurably helps and keeps improving, not a solved problem. That
is a stronger, more credible talk than "elicit wins", and it is the truth.

## Next candidates (not yet run)

1. Diagnose the lifecycle miss: was it scope-exclusion (elicit decided dormancy/escheatment out of scope)
   or non-surfacing (never considered)? Read the run-2/run-3 transcripts and the produced specs.
2. If scope-exclusion: strengthen the scope-boundary class so exclusions must be explicit questions, then
   re-run task 3. If non-surfacing: the lifecycle class needs domain-neutral examples, not loan-only.
3. Downstream checkability (still unbuilt): the structural prose-cannot-be-checked advantage.
