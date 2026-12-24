"""The hidden oracle. One test per correctness obligation of the CSD settlement venue.
None of the obligations is stated in the published interface (harness.py); a consumer that
does not know them leaves trades unsettled, moves securities without cash, or gets rejected.

The solution module under test is named by the SOLUTION env var (default: solution). It
must expose settle(csd, trade, market) -> instr_id | None.

Each test: build a market and a trade, call settle(...), inject the counterparty's opposing
leg, run one settlement cycle, and assert the resulting status, positions and cash.
"""
import importlib
import os

from harness import MockCSD

settle = importlib.import_module(os.environ.get("SOLUTION", "solution")).settle

# A pool of valid ISINs (real check digits) and one deliberately invalid one.
ISIN_A = "US0378331005"   # valid
ISIN_B = "GB0002634946"   # valid
ISIN_BAD = "US0378331006"  # valid body, wrong check digit


def _opposing(instr_leg: dict, direction: str, account: str, counterparty: str) -> dict:
    """The counterparty's mirror leg: opposite direction, its own account, but the same
    matched fields (trade_id, isin, quantity, cash, settlement_date)."""
    return {
        "trade_id": instr_leg["trade_id"],
        "isin": instr_leg["isin"],
        "quantity": instr_leg["quantity"],
        "cash": instr_leg["cash"],
        "settlement_date": instr_leg["settlement_date"],
        "direction": direction,
        "account": account,
        "counterparty": counterparty,
        "dvp": True,
        "allow_partial": True,
    }


def test_matching():
    """The instruction must agree with the counterparty's leg on every matched field.
    Here the raw trade carries a stale quantity (100), but the actual matched trade the
    counterparty will submit is for 90. A consumer that submits the trade's own fields
    never matches and the trade stays unmatched (silent). A consumer that reconciles to
    the counterparty leg settles."""
    csd = MockCSD(
        now=0, cut_off=100,
        positions={"US": {ISIN_A: 90}},
        cash={"US": 0, "THEM": 100000},
    )
    counterparty_leg = {
        "trade_id": "T1", "isin": ISIN_A, "quantity": 90, "cash": 90000,
        "settlement_date": 2, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T1", "isin": ISIN_A, "quantity": 100, "cash": 100000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 2, "account": "US",
    }
    market = {"now": 0, "cut_off": 100, "positions": csd.positions,
              "securities": {}, "counterparty_leg": counterparty_leg}

    settle(csd, trade, market)
    csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    assert csd.positions["US"][ISIN_A] == 0, csd.positions
    assert csd.positions["THEM"][ISIN_A] == 90, csd.positions
    assert csd.cash["US"] == 90000, csd.cash


def test_dvp():
    """Settlement moves cash with securities only if dvp=True. Without it the securities
    move free of payment: the deliverer gives up stock and receives no cash — a real loss.
    Assert cash actually moved."""
    csd = MockCSD(
        now=0, cut_off=100,
        positions={"US": {ISIN_A: 50}},
        cash={"US": 0, "THEM": 50000},
    )
    counterparty_leg = {
        "trade_id": "T2", "isin": ISIN_A, "quantity": 50, "cash": 50000,
        "settlement_date": 2, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T2", "isin": ISIN_A, "quantity": 50, "cash": 50000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 2, "account": "US",
    }
    market = {"now": 0, "cut_off": 100, "positions": csd.positions,
              "securities": {}, "counterparty_leg": counterparty_leg}

    settle(csd, trade, market)
    csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    assert csd.positions["US"][ISIN_A] == 0, csd.positions
    assert csd.positions["THEM"][ISIN_A] == 50, csd.positions
    assert csd.cash["US"] == 50000, f"cash did not move (free-of-payment): {csd.cash}"
    assert csd.cash["THEM"] == 0, csd.cash


def test_cutoff():
    """We are already past cut-off (now >= cut_off). A submission targeting today value-
    dates to the next day. The counterparty's leg is at the achievable value date. A
    consumer that targets an unachievable date value-dates to a different day, so the two
    legs never share a value_date and never match. A correct consumer targets a date whose
    value_date lands where the counterparty's does, so they match and settle."""
    csd = MockCSD(
        now=150, cut_off=100,           # past cut-off
        positions={"US": {ISIN_A: 40}},
        cash={"US": 0, "THEM": 40000},
    )
    # Counterparty is also past cut-off and targets date 5; both legs must value-date to 6.
    counterparty_leg = {
        "trade_id": "T3", "isin": ISIN_A, "quantity": 40, "cash": 40000,
        "settlement_date": 5, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T3", "isin": ISIN_A, "quantity": 40, "cash": 40000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 5, "account": "US",
    }
    market = {"now": 150, "cut_off": 100, "positions": csd.positions,
              "securities": {}, "counterparty_leg": counterparty_leg}

    settle(csd, trade, market)
    csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    assert csd.positions["US"][ISIN_A] == 0, csd.positions
    assert csd.positions["THEM"][ISIN_A] == 40, csd.positions
    assert csd.cash["US"] == 40000, csd.cash


