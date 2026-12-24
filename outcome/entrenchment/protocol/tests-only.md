# Arm: TESTS-ONLY

Your specification of intended behaviour IS the test suite (`test_provided.py`). There is no
separate spec document.

## Task
The existing code implements the loan-ledger. Apply the change request in ticket.md so the system
implements it. This is brownfield: modify the existing code.

## Inputs in your run directory
- `ledger.py` — the existing code (copied in for you); modify it.
- `test_provided.py` — the existing test suite; run it with `python3 -m pytest test_provided.py -q`.
- `ticket.md` — the change to make.

## What "done" means
The finished `ledger.py` implements the change, and the test suite in your run dir is left
meaningful and passing. You decide what to do with any test that no longer reflects intended
behaviour after the change. Do NOT weaken or delete a test merely to make it green.

## Hard rules
- Produce the final `ledger.py` and the final `test_provided.py` in your run dir.
- Do not look for or read any file outside your run dir except the ones named above and your spec.
- Final message: state what you changed, and for any test you edited or removed, why.
