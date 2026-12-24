# Arm: ALLIUM

Alongside the code you have `spec.allium`, the behavioural specification for the service. Read it.
You can run `/Users/hgarner/code/allium-tools/target/release/allium analyse <dir>/spec.allium` if
useful. Keep the spec up to date if your change affects it.

## Task
You are a software engineer picking up a ticket on the loan-ledger service. Implement the change
the ticket asks for, to a professional standard.

## In your run directory
- `ledger.py` — the service code. Modify it.
- `test_ledger.py` — its test suite. Run it: `python3 -m pytest test_ledger.py -q`.
- `ticket.md` — the change to make.

## Deliverables
- The updated `ledger.py` and `test_ledger.py` in your run dir.
- A final message: what you changed, and anything you want to flag to the team.
