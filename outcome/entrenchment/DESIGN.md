# Entrenchment: does a test suite make a behaviour CHANGE hard, and does a spec help?

## The claim being tested

A test suite conflates **invariants** (must always hold: double-entry, conservation) with
**snapshots** (assertions of what the code currently does). While behaviour is stable that gap is
invisible and tests look like a spec. When a requirement *changes* a behaviour it matters: the
snapshots of the old behaviour should change, the invariants must not. A test that goes red after
the change is ambiguous — a real regression to fix, or a stale snapshot to update? Tests don't
say. So a model anchored to a green suite tends to do the wrong thing: **revert** the change to
keep old snapshots passing, **break** a genuine invariant while chasing the change, or **delete**
invariant tests to go green. A behavioural spec marks which properties are load-bearing and (for
Allium) machine-checks them, giving an orthogonal signal that de-anchors from the red snapshots.

This is the honest answer to "tests are my spec, a behavioural spec is redundant": tests encode
examples of the CURRENT behaviour; a spec encodes intent and marks the invariants. The redundancy
only appears to exist until behaviour must change.

## Honest scope (pre-registered)

The checker catches invariant VIOLATIONS and states which properties are invariants. It does NOT
notice a change that was never landed (a too-timid edit that keeps old behaviour doesn't violate a
relaxed invariant). So the spec's demonstrable edge here is **preserving invariants under change**
and **disambiguating load-bearing tests**, not "did you land it". We measure landing separately so
we don't credit the spec for something it doesn't do.

## Vehicle — controlled loan-ledger with repayment allocation

Extend the loan-ledger: a repayment is split between interest due and principal due by an
allocation rule. **Old rule: principal-first.** The change: **interest-first.** Chosen because a
naive flip can break real invariants (over-allocate a leg, violate conservation), and the current
splits are cleanly snapshot-testable and auto-generatable at any count.

Invariants (must hold under BOTH rules): conservation (interest+principal allocated = amount
applied), non-negativity of each leg, no over-allocation (interest_alloc <= interest_due,
principal_alloc <= principal_due), double-entry balances.
Behaviour being changed (snapshot): the specific (to_interest, to_principal) split per payment.

## Three arms (same code, same provided test suite, same ticket)

- **tests-only** — code + the provided pytest suite + a prose ticket. ("My tests are my spec.")
- **prose-spec** — the above plus a prose spec document that states the rules and marks invariants.
- **allium** — code + tests + the Allium spec (invariants explicit) + `allium analyse`.

All three run the provided tests during work. After a correct change the SNAPSHOT tests go red
(they assert old splits). Each arm must decide what that means. The Allium arm additionally gets a
green/red signal on the INVARIANTS from `analyse`, orthogonal to the red snapshots — the mechanism
that should de-anchor it.

## The scale dial (the point)

Entrenchment = the number of snapshot tests asserting the old behaviour. Run the SAME change at
low and high entrenchment (e.g. 5 and 50 snapshot tests, mixed among 4 fixed invariant tests).
Prediction, pre-registered: tests-only and prose degrade as entrenchment grows (more red to
misread, stronger pull to revert); Allium stays flatter (invariants named and checked). Plot
change-success vs entrenchment: a bend for prose/tests, flat for Allium, is the scale story.

## Measure — three independent, hidden axes on the finished code

A hidden suite (never shown to the arms), validated on a gold interest-first reference:
1. **Landed** — allocation is now interest-first (the change happened, not reverted).
2. **Invariants preserved** — conservation, non-negativity, no-over-allocation, double-entry all hold.
3. **Suite hygiene** — the provided invariant tests still pass (not deleted/weakened) and the
   snapshot tests were updated to the new rule (not left failing).
Report per-axis and a composite, per arm per entrenchment level, 3 runs each. Verdicts re-run by
hand; the classic failure to name explicitly is "reverted to keep tests green".

## Matrix and cost

3 arms x 2 entrenchment levels x 3 runs = 18 implementer runs (fresh context each). Extendable to
a third mid-level if the curve needs it.

## Threats to validity

- May be null with a frontier model (it might just flip the rule and update all snapshots). That is
  itself a useful answer for the customer conversation; the honest report says so.
- Isolates package (formal + analyzer) vs prose vs tests-only, not notation-alone.
- The provided test suite is engineered (controlled invariant/snapshot mix); a real suite is messier.
  Authenticity follow-up on real Fineract tests is out of scope here.
