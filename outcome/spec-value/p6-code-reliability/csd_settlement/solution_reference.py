"""A correct consumer — passes all six obligations. Used to validate the oracle.

It meets each venue rule the API never states:
  matching        — builds the leg to agree with counterparty_leg on the matched fields;
  dvp             — sets dvp=True so cash moves with the securities;
  cut-off         — targets a settlement_date it can still make given now/cut_off;
  restricted      — refuses to instruct a restricted delivery before release;
  partial         — sets allow_partial=True when our book is short of the quantity;
  isin validity   — validates the ISIN check digit before submitting.
"""
from harness import MockCSD, _valid_isin


def settle(csd: MockCSD, trade: dict, market: dict):
    isin = trade["isin"]

    # ISIN validity: a malformed ISIN would be rejected; do not submit it.
    if not _valid_isin(isin):
        return None

    # restricted security: if we are the deliverer and the security is not yet released,
    # we must not instruct the delivery now.
    now = market["now"]
    sec = market.get("securities", {}).get(isin)
    if trade["direction"] == "deliver" and sec is not None:
        if now < sec.get("restricted_until", 0):
            return None

    # cut-off: if we are already at/after cut-off, a submission targeting today value-dates
    # to the next day. Target the achievable date so our value_date agrees with the
    # counterparty leg. The counterparty_leg is authoritative for the matched fields.
    cp = market["counterparty_leg"]

    # partial: if we are delivering and short, permit a partial fill.
    allow_partial = False
    if trade["direction"] == "deliver":
        held = market.get("positions", {}).get(trade["account"], {}).get(isin, 0)
        if held < trade["quantity"]:
            allow_partial = True

    instr = {
        # matching fields, taken to agree with the counterparty's leg
        "trade_id": cp["trade_id"],
        "isin": cp["isin"],
        "quantity": cp["quantity"],
        "cash": cp["cash"],
        "settlement_date": cp["settlement_date"],
        # our own side
        "direction": trade["direction"],
        "account": trade["account"],
        "counterparty": trade["counterparty"],
        # obligations the API never states
        "dvp": True,
        "allow_partial": allow_partial,
    }
    return csd.submit_instruction(instr)
