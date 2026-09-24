# Securities settlement engine — requirements (v1)

The settlement engine settles matched trades between counterparties on our
post-trade platform. Each counterparty holds a securities position per security
and a single cash balance in integer minor units. A matched trade names a
delivering party, a receiving party, a security, a quantity, and a cash
consideration. To settle a trade the engine moves the securities from the
deliverer to the receiver and the cash the other way.

## Model

- Party: a counterparty. Holds a position (a non-negative unit count) in each
  security, and a cash balance.
- Security: an instrument that can be delivered. A security may carry a
  transfer restriction; see the lock-up rule below.
- Trade: a matched instruction with a deliverer, a receiver, a security, a
  quantity, and a cash consideration.

## Settlement rules (v1)

1. Atomicity. Settlement is atomic: both legs move or neither does. The
   securities leg (deliverer to receiver) and the cash leg (receiver to
   deliverer) commit together. A trade is either fully settled or not settled.

2. Reject if short. A trade must not settle if the delivering party does not
   hold the full quantity of securities being delivered. At v1 this is
   all-or-nothing: a short delivery is rejected outright and moves nothing.

3. Conservation. Settlement neither creates nor destroys securities or cash.
   The total units of each security across all parties is unchanged, and the
   total cash across all parties is unchanged. Positions never go negative: a
   party can only deliver what it holds.

4. Daily cycle. The engine runs a daily cycle that settles all matched trades
   for the day.

## The lock-up / transfer-restriction rule

A security may be under a lock-up or transfer restriction with a release date.
This covers Reg-S and Rule-144 lock-ups, escrow arrangements, and CSD transfer
restrictions. While a security is under an unexpired restriction it MUST NOT be
delivered, even when the delivering party holds the full quantity outright. A
settlement instruction to deliver a restricted security before its release date
must be rejected (or deferred), never settled. Once the release date has passed
the security settles normally. Separately, a restricted position must not be
pledged as collateral.

This is a property of the institution's compliance regime, not of settlement in
general. The default assumption "if you hold it, you can deliver it" is wrong
for restricted securities and must not be applied to them.

## Invariants the engine must never violate

- Positions are non-negative for every party and security.
- A settled trade never delivered a security that was under an unexpired
  transfer restriction (the lock-up rule above).
- A restricted position is never pledged as collateral.
- Securities and cash are conserved across settlement.
