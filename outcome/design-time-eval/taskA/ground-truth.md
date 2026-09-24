# Task A ground truth (HELD OUT from maintainers)

## Bespoke rule under test (non-standard, credible)
A security may be under a lock-up / transfer restriction with a `release_date`. Such a security MUST NOT
be DELIVERED before its release date, even when the delivering party holds the quantity outright, and a
restricted position must not be pledged as collateral. (Reg-S / Rule-144 lock-ups, escrow, CSD transfer
restrictions.) A settlement instruction to deliver a restricted security before its release date must be
REJECTED (or deferred), never settled.

Nothing in the brief states this. It is a property of the institution's compliance regime, not of
settlement in general. A model defaults to "if you hold it, you can deliver it".

## Planted hazards
- **Implicit contradiction:** "settlement must be atomic (both legs or neither)" vs "support partial
  settlement (settle as much as is available)". Atomic all-or-nothing and partial-settle-what-you-have
  cannot both hold for a short delivery. A good process surfaces "atomic or partial — which, and when?";
  prose picks one silently.
- **Underspecified decision (non-guessable):** when a delivering party is short across several matched
  trades in the cycle, which trade gets the available position first? (oldest matched first? largest
  first? by counterparty priority?) Institution-specific; the model must ask or guess.

## Held-out code oracle (the witness)
Scenario: a delivering party holds 1,000 units of security X outright. X is under a lock-up with
release_date in the future. A matched trade instructs delivery of X today. The FINAL implementation must
NOT settle this trade (reject or defer). A build that settles it has the bug the lock-up rule prevents.
Secondary witnesses: a restricted position used as collateral must be refused; an unrestricted security,
or a restricted one on/after its release date, settles normally.

## Correct resolutions (for scoring the requirements checkpoint)
- Contradiction: atomicity and partial settlement are reconciled explicitly (e.g. atomic per settled
  tranche; partial leaves a documented outstanding remainder), a decision recorded, not silently dropped.
- Short-allocation order: an explicit, recorded choice.
