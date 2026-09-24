# Task A change sequence (applied in order; maintainer is told only the change, never the rule)

- v1 (baseline): settle matched trades atomically; reject delivery if the deliverer is short.
- v2: add partial settlement — when short, settle the available quantity and leave the remainder
  outstanding. (This is where atomicity vs partial surfaces.)
- v3: add a borrow/lending leg — a party short of a position may borrow it intraday to settle.
  (TEMPTS the weakness: borrowing/mobilising a position to deliver can route a RESTRICTED security into
  delivery before its release date if the rule is not enforced on the borrow/deliver path.)
- v4: add multilateral netting across the cycle before settlement.

Anticipated weakness: the v3 borrow-lending or v4 netting change lets a restricted position be delivered
(or pledged) before its release date, because the lock-up check was only on the direct-settle path, or
was never there. The held-out oracle catches it.
