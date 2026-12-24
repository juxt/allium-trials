# Findings

## 1. `issued` is a single global counter, so `count-matches` breaks (and numbering isn't per loan)

**Guarantee broken:** `count-matches`. A closed schedule's count is the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` takes no loan parameter. Unlike `outstanding(l)` and `stage(l)`, it is shared across all loans. Both `issue` and `issue-last` increment it. `issue-last` then sends `scheduled(l, issued)` and numbers the instalment `due(l, issued, ...)` from that shared value.

**Sequence:**
1. Two loans, A and B, each with principal = 1 and payment = 1.
2. `issue-last(A)` runs, because `outstanding(A) = 1 <= payment = 1`. `issued` becomes 1. It sends `due(A, 1, 1)` and `scheduled(A, 1)`. This is fine.
3. `issue-last(B)` runs. `issued` becomes 2. It sends `due(B, 2, 1)` and `scheduled(B, 2)`.
4. `instalments-of(instalments, B) |> count` is 1, but the closing says `count == 2`. `count-matches` is violated.

B's instalment is also numbered 2, not 1, so the "numbered from one" requirement fails too.

**Fix:** Make the counter per loan: `state issued(l : Loan) : Natural := 0`, and use `issued(l)` everywhere.

## Other guarantees

I checked the following and found no violation:
- `never-beyond-principal`
- `closes-at-principal`
- `no-instalment-above-payment`
- `no-empty-instalment`

The guards of `issue` and `issue-last` are mutually exclusive and exhaustive while a loan is open. The `issue` guard has a redundant clause, `outstanding(l) > payment(l) and outstanding(l) >= payment(l)`, which is harmless.
