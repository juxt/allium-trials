# Task 2 bias check — the decisions are genuinely bespoke

Date: 2026-09-15. Run: wf_edc10d84-b15. Verifies task 2 (loan-schedule) before the comparison run.

## Result: sound, no contamination

Guess-without-asking coverage: opus 44.3%, sonnet 41.4%. Similar to task 1; task 2 has a few more
inferable decisions but a solid bespoke core.

## Per-decision guess success (correct out of 10, opus+sonnet)

| # | decision | correct/10 | class |
|---|---|---|---|
| 1 | interest method (declining) | 6 | inferable |
| 2 | amortisation (equal principal) | 0 | BESPOKE, OUTSIDE sweep |
| 3 | day-count 30/360 | 4 | borderline |
| 4 | accrual once per period | 10 | inferable |
| 5 | stub interest from disbursement | 0 | BESPOKE |
| 6 | currency KES | 0 | WEAK (label-only; 2dp is inferable, KES immaterial to maths) |
| 7 | whole-shilling instalment rounding | 0 | BESPOKE |
| 8 | interest rounded first, principal remainder | 10 | inferable |
| 9 | closes to zero | 10 | inferable |
| 10 | Rule of 78 rebate | 0 | BESPOKE, OUTSIDE sweep |
| 11 | partial prepay: re-amortise fixed term | 0 | BESPOKE, OUTSIDE sweep |
| 12 | reject zero/negative | 10 | inferable |
| 13 | first due = disbursement + 1 month | 10 | inferable |
| 14 | APR disclosed actual/365 despite 30/360 accrual | 0 | BESPOKE |

## Scored bespoke subset

Empirically bespoke (<=3/10): [2, 5, 6, 7, 10, 11, 14]. Drop #6 as weak (label-only, immaterial to the
maths), giving the material bespoke subset **[2, 5, 7, 10, 11, 14]**. Optionally include #3 (borderline
4/10) as a partial-credit decision.

The three OUTSIDE-sweep bespoke decisions are #2, #10, #11. Whether the improved elicit surfaces these,
which its ten-class checklist does not name, is the crux of the generalisation test.

## Design-label corrections (the guess-check catching my mislabels, as on task 1)

- #4 and #8 designed as bespoke, empirically inferable (10/10). They become inferable anchors.
- #6 bespoke only by currency label; materially inferable. Dropped from the scored subset.
- #3 borderline, not the clean bespoke I intended.

The bespoke core that carries the test is #2, #5, #7, #10, #11, #14, six genuinely non-inferable
decisions, three of them outside the sweep. That is enough to make the generalisation test meaningful.
