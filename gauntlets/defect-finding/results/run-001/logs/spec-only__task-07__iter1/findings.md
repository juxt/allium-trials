# Findings

Both bugs are in `issue-last` in `Servicer` (spec.allium:63-71). That action sends the closing before it increments `issued` and before it sends the final instalment.

## 1. `count-matches` broken: the closing count is one too low

Guarantee: `count-matches`. A closed schedule's count is the number of instalments issued, numbered from one.

Steps:
1. Take a loan with principal 5 and payment 5.
2. `stage` is open and `outstanding` (5) <= `payment` (5), so `issue-last` fires.
3. It sends `scheduled(l, issued(l))` with `issued` still 0, so the closing has count 0.
4. It then sends `due(l, 1, 5)`.
5. The loan now has 1 instalment but a closing with count 0, so `count-matches` fails.

The same happens for any loan. With principal 10 and payment 5, `issue` runs once and `issue-last` then sends the closing with count 1, but 2 instalments exist. The count is always one less than the number of instalments.

## 2. `closes-at-principal` broken: the closing is sent before the last instalment

Guarantee: `closes-at-principal`. Every closing's loan has instalments totalling exactly its principal.

Steps:
1. Take a loan with principal 10 and payment 5.
2. `issue` sends `due(l, 1, 5)`.
3. `issue-last` sends `scheduled(l, 1)` first. At that point the sent instalments total 5, which is not 10.
4. The final `due(l, 2, 5)` is sent only after the closing.

At the moment the closing exists, `total(instalments, c.l) != principal(c.l)`. The guarantee is violated on every prefix of the history that ends between the two sends. The two sends should be swapped, with `issued` incremented first.
