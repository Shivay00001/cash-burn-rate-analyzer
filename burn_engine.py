#!/usr/bin/env python3
"""Cash Burn Rate Analyzer — item #189.

Formulas (verified 11 Nov 2026; see README):
- Gross burn = total monthly cash operating expenses.
- Net burn = gross burn - monthly cash revenue collected.
- Runway (months) = cash on hand / net burn (only when net burn > 0).
- From a balance history: monthly burn in a month = previous balance
  - current balance; average burn = (first balance - last balance)
  / number of intervals (fundraising inflows excluded only if the
  user enters balances net of them — the tool cannot know).
- Zero-cash date = today + runway months (approx, 30.44 days/month).
Estimates only — not financial advice.
"""
import datetime

def _num(value, field, minimum=None, maximum=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError("%s must be a finite number" % field)
    if minimum is not None and n < minimum:
        raise ValueError("%s must be >= %s" % (field, minimum))
    if maximum is not None and n > maximum:
        raise ValueError("%s must be <= %s" % (field, maximum))
    return n

def _inr(n):
    return "{:,.2f}".format(n)

def _opt_num(payload, field, default, minimum=None, maximum=None):
    v = payload.get(field, None)
    if v is None or v == "":
        return default
    return _num(v, field, minimum=minimum, maximum=maximum)

def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    cash = _num(payload.get("cash_on_hand"), "cash_on_hand", minimum=0)
    exp = _num(payload.get("monthly_expenses"), "monthly_expenses", minimum=0)
    rev = _opt_num(payload, "monthly_revenue", 0.0, minimum=0)
    balances = payload.get("monthly_balances", None)
    hist = []
    if balances is not None:
        if not isinstance(balances, list) or not (2 <= len(balances) <= 24):
            raise ValueError("monthly_balances must be a list of 2-24 entries")
        for i, e in enumerate(balances):
            if not isinstance(e, dict):
                raise ValueError("monthly_balances[%d] must be an object" % i)
            label = str(e.get("label", "Month %d" % (i + 1)))[:40]
            bal = _num(e.get("balance"), "monthly_balances[%d].balance" % i, minimum=0)
            hist.append({"label": label, "balance": bal})
    return {"cash_on_hand": cash, "monthly_expenses": exp,
            "monthly_revenue": rev, "monthly_balances": hist}

def build(inp):
    gross = inp["monthly_expenses"]
    net = round(gross - inp["monthly_revenue"], 2)
    cash = inp["cash_on_hand"]
    if net > 0:
        runway = round(cash / net, 1) if cash > 0 else 0.0
        zero = (datetime.date.today() + datetime.timedelta(days=int(round(runway * 30.44)))).isoformat() if cash > 0 else datetime.date.today().isoformat()
        status = "burning cash"
    elif net == 0:
        runway = None; zero = None; status = "break-even — cash is flat"
    else:
        runway = None; zero = None; status = "cash-positive — balance grows by Rs %s/month" % _inr(-net)
    trend = []
    avg_hist_burn = None; trend_dir = None
    hist = inp["monthly_balances"]
    if hist:
        burns = []
        for a, b in zip(hist, hist[1:]):
            burns.append({"label": "%s -> %s" % (a["label"], b["label"]),
                          "burn": round(a["balance"] - b["balance"], 2)})
        trend = burns
        avg_hist_burn = round((hist[0]["balance"] - hist[-1]["balance"]) / (len(hist) - 1), 2)
        if len(burns) >= 2:
            trend_dir = "rising" if burns[-1]["burn"] > burns[0]["burn"] else ("falling" if burns[-1]["burn"] < burns[0]["burn"] else "flat")
    runway_txt = ("%s months" % runway) if runway is not None else "n/a (no net burn)"
    return {
        "title": "Cash burn — net Rs %s/month, runway %s" % (_inr(net), runway_txt),
        "inputs": {"cash_on_hand": cash, "monthly_expenses": gross,
                   "monthly_revenue": inp["monthly_revenue"],
                   "monthly_balances": hist},
        "gross_burn": gross, "net_burn": net, "runway_months": runway,
        "zero_cash_date": zero, "status": status,
        "trend": trend, "avg_historical_burn": avg_hist_burn,
        "trend_direction": trend_dir,
        "breakdown": [
            "Gross burn (total monthly cash expenses): Rs %s" % _inr(gross),
            "Monthly cash revenue: Rs %s" % _inr(inp["monthly_revenue"]),
            "Net burn (gross - revenue): Rs %s/month" % _inr(net),
            "Cash on hand: Rs %s" % _inr(cash),
            "Runway (cash / net burn): %s" % runway_txt,
        ] + (["Zero-cash date at current burn: %s" % zero] if zero else []) +
          (["Average historical monthly burn: Rs %s (%s trend)" % (_inr(avg_hist_burn), trend_dir)] if avg_hist_burn is not None else []),
        "footnotes": [
            "Runway assumes the current net burn stays constant; real burn varies month to month.",
            "Use a trailing 3-month average burn, not a single month, for a steadier runway.",
            "Estimate only — not financial advice. Verify with your accountant.",
        ],
    }

def export_text(result, fmt):
    lines = []
    if fmt == "md":
        lines.append("# " + result["title"]); lines.append("")
        lines.append("**Gross burn:** Rs %s" % _inr(result["gross_burn"]))
        lines.append("**Net burn:** Rs %s/month" % _inr(result["net_burn"]))
        lines.append("**Runway:** %s" % ("%.1f months" % result["runway_months"] if result["runway_months"] is not None else "n/a"))
        lines.append("")
        lines.append("## Breakdown")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        lines.append("## Notes")
        for f in result["footnotes"]:
            lines.append("- " + f)
    else:
        lines.append(result["title"])
        lines.append("Gross burn: Rs %s" % _inr(result["gross_burn"]))
        lines.append("Net burn: Rs %s/month" % _inr(result["net_burn"]))
        lines.append("Runway: %s" % ("%.1f months" % result["runway_months"] if result["runway_months"] is not None else "n/a"))
        lines.append("")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        for f in result["footnotes"]:
            lines.append("- " + f)
    return "\n".join(lines) + "\n"
