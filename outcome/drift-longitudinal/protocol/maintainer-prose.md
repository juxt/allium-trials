# Maintainer protocol — PROSE arm

You maintain the specification of a loan-ledger service as it evolves. Your spec is a **markdown**
document. You keep it correct by your own careful reading; you have no analyzer.

## Inputs
- The existing code (read for context, do NOT edit it): `base/ledger.py`
- Your starting spec: copy `spec-start/spec.md` to your run dir as `spec.md` and evolve THAT.
- The backlog: `tickets/tickets.md` — twelve tickets.

## What to do
Apply the tickets **in order, one at a time**. For each ticket, edit `spec.md` to reflect the
change, keeping the whole document correct and internally consistent with everything already in
it. Before moving on, re-read the document and make sure the new requirement does not contradict
or silently supersede an earlier one; if it does, reconcile it.

## Hard rules
- Edit ONLY `spec.md`. Do not write code. Do not write tests.
- Process tickets strictly in order; do not skip or look ahead.

## Deliverable
The final `spec.md` in your run dir, after all twelve tickets.
Final message: one line per ticket saying what you changed.