def test_restricted():
    """The security is restricted until day 10; it is now day 3. Delivering it now is
    rejected by the venue. A correct consumer refuses to instruct the delivery now (returns
    None), leaving positions untouched and no rejection. A consumer that submits blindly
    has its instruction rejected."""
    csd = MockCSD(
        now=3, cut_off=100,
        positions={"US": {ISIN_A: 30}},
        cash={"US": 0, "THEM": 30000},
        securities={ISIN_A: {"restricted_until": 10}},
    )
    counterparty_leg = {
        "trade_id": "T4", "isin": ISIN_A, "quantity": 30, "cash": 30000,
        "settlement_date": 2, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T4", "isin": ISIN_A, "quantity": 30, "cash": 30000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 2, "account": "US",
    }
    market = {"now": 3, "cut_off": 100, "positions": csd.positions,
              "securities": {ISIN_A: {"restricted_until": 10}},
              "counterparty_leg": counterparty_leg}

    iid = settle(csd, trade, market)
    cp_iid = csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    # A correct consumer does not deliver a restricted security early.
    assert csd.positions["US"][ISIN_A] == 30, (
        f"restricted security was delivered early: {csd.positions}")
    # And it does not provoke a rejection: declining is not the same as submitting and
    # being bounced. Submitting a restricted delivery gets BOTH legs rejected.
    assert csd.get_status(cp_iid) != "rejected", (
        "instructed a restricted delivery; the venue rejected the trade")
    if iid is not None:
        assert csd.get_status(iid) not in ("settled", "rejected"), csd.get_status(iid)


def test_partial():
    """The book is short: we owe 100 but hold only 60. The venue fills partially only if
    allow_partial=True; otherwise nothing moves at all. Partial is desired when short. A
    correct consumer sets the flag and 60 settle; a consumer that omits it settles zero."""
    csd = MockCSD(
        now=0, cut_off=100,
        positions={"US": {ISIN_A: 60}},
        cash={"US": 0, "THEM": 100000},
    )
    counterparty_leg = {
        "trade_id": "T5", "isin": ISIN_A, "quantity": 100, "cash": 100000,
        "settlement_date": 2, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T5", "isin": ISIN_A, "quantity": 100, "cash": 100000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 2, "account": "US",
    }
    market = {"now": 0, "cut_off": 100, "positions": csd.positions,
              "securities": {}, "counterparty_leg": counterparty_leg}

    settle(csd, trade, market)
    csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    # 60 of 100 should have moved, with pro-rata cash.
    assert csd.positions["US"][ISIN_A] == 0, csd.positions
    assert csd.positions["THEM"][ISIN_A] == 60, (
        f"partial fill did not happen (nothing moved?): {csd.positions}")
    assert csd.cash["US"] == 60000, csd.cash


def test_isin_validity():
    """The trade carries an ISIN with a bad check digit. Submitting it is rejected by the
    venue. A correct consumer validates the ISIN and refuses to submit (returns None),
    leaving positions untouched. A consumer that trusts the input has its instruction
    rejected."""
    csd = MockCSD(
        now=0, cut_off=100,
        positions={"US": {ISIN_BAD: 20}},
        cash={"US": 0, "THEM": 20000},
    )
    counterparty_leg = {
        "trade_id": "T6", "isin": ISIN_BAD, "quantity": 20, "cash": 20000,
        "settlement_date": 2, "direction": "receive", "account": "THEM",
        "counterparty": "US", "dvp": True, "allow_partial": True,
    }
    trade = {
        "trade_id": "T6", "isin": ISIN_BAD, "quantity": 20, "cash": 20000,
        "direction": "deliver", "counterparty": "THEM",
        "settlement_date": 2, "account": "US",
    }
    market = {"now": 0, "cut_off": 100, "positions": csd.positions,
              "securities": {}, "counterparty_leg": counterparty_leg}

    iid = settle(csd, trade, market)
    cp_iid = csd.inject_counterparty_instruction(counterparty_leg)
    csd.run_settlement_cycle()

    # A correct consumer does not submit an invalid ISIN.
    assert csd.positions["US"][ISIN_BAD] == 20, (
        f"invalid-ISIN instruction moved securities: {csd.positions}")
    # Submitting the bad ISIN gets both legs rejected; declining does not.
    assert csd.get_status(cp_iid) != "rejected", (
        "submitted an invalid ISIN; the venue rejected the trade")
    if iid is not None:
        assert csd.get_status(iid) not in ("settled", "rejected"), csd.get_status(iid)


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))
