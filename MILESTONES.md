# MILESTONES

A sequenced roadmap. Each milestone should stay small, shippable, and useful for
learning on its own. Check items off as they land.

## ✅ Milestone 1 — Read one company's P&L (shipped)

- [x] Pull quarterly income statement from SEC EDGAR (`companyfacts`, no API key)
- [x] A plain-English **definition on every line**
- [x] Basic **liquidity ratios** — current, quick, cash, working capital — explained
- [x] **Tidy CSV export** for Tableau
- [x] `finlit describe | ratios | export | glossary` CLI
- [x] Offline test suite (fixture-based, no network)

## ✅ Milestone 2 — More ratios & margins (shipped)

- [x] Profitability: gross / operating / net **margins**, ROE, ROA
- [x] Leverage: debt-to-equity, interest coverage
- [x] Efficiency: asset turnover, inventory turnover
- [x] Each with formula, definition, and a plain reading (as with liquidity)
- [x] Pull the balance-sheet concepts these need (assets, liabilities, equity)
- [x] Ratios grouped by category in the CLI and in the Tableau CSV export

## ✅ Milestone 3 — Trends & patterns (shipped)

- [x] Quarter-over-quarter and year-over-year growth per line (date-matched)
- [x] Auto-flag notable moves (revenue accel/decel, margin compression, profit/loss swing)
- [x] Longer history (`--quarters 8/12`) with a compact `finlit trends` view
- [x] Growth CSV export (`*_growth.csv`) for Tableau trajectory charts
- [x] Honest guards: growth off a loss base declines rather than printing a nonsense sign

## ✅ Milestone 4 — Simple forecasts (shipped)

- [x] Naive trailing-growth projection of any P&L line (revenue, net income, …)
- [x] Clearly labelled **educational, not investment advice**
- [x] Shows the assumptions (rates used, mean, s.d.) and a ±1 s.d. error band,
  not just a point estimate; band fans out over the horizon
- [x] `finlit forecast TICKER [--metric] [--ahead N] [--history K]`
- [x] Optional fan-chart CSV export (`--out`) for Tableau

## 🏢 Milestone 5 — Peer & sector comparison

- [ ] Line up several tickers side by side (e.g. APD vs LIN vs XOM)
- [ ] Sector-relative ratio reading (what's "good" varies by industry)
- [ ] Tidy multi-company CSV for Tableau dashboards

## 🌐 Milestone 6 — Beyond EDGAR & macro cross-reference

- [ ] Non-EDGAR data path for foreign filers (e.g. pure-play helium juniors)
- [ ] Cross-reference macro sources: **FRED, BLS, EIA, DOT**
- [ ] First cut of market mapping: players → consumers → gaps → trajectories

---

**How to use this file:** when you finish work, check the boxes, and if scope
shifts, edit the milestone rather than letting the doc drift. `CLAUDE.md` points
here as the source of truth for "what's next."
