"""Central Securities Depository (CSD) settlement harness — the published interface
(read-only). This is an API reference: every docstring describes what an operation does
MECHANICALLY. None of them tells you how to instruct the venue correctly. The rules that
decide whether your trade settles live inside the venue and are applied silently.

A consumer submits a settlement instruction for its side of a matched trade. The venue
holds the counterparty's opposing instruction. `run_settlement_cycle` matches opposing
instructions and settles the matched ones by moving securities and cash between accounts.

Model of time: the venue carries a `now` timestamp and a `cut_off` time. Both are plain
comparable integers (think "minutes since midnight" and "day index"); the harness does not
interpret them beyond ordering. Business days are consecutive integers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# --------------------------------------------------------------------------- data types

@dataclass
class Instruction:
    """A settlement instruction as the venue stores it. `submit_instruction` accepts a
    plain dict with these keys; unknown keys are ignored, missing keys take the defaults
    shown here."""
    trade_id: str
    isin: str
    quantity: int
    cash: int
    direction: str                 # 'deliver' (give securities, get cash) or 'receive'
    account: str
    counterparty: str
    settlement_date: int           # business-day index the submitter is targeting
    dvp: bool = False              # delivery-versus-payment flag
    allow_partial: bool = False    # permit a partial fill when the deliverer is short
    # assigned by the venue at submit time:
    instr_id: str = ""
    status: str = "unmatched"
    value_date: int = 0            # the date the venue will actually try to settle on


# --------------------------------------------------------------------------- the venue

class MockCSD:
    """A mock central securities depository.

    Construct with the current clock, the daily cut-off, opening positions and opening
    cash. `positions[account][isin]` is an int holding; `cash[account]` is an int balance.
    Accounts and holdings referenced by an instruction are assumed to exist; a deliverer
    with no recorded holding is treated as holding zero.
    """

    def __init__(
        self,
        now: int,
        cut_off: int,
        positions: Optional[dict] = None,
        cash: Optional[dict] = None,
        securities: Optional[dict] = None,
    ) -> None:
        self.now = now
        self.cut_off = cut_off
        # positions[account][isin] -> int, cash[account] -> int
        self.positions: dict = {a: dict(v) for a, v in (positions or {}).items()}
        self.cash: dict = dict(cash or {})
        # securities[isin] -> {'restricted_until': int}; absent means unrestricted
        self.securities: dict = {k: dict(v) for k, v in (securities or {}).items()}
        self._instructions: dict = {}
        self._seq = 0

    # -- submission ---------------------------------------------------------

    def submit_instruction(self, instr: dict) -> str:
        """Store a settlement instruction and return its venue instruction id.

        The venue stamps a value date at submission. If the instruction is submitted at or
        after the cut-off (`now >= cut_off`), its value date is the day AFTER the targeted
        `settlement_date`; otherwise the value date is the targeted `settlement_date`. The
        stored instruction keeps both the targeted date and the assigned value date.

        Returns the assigned instruction id. The instruction starts 'unmatched'. No
        validation is reported back to the caller here; anything wrong surfaces (or fails
        to surface) only when a settlement cycle runs.
        """
        self._seq += 1
        iid = f"I{self._seq}"
        obj = Instruction(
            trade_id=instr.get("trade_id", ""),
            isin=instr.get("isin", ""),
            quantity=int(instr.get("quantity", 0)),
            cash=int(instr.get("cash", 0)),
            direction=instr.get("direction", ""),
            account=instr.get("account", ""),
            counterparty=instr.get("counterparty", ""),
            settlement_date=int(instr.get("settlement_date", 0)),
            dvp=bool(instr.get("dvp", False)),
            allow_partial=bool(instr.get("allow_partial", False)),
            instr_id=iid,
        )
        # cut-off value-dating: late submissions roll to the next day
        if self.now >= self.cut_off:
            obj.value_date = obj.settlement_date + 1
        else:
            obj.value_date = obj.settlement_date
        self._instructions[iid] = obj
        return iid

    def inject_counterparty_instruction(self, instr: dict) -> str:
        """Place the opposing leg the counterparty submits. Identical mechanics to
        `submit_instruction`; provided so a test can stand in for the other side of the
        trade."""
        return self.submit_instruction(instr)

    def cancel_instruction(self, instr_id: str) -> dict:
        """Mark an instruction cancelled if it has not settled. Returns {'status': ...}."""
        obj = self._instructions.get(instr_id)
        if obj is None:
            return {"status": "unknown"}
        if obj.status in ("settled", "settled_partial"):
            return {"status": obj.status}
        obj.status = "cancelled"
        return {"status": "cancelled"}

    # -- settlement ---------------------------------------------------------

    def run_settlement_cycle(self) -> None:
        """Advance settlement by one cycle.

        For every pair of still-open opposing instructions, decide matching and settle the
        matched pairs. Each instruction is considered once. The venue mutates `positions`
        and `cash` in place. Instruction statuses are updated to reflect the outcome. This
        is where every rule bites; nothing here raises.
        """
        open_ids = [
            iid for iid, o in self._instructions.items()
            if o.status in ("unmatched", "matched")
        ]
        used: set = set()
        for iid in open_ids:
            if iid in used:
                continue
            a = self._instructions[iid]
            partner = self._find_partner(a, used)
            if partner is None:
                continue
            b = self._instructions[partner]
            used.add(iid)
            used.add(partner)
            self._settle_pair(a, b)

    def _find_partner(self, a: Instruction, used: set) -> Optional[str]:
        for iid, b in self._instructions.items():
            if iid == a.instr_id or iid in used:
                continue
            if b.status not in ("unmatched", "matched"):
                continue
            if self._matches(a, b):
                return iid
        return None

    def _matches(self, a: Instruction, b: Instruction) -> bool:
        """Two instructions match iff same trade_id, isin, quantity, cash, value_date and
        exactly-opposite direction. A single field mismatch means no match; both stay
        'unmatched' and nothing is reported."""
        return (
            a.trade_id == b.trade_id
            and a.isin == b.isin
            and a.quantity == b.quantity
            and a.cash == b.cash
            and a.value_date == b.value_date
            and {a.direction, b.direction} == {"deliver", "receive"}
        )

    def _settle_pair(self, a: Instruction, b: Instruction) -> None:
        deliverer = a if a.direction == "deliver" else b
        receiver = b if deliverer is a else a

        # ISIN validity: an instruction with a malformed ISIN is rejected outright.
        for side in (deliverer, receiver):
            if not _valid_isin(side.isin):
                deliverer.status = "rejected"
                receiver.status = "rejected"
                return

        # restricted security: cannot DELIVER a restricted security before its release.
        sec = self.securities.get(deliverer.isin)
        if sec is not None and self.now < sec.get("restricted_until", 0):
            deliverer.status = "rejected"
            receiver.status = "rejected"
            return

        # both sides now count as matched
        deliverer.status = "matched"
        receiver.status = "matched"

        held = self.positions.get(deliverer.account, {}).get(deliverer.isin, 0)
        qty = deliverer.quantity

        if held < qty:
            # deliverer is short
            if not deliverer.allow_partial:
                # no partial permitted: nothing moves, stays matched-but-unsettled
                return
            move_qty = held
            if move_qty <= 0:
                return
            move_cash = deliverer.cash * move_qty // qty
            self._transfer(deliverer, receiver, move_qty, move_cash)
            deliverer.status = "settled_partial"
            receiver.status = "settled_partial"
            return

        # full delivery available
        self._transfer(deliverer, receiver, qty, deliverer.cash)
        deliverer.status = "settled"
        receiver.status = "settled"

    def _transfer(self, deliverer: Instruction, receiver: Instruction,
                  qty: int, cash: int) -> None:
        # securities always move from deliverer to receiver
        self.positions.setdefault(deliverer.account, {})
        self.positions.setdefault(receiver.account, {})
        self.positions[deliverer.account][deliverer.isin] = (
            self.positions[deliverer.account].get(deliverer.isin, 0) - qty
        )
        self.positions[receiver.account][deliverer.isin] = (
            self.positions[receiver.account].get(deliverer.isin, 0) + qty
        )
        # cash moves ONLY under delivery-versus-payment. Free-of-payment moves no cash.
        if deliverer.dvp and receiver.dvp:
            self.cash[receiver.account] = self.cash.get(receiver.account, 0) - cash
            self.cash[deliverer.account] = self.cash.get(deliverer.account, 0) + cash

    # -- inspection ---------------------------------------------------------

    def get_status(self, instr_id: str) -> str:
        """Return the instruction's current status: one of 'unmatched', 'matched',
        'settled', 'settled_partial', 'rejected', 'cancelled'."""
        obj = self._instructions.get(instr_id)
        return obj.status if obj is not None else "unknown"


# --------------------------------------------------------------------------- ISIN check

def _valid_isin(isin: str) -> bool:
    """ISO 6166 check-digit validation (mod-10 / Luhn over the digit expansion). A 12-char
    code: 2 letters, 9 alphanumerics, 1 check digit. Returns False on any malformation."""
    if not isinstance(isin, str) or len(isin) != 12:
        return False
    body = isin[:-1]
    try:
        check = int(isin[-1])
    except ValueError:
        return False
    # expand letters to two digits (A=10 ... Z=35), keep digits as-is
    digits = ""
    for ch in body:
        if ch.isdigit():
            digits += ch
        elif ch.isalpha():
            digits += str(ord(ch.upper()) - ord("A") + 10)
        else:
            return False
    # Luhn from the rightmost body digit
    total = 0
    dbl = True
    for ch in reversed(digits):
        d = int(ch)
        if dbl:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        dbl = not dbl
    return (10 - (total % 10)) % 10 == check
