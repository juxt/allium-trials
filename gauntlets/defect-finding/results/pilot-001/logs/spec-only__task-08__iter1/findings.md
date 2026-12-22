# Findings

I found no bugs I'm confident of.

## one-holder-per-term
The coordinator keeps `term` in a `TransactionalStore`, which survives a crash. It increments `term` on every `hand-over` and sends the grant in the same action. `holder` lives in volatile `Memory`, so a crash clears it. The coordinator can't restart, because it isn't `Recoverable`. Even if it did restart, the next hand-over would still take a fresh term. No term is granted twice.

## terms-never-go-back
The register applies a write only if `t + 0 >= highest`, and it then sets `highest := t`. `highest` lives in a transactional store, so it survives a register crash. The applied sequence is therefore non-decreasing in term. This holds under message loss. A deposed node's later writes are refused.

## Possible concern: not a bug
The `hand-over` action sends `granted(n, term)` in the same action that sets `term := term + 1`. If the right-hand side reads the pre-state value, the grant carries the old term. Terms would still be distinct and increasing, so neither guarantee breaks.
