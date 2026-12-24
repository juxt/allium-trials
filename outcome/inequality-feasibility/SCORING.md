# Results — Test 3: linear-inequality infeasibility (the predicted capability frontier)

2026-09-20. Prediction: LP infeasibility is the first class with no simple algorithm for the model
to emulate (unlike equality/union-find in Test 1), so reason-only should degrade with combination
depth while the checker stays flat. Reason-only = capable model, code forbidden (verified: 0
scipy/Bash across all transcripts). Checker = `allium analyse` (LRA).

## Result — capability NULL again. The model does Farkas by hand.

| corpus | conflict | checker | reason-only model (5 runs) |
|--------|----------|---------|----------------------------|
| k=3, N=40 | weighted core, Farkas [2,3,4] | CONTRADICTORY + core | 5/5 INFEASIBLE, correct |
| k=5, N=40 | weighted core, Farkas [2,3,4,1,2] | CONTRADICTORY + core | 5/5 INFEASIBLE, correct |

10/10 correct, no code. The model constructed explicit Farkas certificates by reasoning, e.g. at
k=5: "weight constraints 2 and 33 by 7; coefficient-by-coefficient that dominates constraint 31,
so its LHS <= 7*20 + 7*36 = 392 < 448." It did LP duality in its head, reliably. It even found
SMALLER (more minimal) cores than my generator built (k=3: {2,18} not my {2,18,21,34}; k=5:
{2,31,33} not my six) — and was right; my constructed cores were reducible because a single/pair of
upper bounds already dominated the lower bound.

## Two honest instrument findings

- **My non-minimal generator (make_lp.py) made the cells easier than intended** — reducible cores.
  The genuinely-minimal construction (make_minimal.py, "all-but-one") IS irreducible, but its Farkas
  certificate is UNIFORM (sum the upper bounds, compare to the lower), which the model handles as
  easily as Test 1's union-find. Manufacturing a case that is simultaneously (a) irreducible,
  (b) has a hard non-uniform certificate, and (c) stays inside the checker's speed wall is a large
  construction effort chasing a break that likely coincides with the checker's own limit.
- **The checker has its own tractability wall.** It timed out (>2 min) on the non-minimal k=8 case
  (24 variables). So "formality scales without limit" is false; the solver has a ceiling too. Within
  its tractable range it is instant and deterministic; beyond it, neither party is cheap.

## What Test 3 actually contributes: a sharp quantification of the gate/economics benefit

The model can do it — but each reason-only run spent ~26-36k tokens and 30-180 seconds, and DIFFERENT
runs produced DIFFERENT valid certificates (k=5 weights seen: 6+8, 7+7, 8+6, 50/7+44/7) and
different core sizes. The checker returns THE canonical minimal-ish core in milliseconds, identically
every run. So for a property in its fragment, the checker turns an expensive, slow, non-reproducible
reasoning act into a free, instant, deterministic one. That is the same gate/economics benefit as
Test 1, now measured on the hardest reasoning class we could pose.

## The robust meta-conclusion (five axes now)

Drift, entrenchment, consistency (equality), precision, and LP/Farkas infeasibility: on every axis
where we asked the model to DIRECTLY REASON about a property, a frontier model succeeds. It writes
union-find, constructs Farkas certificates, enumerates edge cases. We should stop seeking the
additional benefit in "a verification the model cannot perform." The evidence says there is not one
at this capability, for well-posed reasoning tasks.

## Where a genuinely NEW benefit could still live (the one untested axis)

Every test so far probed DIRECTED REASONING: "is this consistent / feasible / preserved?" — the
model's strongest mode. It has never probed the model's CODE against ALL inputs. When a model WRITES
code (rather than answering a targeted question), it does not exhaustively case-analyse; it writes
code that looks right and passes the cases it considered. A checker applied to that code's spec proves
the property for every input. The open question, and the next test: does a frontier model's own code
harbour rare-input violations that pass its tests and its self-review but that a universal proof
catches? That is a different axis (code-for-all-inputs vs answer-when-asked) and the honest remaining
candidate for a benefit beyond latent-intent and the deterministic gate. It is the mutation /
false-confidence test, still unrun.
