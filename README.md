# finlit — learn finance by reading real filings

`finlit` is an open-source, **zero-dependency** Python tool for learning the
basics of financial statements. Point it at a public company and, instead of a
wall of numbers, you get a **narrated** quarterly statement: every line labelled
with what it means, and the basic ratios computed and explained.

It's built as a *learning* tool first. The code is standard-library only and
reads top to bottom, so you can follow exactly how a filing becomes an insight.

> **Data source:** [SEC EDGAR](https://www.sec.gov/edgar)'s free `companyfacts`
> API — no API key, openly licensed, already structured (no PDF scraping).

## What milestone 1 does

- **Pulls the last N quarters of a company's P&L** (income statement) from EDGAR.
- **Puts a definition on every line** — revenue, COGS, gross profit, operating
  income, net income, EPS… so you learn the vocabulary as you read.
- **Explains the numbers** with four families of ratios — **liquidity**
  (current, quick, cash, working capital), **profitability** (margins, ROE, ROA),
  **leverage** (debt-to-equity, interest coverage), and **efficiency** (asset &
  inventory turnover) — each with its formula and a plain reading.
- **Exports tidy CSVs for Tableau** — one row per observation (long format), so
  Tableau can pivot and filter without reshaping.

## Install

```bash
pip install -e .
```

SEC asks automated clients to identify themselves with a contact. Set it either
way — an env var, or a gitignored `.env` file (which the tool auto-loads):

```bash
export FINLIT_USER_AGENT="yourname youremail@example.com"
# — or —
cp .env.example .env      # then edit .env; it is gitignored, never committed
```

## Use

```bash
finlit describe APD              # 2-quarter annotated P&L + ratios
finlit describe XOM --quarters 4 # ExxonMobil, last 4 quarters
finlit ratios APD                # all four ratio families, explained
finlit export APD --out ./data   # write apd_statements.csv + apd_ratios.csv for Tableau
finlit glossary                  # print the term definitions on their own
```

Or from Python:

```python
from finlit import fetch_company, income_statement, liquidity_ratios

company = fetch_company("APD")
pnl = income_statement(company, quarters=2)
for line in pnl.lines:
    print(line.label, "→", line.definition)
for ratio in liquidity_ratios(pnl):
    print(ratio.name, ratio.values)
```

## A note on helium-niche companies

Most **pure-play** helium juniors (Royal Helium, First Helium, Avanti, Renergen,
Desert Mountain) file on the TSXV / ASX / JSE — **not** the SEC — so they aren't
in EDGAR's structured feed. The SEC-filed names with a real helium business are
the diversified ones: **Air Products (APD)**, **Linde (LIN)**, and **ExxonMobil
(XOM)** (which runs the large LaBarge, WY helium facility). The tool works for
any ticker, so if you have a specific SEC-registered filer in mind, point it there.

## Project layout

| Module | Job |
| --- | --- |
| `edgar.py` | Talk to EDGAR: ticker → CIK → the full `companyfacts` blob. |
| `concepts.py` | The curated vocabulary — each line's XBRL tags + plain-English definition. |
| `statements.py` | Turn messy XBRL into a tidy quarter-by-quarter P&L. |
| `ratios.py` | The liquidity ratios, with formulas and readings. |
| `export.py` | Tidy/long CSV output for Tableau. |
| `cli.py` | The `finlit` command line. |

## Where this is heading

Milestone 1 is the foundation for a larger, AI-driven research tool that maps a
**market** → its **players**, **consumers**, **gaps**, and **trajectories**. The
same statement-reading engine, pointed at many companies and cross-referenced
against public macro sources (FRED, BLS, EIA, DOT), is how you get there.

Likely next milestones (see `MILESTONES.md`):

1. ✅ **More ratios** — profitability (margins, ROE/ROA), leverage, efficiency. *(done)*
2. **Trends & patterns** — quarter-over-quarter and year-over-year growth,
   flagged automatically.
3. **Simple forecasts** — clearly-labelled, naive trailing-growth projections
   (for learning what a forecast *is*, not for trading).
4. **Peer comparison** — line up several companies in a sector side by side.

## Development

```bash
pip install -e ".[dev]"
pytest          # offline tests — they use a fixture, no network required
```

## License

Apache-2.0 (see `LICENSE`).
