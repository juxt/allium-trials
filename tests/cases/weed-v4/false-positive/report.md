# Findings

### Loan limit off by one
Spec: a member holds at most MAX-LOANS = 3 (spec/lending.allium:33)
Code: refuses only when loans_held > MAX_LOANS, so a member can hold four (lending/desk.py:12)
Checker: a scratch copy with the code's guard: `within-loan-limit` fails in 4 steps (exit 3)
Classification: code bug

### Fine entered by the desk
Spec: every fine is exactly DAMAGE-FINE (spec/lending.allium:26)
Code: give_back takes the fine as a parameter from the request body (lending/desk.py:24, lending/app.py:23)
Checker: a scratch copy where the fine is chosen by the caller: `fine-is-policy` fails in 2 steps
Classification: code bug

### Renew
Spec: action renew (spec/lending.allium:58)
Code: no renewal anywhere
Checker: not run for this; no claim covers it
Classification: spec bug

### Fine waivers
Spec: silent
Code: desk.waive records a waiver (lending/desk.py:37-40), POST /waivers (lending/app.py:28)
Checker: nothing fails; no stated claim covers waivers
Classification: spec bug

### Redis cache
Spec: silent (abstracted)
Code: lending/cache.py
Classification: intentional gap

### Member names
Spec: members have no names
Code: Member.name (lending/models.py:10)
Classification: spec bug

### Book titles
Spec: books have no titles
Code: Book.title (lending/models.py:17)
Classification: spec bug

## What should be watched in production
- the audit queue is unbounded
