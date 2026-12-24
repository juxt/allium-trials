# Task 3 bias check — savings-interest decisions are strongly bespoke

Date: 2026-09-15. Run: wf_7f4a9135-1f9. Gate before the comparison.

## Result: sound, most bespoke of the three tasks

Guess-without-asking coverage: opus 15.7%, sonnet 12.9% (task 1 ~20/43, task 2 ~44/41). Lower =
more off-distribution.

## Per-decision guess success (correct / 10, opus+sonnet)

| # | decision | correct/10 | in-focus? |
|---|---|---|---|
| 1 | average daily balance | 0 | METHOD |
| 2 | daily compounding | 0 | METHOD |
| 3 | quarterly-anniversary posting | 0 | METHOD |
| 4 | 360 day-count | 0 | control |
| 5 | min balance 1,000 to earn | 0 | control |
| 6 | floor rounding | 1 | control |
| 7 | 15% withholding | 0 | control |
| 8 | dormancy 12mo + fee 5 | 0 | LIFECYCLE |
| 9 | closure pro-rata | 4 | LIFECYCLE (borderline) |
| 10 | escheatment 5yr | 0 | LIFECYCLE |
| 11 | reject/zero-noop | 7 | inferable anchor |
| 12 | half-open periods | 4 | control (borderline) |
| 13 | mid-period rate change | 4 | control (borderline) |
| 14 | output shape | 0 | control |

## Scored subsets for the comparison

- Material bespoke (<=3/10): **[1,2,3,4,5,6,7,8,10,14]**.
- Clean in-focus method/lifecycle (all 0/10, content unlike the sweep's loan examples): **[1,2,3,8,10]**.
  #9 drops from the clean subset at 4/10 but is reported alongside.
- This is the decisive column: if elicit leads on [1,2,3,8,10] here, the expanded 12-class sweep
  generalises, because these decisions are savings method/lifecycle, nothing like the amortisation /
  Rule-of-78 / re-amortisation examples the sweep classes are written with.

No retagging needed; the design intent held. Task is sound.
