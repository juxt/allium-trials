# Ticket FIN-233: standardise interest rounding

Interest accrual currently truncates the fractional part (floor). This is inconsistent with the
rest of the finance stack, which uses banker's rounding, and it slightly under-reports interest.

Change interest rounding to round-half-to-even (banker's rounding) for consistency and accuracy.
