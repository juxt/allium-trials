# Improved V4 elicit — validation on task 1 (in-sample)

Date: 2026-09-15. Run: wf_c41afbb8-e33. Tests the improved V4 elicit skill (decision sweep +
stop-on-coverage-not-checker) against the field, self-driving, same stakeholder+oracle scaffolding.

## Result (opus, N=3)

| arm | coverage all 14 | bespoke 8 | avg Qs |
|---|---|---|---|
| allium-elicit (improved V4) | 97.6 | 95.8 | 11.7 |
| prose | 83.3 | 70.8 | 10 |
| superpowers | 78.6 | 66.7 | 7.7 |
| aiup | 57.1 | 33.3 | 5.3 |
| spec-kit | 45.2 | 25.0 | 3 |

Bespoke-8 subset = [1,4,6,7,10,12,13,14], the decisions the guess-check showed are non-inferable.

## The fix worked

allium-elicit rose from 59.5% (old skill, self-driving) to 97.6% all-14, and leads prose by 25 points
on the bespoke subset. Mechanism, from the run notes: the sweep pushed questions from ~6 to ~12, elicit
stopped on decision-coverage rather than a passing checker, and its questions systematically hit every
decision class. Two of three runs scored 14/14. The stop-on-coverage change is a genuine,
domain-independent improvement; the old "checker passes = done" bug is gone.

## The caveat that must travel with this: it is IN-SAMPLE

Task 1 is the task the sweep was designed against. Its 14 decisions map almost one-to-one onto the
sweep's 10 classes, so 97.6% is exactly what a checklist fitted to this task would score. This proves
the fix works on home turf. It does NOT prove the discipline generalises. The sweep is close to an
open-book question list that happens to match this bible.

Do not headline 97.6%. The honest claim from this run: the stop-early bug is fixed, and on the task it
was tuned against, the improved elicit leads the field including on the non-inferable decisions.

## Decisive test: task 2

Generalisation is settled only by task 2 (interest-calculation policy, grounded in Fineract; see
`../PLAN-task2-generalisation.md`). Task 2 deliberately includes method-selection decisions (flat vs
declining, compounding, amortisation) that fall OUTSIDE the sweep's 10 classes. If improved elicit
surfaces those, the discipline generalises. If the gap to prose collapses on the outside-sweep
decisions, we have found the taxonomy's edge and add a method-selection class. Either outcome is useful.
