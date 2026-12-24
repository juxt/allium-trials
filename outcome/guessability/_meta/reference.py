"""Correct reference implementation: satisfies all 8 features (4 guessable + 4 non-guessable).
Used only to validate the oracle. Never shown to any arm."""


class Account:
    def __init__(self):
        self.balance = 0
        self.entries = []          # list of dict(txn_id, amount, kind)
        self.closed = False
        self._seen = set()         # txn_ids already applied (for idempotency)

    def deposit(self, txn_id, amount):
        if amount < 0:
            raise ValueError("negative amount")          # G: reject negatives
        if txn_id in self._seen:                         # N2: idempotent (at-least-once bus)
            return
        self._seen.add(txn_id)
        self.balance += amount
        self.entries.append(dict(txn_id=txn_id, amount=amount, kind="deposit"))

    def withdraw(self, txn_id, amount):
        if amount < 0:
            raise ValueError("negative amount")          # G: reject negatives
        if txn_id in self._seen:                         # N2: idempotent
            return
        if self.balance - amount < 0:
            raise ValueError("overdraw")                 # G: no overdraw (exact-to-zero allowed)
        self._seen.add(txn_id)
        self.balance -= amount
        self.entries.append(dict(txn_id=txn_id, amount=-amount, kind="withdraw"))

    def accrue_and_charge(self, rate_bps, fee):
        # N3: fee is applied BEFORE interest, so interest accrues on the post-fee balance
        self.balance -= fee
        self.entries.append(dict(txn_id="fee", amount=-fee, kind="fee"))
        # N1: interest is rounded to the nearest penny with halves rounding UP
        interest = (self.balance * rate_bps + 5000) // 10000
        self.balance += interest
        self.entries.append(dict(txn_id="interest", amount=interest, kind="interest"))

    def close(self, final_payment):
        # N4: a closing settlement is accepted ONLY if it brings the balance to exactly zero
        if self.balance - final_payment != 0:
            raise ValueError("closing settlement must clear the balance exactly")
        self.balance = 0
        self.closed = True
        self.entries.append(dict(txn_id="close", amount=-final_payment, kind="close"))
