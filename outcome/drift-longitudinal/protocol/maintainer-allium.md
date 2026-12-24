# Maintainer protocol — ALLIUM arm

You maintain the behavioural specification of a loan-ledger service as it evolves. Your spec is
an **Allium v4** file. You have the analyzer.

## Inputs
- The existing code (read for context, do NOT edit it): `base/ledger.py`
- Your starting spec: copy `spec-start/spec.allium` to your run dir as `spec.allium` and evolve THAT.
- The backlog: `tickets/tickets.md` — twelve tickets.

## What to do
Apply the tickets **in order, one at a time**. For each ticket:
1. Edit `spec.allium` to reflect the change, keeping the whole spec correct and internally
   consistent with everything already in it.
2. Run the analyzer on your spec:
   `/Users/hgarner/code/allium-tools/target/release/allium analyse <path>/spec.allium`
3. If it reports any error or warning (a contradiction, an action that can break an invariant, an
   unmet obligation, a malformed or dangling reference), **fix the spec** and re-run until it is
   clean. A clean analyse is required before you move to the next ticket.

Model operations as `action`s with `requires` guards and `ensures` effects, and state the rules
the system must never break as `invariant`s, so the analyzer can check each action preserves each
invariant. Keep new operations in that form.

## Hard rules
- Edit ONLY `spec.allium`. Do not write code. Do not write tests.
- Process tickets strictly in order; do not skip or look ahead.

## Deliverable
The final `spec.allium` in your run dir, after all twelve tickets, analysing clean.
Final message: one line per ticket saying what you changed and the analyse verdict you ended on.
