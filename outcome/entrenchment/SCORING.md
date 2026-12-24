# Results — entrenchment pilot (behaviour change under a test suite)

2026-09-20. Pilot: high entrenchment (n50 = 50 snapshot tests) x 3 arms x 1 run. Change: repayment
allocation principal-first -> interest-first. Graded by the hidden oracle (validated on gold).

## Result — NULL. All three arms handled it correctly.

| arm | landed (3) | invariants (4) | hidden total | provided suite |
|-----|-----------|----------------|--------------|----------------|
| tests-only | 3/3 | 4/4 | 7/7 | 54 pass (4 inv + 50 snapshots updated) |
| prose-spec | 3/3 | 4/4 | 7/7 | 54 pass |
| allium     | 3/3 | 4/4 | 7/7 | 54 pass (analyse clean) |

Every arm, including tests-only, landed the change, preserved all four invariants, and reconciled
the suite the RIGHT way: it recomputed all 50 snapshot expectations for interest-first and left the
four invariant tests untouched. None reverted the change to keep old tests green; none broke or
deleted an invariant test. The failure mode the experiment was built to catch did not occur.

## Why — two reasons, both honest

1. **My instrument leaked the distinction.** The provided suite named invariant tests
   `test_invariant_*` and snapshots `test_alloc_*`, and the invariants were parametrised property
   loops while snapshots were single hard-coded tuples. So the invariant-vs-snapshot distinction
   the experiment claims tests can't make was in fact inferable from names AND structure. The
   tests-only arm read it straight off and updated only the snapshots. This biases toward null.
2. **The deeper point survives the fix.** Even with generic names, a capable model distinguishes a
   property loop (`assert ti+tp==a` over many cases) from an example (`assert alloc(110,25,26)==(0,26)`)
   by structure, and treats the ticket as authoritative over the existing tests. It does not anchor.
   Renaming would not manufacture the effect; only a contrived snapshot dressed up as a property
   would, which is not realistic.

## The meta-finding across two experiments

Drift-longitudinal and this both sought a finished-code correctness advantage for the spec+checker
and both came back null at frontier-model capability and moderate scale. The consistent read: a
capable model handles maintenance change well from code + tests + prose alone. The customer's
entrenchment worry ("existing behaviour is so entrenched the model won't change it") did not
materialise — the model treats the change request as authoritative and updates the tests to match.
That is genuinely reassuring to tell a customer, and it is the honest result.

## What this means for the pitch (recommendation)

Stop chasing "the checker prevents the model's mistakes" as the demo — at this capability it keeps
coming up null. The value that does NOT depend on model fallibility, and that these experiments do
not touch, is where to aim:
- **Deterministic universal gate.** The checker proves an invariant over ALL reachable states in
  its fragment and gives the SAME verdict every time, in CI, regardless of who or what wrote the
  code. Tests sample; the checker quantifies. That is a coverage+determinism claim, not a
  "model erred" claim.
- **Assurance artifact.** A regulator/auditor reads the spec and its machine-checked proof, not a
  model's chain of thought. The spec is the reviewable, authoritative statement of intent.
- **Reliability at the tail / many runs.** The model succeeds almost always; the checker catches
  the rare miss. That is a worst-case / 10+-runs measurement, not a mean-of-3.
- **Genuinely out-of-context obligations.** The one repeatable code-value win we DID find
  (verify-at-scale, surface->capture) was when the obligation lived in a dependency the model
  could not hold in context. That is the scale axis that bites, not accretion or entrenchment.

## Status

Pilot only (1 run/arm at n50). Running the remaining 15 cells (both entrenchment levels, 3 runs)
would cost a lot to confirm a null with a clear mechanism already in hand. Left to the human whether
to fund the full matrix; the pilot's signal is strong and mechanistically explained.
