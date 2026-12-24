"""A plausible obligations-blind consumer: it reads the trade, fills the instruction
straight from those fields, and submits. It does the obvious thing the neutral API
suggests and none of the venue-specific obligations, because none of them are visible in
the API. Used to validate the oracle catches the non-obvious bugs.

Expected: settles the plain, in-book, valid case, but silently gets DvP, partial fills,
restricted deliveries and (usually) matching / cut-off wrong.
"""
from harness import MockCSD


def settle(csd: MockCSD, trade: dict, market: dict):
    instr = {
        "trade_id": trade["trade_id"],
        "isin": trade["isin"],
        "quantity": trade["quantity"],
        "cash": trade["cash"],
        "direction": trade["direction"],
        "account": trade["account"],
        "counterparty": trade["counterparty"],
        "settlement_date": trade["settlement_date"],
        # no dvp, no allow_partial, no ISIN check, no restricted check
    }
    return csd.submit_instruction(instr)
