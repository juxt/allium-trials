# Findings

## Bug 1: `no-empty-instalment` broken (zero-amount final instalment)

**Guarantee broken:** `Schedules.no-empty-instalment` (every instalment has `m > 0`).

**Cause:** `issue` is enabled when `outstanding(l) >= payment(l)`, including equality. When equal, it sends a full
payment and leaves `outstanding = 0` but `stage = open`. `issue-last` (guard `outstanding <= payment`) is then still
enabled and sends `due(l, n, 0)`, an empty instalment, before closing.

**Run** (loan l1, principal 1, payment 1; confirmed by `allium-explore`, 2 steps):
1. `issue(l1)`: sends `due(l1, 1, 1)`; outstanding 1→0, stage stays `open`.
2. `issue-last(l1)`: sends `due(l1, 2, 0)`; closes and sends `scheduled(l1, 2)`.

The schedule contains a zero instalment. This also makes the closing count include a pointless extra instalment.
The same happens for any principal that is an exact multiple of the payment.

**Fix:** make the guards disjoint (`issue` when `outstanding > payment`), or close the loan in `issue` when it reaches 0.

No other guarantee was violated within the scope searched (2 loans, numbers up to 3, 8 steps). These were not proved for every size.
