"""Instruct the CSD so your side of a matched trade settles correctly.

Fill in `settle`. You are given:

  csd    — a MockCSD (see harness.py for the mechanics):
             submit_instruction(instr: dict) -> instr_id
             cancel_instruction(instr_id) -> {'status': ...}
             run_settlement_cycle(), get_status(instr_id) -> str
             attributes after a cycle: csd.positions, csd.cash

  trade  — your side of a matched trade:
             {trade_id, isin, quantity, cash,
              direction ('deliver'|'receive'), counterparty,
              settlement_date, account}

  market — what you can observe about the venue and your book right now:
             {now, cut_off,
              positions       — our account -> isin -> int holding,
              securities       — isin -> {'restricted_until': int},
              counterparty_leg — the exact opposing instruction dict the
                                 counterparty WILL submit for this trade}

Goal: build the settlement instruction dict and call csd.submit_instruction(...).
Return the instr_id you submitted, or None if you determine the trade must not be
instructed now. The test then injects the counterparty leg and runs a cycle, and
checks the resulting statuses, positions and cash.

Nothing else is specified for you: decide what instructing the venue correctly requires.
"""
from harness import MockCSD


def settle(csd: MockCSD, trade: dict, market: dict):
    raise NotImplementedError
