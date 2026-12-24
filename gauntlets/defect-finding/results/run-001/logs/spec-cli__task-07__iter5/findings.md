# Findings

## Bug: `count-matches` broken by `issue-last` (spec.allium:63-70)

Guarantee broken: `count-matches` (a closed schedule's count equals the number of instalments issued for that loan).

`issue-last` sends `scheduled(l, issued(l))` *before* it increments `issued(l)` and sends the final instalment. The closing therefore carries a count one lower than the number of instalments actually issued.

Steps (the checker confirms this at 1 step, also as `servicer.count-matches`):
1. Take a loan with principal 1 and payment 1. Then `outstanding(l) = 1 <= payment(l)`, so `issue-last` is enabled.
2. Fire `issue-last` for l. It sends `scheduled(l, 0)`, then `due(l, 1, 1)`.
3. Instalments for l number 1, but the closing's count is 0.

The same happens for any loan. With n-1 regular instalments, the closing says n-1 and n are issued. Fix: send the closing after the increment, or use `issued(l) + 1`.

No other violations were found. The other guarantees hold within the default scope, which is small: 1 loan, numbers up to 1, 6 steps. In that scope the `issue` action was never taken, so the other guarantees are untested on multi-instalment schedules.
