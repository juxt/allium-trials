# Findings

I found no bugs in `spec.allium` that I'm confident of.

Each guarantee in `Schedules` holds, by these arguments:

- **Complementary guards.** `issue` fires only when `outstanding > payment`. `issue-last` fires only when `payment >= outstanding`. Exactly one applies to any open loan, and neither applies once the loan is closed.
- **`outstanding` stays positive while a loan is open.** It starts at `principal`, which is above 0. `issue` leaves `outstanding - payment`, which is above 0. `issue-last` sets it to 0 and closes the loan in the same step.
- **`no-empty-instalment`.** `issue` sends `payment`, which is above 0. `issue-last` sends `outstanding`, which is above 0 while the loan is open.
- **`no-instalment-above-payment`.** `issue` sends exactly `payment`. `issue-last` sends `outstanding`, which is at most `payment` by its guard.
- **`never-beyond-principal` and `closes-at-principal`.** `principal - outstanding` always equals the sum of the instalments sent for the loan. The final instalment equals the remaining `outstanding`, so the total ends exactly at `principal`.
- **`count-matches`.** `issued` increments once per instalment, and the closing carries `issued + 1`, which includes the final instalment. Nothing can be sent after the closing, because the loan is closed.
