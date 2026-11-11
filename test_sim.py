#!/usr/bin/env python3
"""Sim tests for Cash Burn Rate Analyzer (no server, no LLM).

Run: python3 test_sim.py
"""
import sys

import burn_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def main():

    # acceptance: cash 12L, exp 1.5L, rev 60k -> net 90k, runway 13.3
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 1200000, "monthly_expenses": 150000,
        "monthly_revenue": 60000}))
    check("net 90000", r["net_burn"] == 90000, str(r["net_burn"]))
    check("gross 150000", r["gross_burn"] == 150000)
    check("runway 13.3", abs(r["runway_months"] - 13.3) < 0.05, str(r["runway_months"]))
    check("status burning", r["status"] == "burning cash")
    # cash-positive: revenue > expenses -> no runway, grows
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 500000, "monthly_expenses": 80000,
        "monthly_revenue": 100000}))
    check("cash-positive net -20000", r["net_burn"] == -20000)
    check("cash-positive runway None", r["runway_months"] is None)
    # break-even
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 500000, "monthly_expenses": 80000,
        "monthly_revenue": 80000}))
    check("break-even net 0", r["net_burn"] == 0 and r["runway_months"] is None)
    # zero cash -> runway 0
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 0, "monthly_expenses": 50000, "monthly_revenue": 0}))
    check("zero cash runway 0", r["runway_months"] == 0.0)
    # trend from balances: 15L -> 14.1L -> 13.2L = 90k/month avg, flat trend
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 1320000, "monthly_expenses": 150000,
        "monthly_revenue": 60000,
        "monthly_balances": [{"label": "Jan", "balance": 1500000},
                             {"label": "Feb", "balance": 1410000},
                             {"label": "Mar", "balance": 1320000}]}))
    check("trend avg 90000", r["avg_historical_burn"] == 90000.0, str(r["avg_historical_burn"]))
    check("trend 2 intervals", len(r["trend"]) == 2)
    check("trend flat", r["trend_direction"] == "flat")
    # rising trend
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 100000, "monthly_expenses": 50000, "monthly_revenue": 0,
        "monthly_balances": [{"label": "A", "balance": 300000},
                             {"label": "B", "balance": 250000},
                             {"label": "C", "balance": 100000}]}))
    check("trend rising", r["trend_direction"] == "rising")
    # validation
    for bad, why in [
            ({"cash_on_hand": -1, "monthly_expenses": 100, "monthly_revenue": 0}, "negative cash"),
            ({"cash_on_hand": 100, "monthly_expenses": -5, "monthly_revenue": 0}, "negative expenses"),
            ({"cash_on_hand": 100, "monthly_expenses": 100, "monthly_revenue": -1}, "negative revenue"),
            ({"cash_on_hand": 100, "monthly_expenses": 100,
              "monthly_balances": [{"label": "A", "balance": 1}]}, "only 1 balance"),
            ("not a dict", "non-dict"),
    ]:
        try:
            burn_engine.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    # export renders
    r = burn_engine.build(burn_engine.parse_inputs({
        "cash_on_hand": 1200000, "monthly_expenses": 150000, "monthly_revenue": 60000}))
    md = burn_engine.export_text(r, "md")
    check("export md has runway", "13.3" in md, md[:200])
    check("export txt has net", "90,000.00" in burn_engine.export_text(r, "txt"))

    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
