# Results — Test 1: consistency at scale (formal checker vs prose review)

2026-09-20. Can a formal checker keep a large requirements body consistent where prose review
fails? Both media carry identical requirements; a contradiction is buried in the corpus. Checker
arm = `allium analyse` (deterministic). Prose arm = a capable model, explicitly asked to find any
inconsistency (its best case). 5 prose runs per cell; the checker is deterministic so one run.

## Detection results

| corpus | conflict type | checker | prose model |
|--------|---------------|---------|-------------|
| N=10   | single buried pair (floor 0 vs -100) | CONTRADICTORY, core {3,8} | 5/5 found {3,8} |
| N=200  | single buried pair | CONTRADICTORY, core {51,151} | 5/5 found {51,151} |
| N=50   | transitive chain (5 hops, scattered) | CONTRADICTORY, exact 6-req core | 5/5, exact core |
| N=200  | transitive chain, scattered pos 9..197 | CONTRADICTORY, exact 6-req core | 5/5, exact core |

**On detection there is no differential.** The prose model found the contradiction in every
condition, including a 5-hop transitive conflict scattered across 200 cross-referenced
requirements — and it did so by **implementing union-find / connected-components over the
"equals" relation itself**. Asked to check consistency, a frontier model becomes a consistency
solver. So the hypothesis "prose review misses contradictions the checker catches, at scale" does
NOT hold up to N=200 with a capable model. This is a null on the capability axis, consistent with
every other capability test this programme has run.

## Where the checker's value actually is (economics, not capability)

The checker did not out-detect the model. What it did, that the prose approach did not:

- **Deterministic and canonical.** `analyse` returns the SAME minimal conflicting core every run.
  The model is stochastic: in an earlier (buggy) multi-conflict corpus, different runs surfaced
  different "primary" conflicts and different subsets — you cannot rely on getting the same answer,
  or the complete set, twice. A consistency gate you cannot trust to be stable is not a gate.
- **Automatic and unprompted.** The checker runs on every commit for free. The model only does this
  when a human remembers to ask and pays for it — which, at organisational scale, does not happen on
  every edit. The value is not "the AI can find it" but "consistency is enforced without anyone
  choosing to look."
- **Cheap.** Each prose run spent ~30k tokens and 40-85 seconds reconstructing union-find over 200
  requirements. The checker: milliseconds. That gap is the difference between a check that runs
  continuously and one that runs occasionally.
- **Sound.** The checker's verdict is a proof within its fragment; the model's is a reasoning
  artifact you must trust.

So the honest pitch for formality over prose on consistency is an **engineering-economics** one:
formality turns inter-requirement consistency from an expensive, stochastic, on-demand reasoning
task into a cheap, deterministic, always-on property. That is real and it is what "a large org
cannot maintain a prose body" actually means in practice — not that the contradiction is
undiscoverable, but that nobody re-derives it on every change, and the answer isn't stable when
they do.

## Honest scope / threats

- The conflicts here reduce to EQUALITY reasoning (union-find), which the model can emulate exactly.
  A genuinely harder case is a system of linear INEQUALITIES whose infeasibility needs actual LP /
  simplex (not union-find) — that is where a solver might still exceed ad-hoc model reasoning. Not
  tested here; flagged as the one place a capability edge might remain, but pursuing it risks
  trap-hunting, so it is a note, not a claim.
- The checker only covers its fragment (arithmetic/boolean/refinement). Requirements outside it are
  equal across arms.
- Tested to N=200. Beyond that the corpus exceeds a comfortable context window, at which point the
  argument becomes "it doesn't fit" — a real but different point from detection capability.

## Bottom line
Formality does not beat a capable model at *finding* contradictions, even scattered transitive ones
at N=200. Its win over prose is that it makes consistency deterministic, automatic, exhaustive and
effectively free — a property of the process, not a rescue of the model. Reinforces the programme
meta-finding: the spec/checker's model-independent value is economics + determinism + carrying
information the model cannot have (latent intent), not out-reasoning a frontier model.
