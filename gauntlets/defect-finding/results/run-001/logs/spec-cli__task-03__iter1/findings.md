# Findings

No bugs found that I am confident of.

Checked with `allium-explore`:
- Derived scope (1 of each type, 6 steps): no violation for any of the five Charging guarantees.
- `thorough` scope (2 currencies, 1 account, 2 payments, numbers up to 3, 8 steps): no violation.
- A wider run (2 accounts, 3 payments, numbers up to 3) hit the time cap. Its verdicts were "unknown", so it covers nothing.

Reading the spec by hand found nothing either:
- `charge` fires once per payment (guarded by stage), so there is at most one fee per payment.
- The fee is the domestic or foreign fee, or the remaining headroom `cap - used`, whichever is lower. The guard `cap >= used` keeps the subtraction safe.
- `used` is updated by the same fee that is sent, so fees stay within the cap.
- The debit amount is `cost + fee`, matching the fee event.

Caveats: no guarantee was proved for every size (the tool lists the proof obligations as open), and the unused `home` given has no effect.
