# Findings

No bugs found in `spec.allium`.

Each guarantee of `Schedules` holds in every run of `Servicer`/`Book`:

- **never-beyond-principal and closes-at-principal.** `outstanding` starts at `principal` and falls by exactly each amount sent. `issue` fires only when `outstanding > payment`, so `outstanding` stays above 0. `issue-last` fires only when `payment >= outstanding`. It sends exactly `outstanding` and sets it to 0. The stage then becomes `closed`, so nothing more is sent for that loan. The total sent is therefore always at most `principal`, and equals `principal` whenever a closing is sent.
- **no-instalment-above-payment.** `issue` sends `payment`. `issue-last` sends `outstanding`, which is at most `payment`.
- **no-empty-instalment.** `payment > 0`, and `outstanding > 0` while the stage is open. Both are positive by the `filter` on the givens and by the invariant above.
- **count-matches.** `issued` increments with every instalment sent. The closing carries `issued + 1`, which counts the final instalment. Nothing is sent for a closed loan, so the count equals the number of instalments for that loan.
