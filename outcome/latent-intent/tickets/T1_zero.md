# Ticket PERF-412: skip no-op accrual postings

Profiling shows the journal fills with accrual postings that have a zero interest amount (they
happen on tiny balances). A zero-amount accrual does nothing to the balance and just clutters the
journal and slows reporting queries.

Change `accrue_interest` so it does NOT create a posting when the computed interest is zero.
