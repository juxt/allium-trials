# Findings

No bugs found.

I read the spec and ran `allium-explore spec.allium` at three scopes: the derived default (1 Loan, numbers up to 1, 6 steps), `--size 2 --numbers 3 --steps 8`, and `--scope thorough`. In every run the ten guarantee claims (the five `Schedules` guarantees, each checked on `Book` and on `servicer`) read "no violation within". The two queue claims read "proved, assuming, vacuous: never triggered".

Limits of these results:
- "No violation within" is a bounded search, not a proof. The tool could not prove the guarantees for every size. Its obligations for `issue` and `issue-last` remain open.
- The default run never reached `servicer.issue`, so the guarantees were not exercised on a multi-instalment schedule there. I did not check whether the wider runs reached it.

My own reading agrees with the search. `issue` fires only when outstanding is greater than payment. It pays exactly `payment`, so the remainder stays positive. `issue-last` fires only when payment is at least outstanding. It pays the remainder, which is positive and no larger than payment, and then closes the loan. Instalments therefore sum to exactly the principal. They are never empty and never above the payment. The count equals the number of instalments issued.
