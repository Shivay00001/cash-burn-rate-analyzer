# Cash Burn Rate Analyzer

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Monthly expenses + revenue + cash on hand -> gross burn, net burn, runway in months and a zero-cash date, plus a trend from monthly cash balances. **Estimate only — verify with your CA / contract.**

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules (verified 11 Nov 2026)

- Gross burn = total monthly cash operating expenses.
- Net burn = gross burn - monthly cash revenue collected.
- Runway (months) = cash on hand / net burn (only when net burn > 0; if revenue covers expenses there is no runway — cash grows).
- From a balance history: monthly burn = previous balance - current balance; average burn = (first - last balance) / number of intervals.
- Zero-cash date = today + runway months (approx. 30.44 days/month).

Sources (11 Nov 2026 search): indinero.com/blog/burn-rate-vs-runway-explained, profitjets.com, dualentry.com, founderscpa.com — all agree on gross/net burn and runway = cash / net burn.