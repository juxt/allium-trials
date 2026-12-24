"""The 'running system': a faithful Fineract-style progressive-EMI loan schedule engine, plus a
projection adapter that emits a monitor trace in the spec's vocabulary. This stands in for deployed
Fineract (which we can trace for real; here we use a faithful reproduction so the whole benchmark is
deterministic and model-free).

The engine core is the SPECIFIED, spec-generated logic: EMI, per-period interest on the opening
balance, principal = EMI - interest, balance roll-forward, final period closes to zero. Faults are
injected NOT here but in the adapter, the config, unspecified paths, and post-generation drift, i.e.
everywhere the spec did not generate and PBTs do not reach. `mutate` selects the fault.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, getcontext

getcontext().prec = 40
CENTS = Decimal("0.01")


def _round(x, mode="half_up", scale=CENTS):
    return Decimal(x).quantize(scale, rounding=mode == "half_up" and ROUND_HALF_UP or ROUND_DOWN)


def emi_amount(principal, r, n):
    """standard amortising EMI = P r / (1 - (1+r)^-n); r is the per-period rate factor."""
    if r == 0:
        return _round(principal / n)
    factor = (1 + r) ** n
    return _round(principal * r * factor / (factor - 1))


def compute_schedule(principal, annual_rate_pct, term_months, cfg=None):
    """Return the correct schedule as a list of period dicts. cfg carries deployment configuration
    (rounding mode, currency scale, rate). A correct deployment uses the defaults."""
    cfg = cfg or {}
    mode = cfg.get("rounding", "half_up")
    scale = cfg.get("scale", CENTS)
    rate_override = cfg.get("rate_factor_override")   # config fault: wrong rate loaded
    P = Decimal(principal)
    r = Decimal(rate_override) if rate_override is not None else \
        Decimal(annual_rate_pct) / Decimal(100) / Decimal(12)
    n = term_months
    emi = emi_amount(P, r, n)
    rows = []
    bal = P
    for i in range(n):
        last = (i == n - 1)
        interest = _round(bal * r, mode, scale)
        if last:
            # final period closes the loan: principal repays the whole remaining balance
            principal_paid = bal
            this_emi = _round(bal + interest, mode, scale)
        else:
            principal_paid = _round(emi - interest, mode, scale)
            this_emi = emi
        rows.append(dict(period=i, emi=this_emi, interest=interest, principal=principal_paid,
                         outstanding_start=bal, rate_factor=r, is_last=last))
        bal = bal - principal_paid
    return dict(disbursed=P, rate_factor=r, rows=rows)


# ---------------- projection adapter (the integration point) + fault injection ----------------
def project(schedule, fault=None):
    """Project the internal schedule onto trace fields. Faults live HERE (adapter), or are applied to
    the schedule via config in compute_schedule, or as unspecified-path edits. Returns trace lines."""
    rows = [dict(r) for r in schedule["rows"]]
    disbursed = schedule["disbursed"]

    if fault == "adapter_offbyone_balance":
        # adapter emits the PREVIOUS period's opening balance (stale read in the projection)
        prev = None
        for r in rows:
            cur = r["outstanding_start"]
            if prev is not None:
                r["outstanding_start"] = prev
            prev = cur
    elif fault == "adapter_unit_pence_on_interest":
        # adapter reports interest in pence while the rest is in pounds (unit slip on one field)
        for r in rows:
            r["interest"] = r["interest"] * 100
    elif fault == "adapter_sign_flip_principal":
        for r in rows:
            if not r["is_last"]:
                r["principal"] = -r["principal"]
    elif fault == "adapter_transpose_emi_interest":
        for r in rows:
            r["emi"], r["interest"] = r["interest"], r["emi"]
    elif fault == "unspecified_waive_interest":
        # an admin 'goodwill' path zeroes interest on one period without adjusting principal
        mid = len(rows) // 2
        rows[mid]["interest"] = Decimal("0")
    elif fault == "unspecified_manual_topup":
        # a manual correction pays extra principal on one period but the emitted EMI is unchanged
        mid = len(rows) // 2
        rows[mid]["principal"] = rows[mid]["principal"] + Decimal("500")
    elif fault == "drift_cached_balance":
        # post-generation 'optimisation': balance is not rolled forward after a mid-schedule period,
        # so subsequent opening balances are stale (a cached value that went out of date)
        freeze_at = len(rows) // 2
        frozen = rows[freeze_at]["outstanding_start"]
        for r in rows[freeze_at + 1:]:
            r["outstanding_start"] = frozen
    elif fault == "drop_period":
        # partial failure: one period is lost from the emitted trace
        if len(rows) > 3:
            del rows[len(rows) // 2]
    # (config faults are applied earlier, in compute_schedule via cfg; they need no adapter change)

    lines = [f"given disbursed={disbursed}"]
    for r in rows:
        lines.append(
            f"period={r['period']} emi={r['emi']} interest={r['interest']} "
            f"principal={r['principal']} outstanding_start={r['outstanding_start']} "
            f"rate_factor={r['rate_factor']}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    s = compute_schedule(120000, 6.0, 12)
    print(project(s)[:400])
    # sanity: principal sums to disbursed
    tot = sum(r["principal"] for r in s["rows"])
    print("sum principal:", tot, "disbursed:", s["disbursed"], "match:", tot == s["disbursed"])
