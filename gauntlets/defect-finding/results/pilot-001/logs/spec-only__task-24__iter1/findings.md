# Findings

No bugs found in `spec.allium`. I checked each guarantee of `Schedules` against `Servicer`:

- **Guards:** `issue` fires only when `outstanding > payment`. `issue-last` fires only when `payment >= outstanding`. Exactly one of them applies to any open loan.
- **never-beyond-principal and closes-at-principal:** `issue` leaves `outstanding` strictly positive. `issue-last` sends exactly `outstanding` and then closes the loan. Instalments therefore sum to the principal, and nothing is sent after closing.
- **no-instalment-above-payment:** `issue` sends `payment`. `issue-last` sends `outstanding`, which is at most `payment`.
- **no-empty-instalment:** `outstanding` is always positive while the loan is open, and `payment` is positive by its filter.
- **count-matches:** `issued` increments with every instalment, and `scheduled` carries `issued + 1`. That equals the number of instalments sent for the loan, numbered from one.
- **Natural subtraction:** `outstanding - payment` is guarded by `outstanding > payment`, so it cannot underflow.
