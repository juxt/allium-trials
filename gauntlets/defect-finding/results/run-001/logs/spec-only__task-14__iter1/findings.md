# Findings

## 1. `issued` is a single global counter, not per-loan (breaks `count-matches`)

In `Servicer`, `state issued : Natural := 0` takes no loan parameter. The other state fields, `outstanding(l)` and `stage(l)`, are per-loan. Every `issue` and `issue-last` action increments the one shared counter. It is used both as the instalment number and as the `count` in `scheduled(l, issued)`.

**Guarantee broken:** `count-matches`. Its comment says "A closed schedule's count is the number of instalments it issued, numbered from one."

**Steps:**
1. Create loans A and B, each with principal 1 and payment 1.
2. Run `issue-last(A)`. `issued` becomes 1. The servicer sends `due(A, 1, 1)` and `scheduled(A, 1)`. A has 1 instalment, so this is correct.
3. Run `issue-last(B)`. `issued` becomes 2. The servicer sends `due(B, 2, 1)` and `scheduled(B, 2)`.
4. B has exactly one instalment, but its closing says `count == 2`. `count-matches` is violated. B's instalment is also numbered 2 instead of 1.

The same thing happens with interleaving. If A is issued an instalment before B's first one, B's numbering starts above 1.

**Fix:** make `issued` per-loan, as `issued(l)`.

## Checked and found sound
- `never-beyond-principal` and `closes-at-principal` hold. Non-final instalments subtract `payment` from `outstanding`, and the last instalment sends exactly the remaining `outstanding`.
- `no-instalment-above-payment` holds. The last instalment is sent only when `outstanding <= payment`.
- `no-empty-instalment` holds. `outstanding` is always greater than 0 while the stage is open, because `principal > 0` and `issue` fires only when `outstanding > payment`.
- The `issue` guard has a redundant clause (`>=` after `>`). That is harmless.
