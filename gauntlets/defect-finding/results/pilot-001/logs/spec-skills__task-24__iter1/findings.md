# Findings

No bugs found.

I checked `spec.allium` with `allium-explore`. I ran it at the default scope, then at 2 loans with numbers up to 4 and runs up to 10 steps. In the wider run both actions (`issue` and `issue-last`) occurred. None of the five `Schedules` guarantees was violated, for the component or for the `Book` composition.

- At the default scope (1 loan, numbers up to 1), `issue` never fires, so that run says nothing about it.
- The two queue prefix guarantees were reported as proved, but only vacuously, because nothing triggered them.
- The checker found no proof for the `Schedules` guarantees, so they hold only within the scope I searched.

I also read the actions by hand:

- `issue` only fires when the outstanding amount is strictly greater than the payment. Each such instalment is positive and at most the payment. The remainder stays positive, so the total never exceeds the principal.
- `issue-last` fires when the payment is at least the outstanding amount. It sends exactly the outstanding amount, which is positive and at most the payment. It then closes the loan, so the total equals the principal.
- The `closed` stage stops any further instalments.
- The instalment numbers and the closing count both use `issued + 1`, so `count-matches` holds.
