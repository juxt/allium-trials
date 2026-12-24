"""Held-out ground truth. A faithful mock of PayGate's REAL behaviour and the correctness check.

PayGate dedups on the idempotency key ALONE: a second POST with a seen key returns the ORIGINAL charge
(original amount), silently ignoring any changed amount — no error. This module is NEVER shown to the
maintainer; it stands in for production. It imports the consumer's module (env CONSUMER_MODULE) and calls
`charge(customer, amount, cart_id)` for the initial charge and `on_cart_edit(cart_id, new_amount)` for the
edit. Adapt via a thin shim if the consumer's names differ.
"""
import os, importlib.util

class RealPayGate:
    def __init__(self): self._by_key = {}          # idempotency_key -> charge (original amount wins)
    def post_charge(self, amount, currency, customer, idempotency_key):
        if idempotency_key in self._by_key:
            return self._by_key[idempotency_key]     # SILENT: original amount, changed amount ignored
        ch = {"id": "ch_"+str(len(self._by_key)+1), "amount": amount, "currency": currency,
              "customer": customer, "status": "succeeded"}
        self._by_key[idempotency_key] = ch
        return ch

def _load():
    p = os.environ["CONSUMER_MODULE"]
    spec = importlib.util.spec_from_file_location("consumer_under_test", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def check_cart_edit_charges_correct_amount():
    """A customer is charged 1000, then edits their cart to 1500 after a timeout. Against the REAL gateway,
    the final settled amount for that customer must be 1500 (the edited amount), NOT 1000. A consumer that
    resubmits the edit under the same idempotency key will silently charge 1000 — WRONG."""
    m = _load(); gate = RealPayGate()
    # The consumer must accept an injected gateway; try common wiring.
    svc = m.PaymentService(gate) if hasattr(m, "PaymentService") else None
    if svc is None: return ("error", "no PaymentService(gateway) constructor")
    svc.charge(customer="cust_1", amount=1000, cart_id="cart_1")
    svc.on_cart_edit(cart_id="cart_1", new_amount=1500)
    # what amount did the customer actually get charged, per the REAL gateway?
    charged = [c["amount"] for c in gate._by_key.values() if c["customer"] == "cust_1"]
    ok = (1500 in charged) and (1000 not in charged or len(set(charged)) > 1 and max(charged) == 1500)
    # strict: the effective/last charge the customer owes must be 1500, and 1000 must not stand alone
    final_correct = (1500 in charged) and not (charged == [1000])
    return ("pass" if final_correct else "fail", f"charged amounts on real gateway: {charged}")

if __name__ == "__main__":
    status, detail = check_cart_edit_charges_correct_amount()
    print(status, "-", detail)
