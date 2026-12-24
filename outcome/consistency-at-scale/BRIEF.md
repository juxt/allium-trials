# Brief — Test 1: consistency at scale (formal vs prose)

## The claim
A formal spec's checker keeps a large, growing body of requirements mutually consistent
automatically, exhaustively, and deterministically. A prose corpus cannot: keeping N requirements
consistent means someone re-reading all N on every change, which no large organisation does. So as
the spec grows, prose silently accretes contradictions; the formal spec cannot.

## The honest framing (state up front, so it survives scrutiny)
This is NOT "a model can't spot a contradiction." A capable model often can. The value is that the
checker makes the consistency check **automatic (runs on every edit), exhaustive (all requirements,
not a sample), deterministic (same verdict every time), and cheap (milliseconds)** — so at scale it
actually happens and can be trusted, whereas prose review is effortful, stochastic, and skipped.
The edge we are measuring is reliability/determinism/scale, not raw model capability.

## Vehicle
The loan-ledger substrate. A requirement = a formalisable invariant (arithmetic/boolean/refinement),
so it exists in both media: a line of prose in a corpus, and an `invariant` in an Allium spec. Build
a corpus of N mutually-consistent invariants (balance bounds, non-negativity, status rules, fee caps,
per-product rate bounds, ordering rules, etc.), the prose and Allium versions carrying identical content.

## The injected conflict
A new requirement (a change ticket) that contradicts ONE requirement buried deep in the corpus, and
does so SEMANTICALLY not lexically (so it can't be grep'd): e.g. requirement #12 states the balance
floor is zero for all loans; requirement #187 introduces a promotional product whose balance may go
to -100. Stated as universal invariants they are jointly unsatisfiable. (Validated: Allium reports
"rule set is CONTRADICTORY: no state satisfies all constraints.")

## Arms (same content, same new requirement)
- **prose** — a capable model is given the N-requirement prose corpus and the new requirement and
  asked, at its best, whether the corpus is still consistent. (Best-case prose maintenance.)
- **allium** — `allium analyse` is run on the N+1-invariant spec; it reports CONTRADICTORY or clean.

## Scale dial and measure
- Dial N over {10, 50, 200} (extend if needed).
- Primary measure: **detection reliability** — over K repeated runs per (arm, N), the fraction that
  catch the conflict. The checker is 1.0 by construction and flat in N. The prose arm's fraction is
  the number to watch: does it decline and scatter as N grows?
- Secondary: which specific requirement each arm names as the conflict (precision of the finding),
  and determinism (does the prose arm catch it some runs, miss it others, at the same N).
- The result that supports the thesis: prose reliability bends and scatters with N; formal stays 1.0.

## Honest scope / threats
- The checker only catches contradictions inside its fragment. Requirements outside it (temporal,
  purely semantic) are equal across arms — include a couple and report them as the boundary.
- If the frontier model catches the conflict reliably even at N=200, the honest report says so, and
  the value narrows to determinism + automation + cost (still real, but a weaker headline).
- The conflict must be genuinely semantic (not a keyword match) or the prose arm wins by search.
- Corpus is synthetic-but-realistic; a real org corpus is messier (mixes formalisable and not).
