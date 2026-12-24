# Metamorphic and reachability premise probes: two more nulls, one sharp lesson

2026-09-21. Cheap premise probes (no full build) of two capability hypotheses, run after the
concurrency test failed. Both null. Together they sharpen the reason the whole capability hunt keeps
nulling.

## Reachability (reachability_probe.py)

Can a model decide reachability of a state in an irregular transition system, and find the path?
Adversarial graphs: sparse, long narrow paths, and unreachable "trap" targets that HAVE incoming
edges (from other unreachable nodes) so "nothing points to it" is not a shortcut.

| N | reachable target | unreachable target |
|---|---|---|
| 20 | found valid path (depth 6) | correctly unreachable |
| 40 | found valid path (depth 15) | correctly unreachable |
| 80 | found valid path (depth 13) | correctly unreachable |

Correct on all, by pure reasoning, no tools. The model does the traversal reliably to N=80. It only
breaks at sizes where the test stops being fair (too large to read), and the checker has its own
scale walls there too.

## Metamorphic / commutativity (metamorphic_probe.py)

Does A-then-B equal B-then-A for every starting balance, and if not, find the counterexample?
Banking ops (capped deposit, floored withdrawal, half-up interest, fee). Ground truth by
enumeration. The key case was engineered narrow.

| Operation pair | balances where they differ (of 5001) | model verdict |
|---|---|---|
| two capped deposits, same cap | 0 (commute) | commute ✓ |
| capped deposit + floored withdrawal | 5001 | non-commute, valid ce ✓ |
| two capped deposits, different caps | 5000 | non-commute, valid ce ✓ |
| interest 5% then interest 3% | 1673 | non-commute, valid ce ✓ |
| **tiny interest 0.03% + £1 fee** | **2** | **non-commute, ce = b=1667 exactly ✓** |
| interest 2.45% twice | 0 (commute) | commute ✓ |

Six of six correct. The decisive one is the fifth: the operations differ on only 2 of 5001 balances,
and the model returned the exact needle, b=1667, the balance where 3b crosses the rounding boundary
at 5000 so the £1 fee flips whether the interest rounds up. It reasoned to the boundary; it did not
sample.

## The lesson

Rare in the input space is not the same as unnameable. Every failure region we have posed, a
worst-case interleaving, an off-by-one, a rounding tie two-in-five-thousand, has nameable analytical
structure, and a strong reasoner goes straight to the boundary rather than searching or sampling. The
things that defeat reasoning are genuine absence of structure (a truly irregular space, which only
appears at unfair scale, where the checker also struggles) and genuine absence of information (latent
intent, the one capability win). Arithmetic and logic never lack structure, so the model is not weak
there at any fair scale.

This is the eighth and ninth negative for a "capability the model lacks." The consistent mechanism is
now clear enough to treat the capability edge as empty and to rest Allium's value on the two benefits
that survive: capturing intent that cannot be inferred, and a deterministic, cheap, trusted gate.
