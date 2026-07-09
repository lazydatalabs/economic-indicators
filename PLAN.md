# PLAN — architecture & approach

## The goal, in two layers

1. **North star:** an AI-driven, adaptive research tool that maps a **market** →
   its **players**, **consumers**, **gaps**, and **trajectories**.
2. **The honest first slice (built):** an open-source, learn-the-basics tool that
   pulls a company's quarterly statements, **defines every line**, **explains the
   basic ratios**, and exports to Tableau.

The bet: "players / consumers / gaps / trajectories" is the *same*
statement-reading engine, pointed at many companies and cross-referenced against
public macro data. So we make single-company reading excellent first.

## Principles

- **Learning-first.** The reader is learning finance. Every number is explained;
  the code is legible top-to-bottom.
- **Zero dependencies.** Standard library only — trivial to install, nothing
  hidden. (Analysis-heavy extras like pandas belong behind an optional export
  path, never in the core.)
- **Open data.** SEC EDGAR `companyfacts`: free, no key, openly licensed,
  structured XBRL — no PDF scraping.
- **Tidy output.** Everything exports long/tidy so Tableau (and pandas later)
  ingest it without reshaping.
- **Honest about limits.** Naive forecasts are labelled naive. Missing data shows
  as missing, never guessed.

## Data flow

```
ticker
  │  edgar.py        resolve ticker → CIK, download companyfacts JSON
  ▼
raw XBRL facts
  │  concepts.py     curated tags + definitions per line item
  │  statements.py   pick real quarters (drop YTD spans), dedup to latest filing,
  │                  derive missing subtotals (e.g. gross profit)
  ▼
tidy N-quarter statement
  │  ratios.py       liquidity ratios + plain readings
  │  export.py       tidy/long CSV
  ▼
CLI output  /  Tableau CSVs
```

## Key design decisions

- **Anchor periods on revenue.** The statement's periods are the most recent
  quarters that actually have a top-line number; every other line aligns to those
  dates. This avoids mixing mismatched period sets.
- **Candidate-tag lists.** Filers tag the same idea differently
  (`Revenues` vs `RevenueFromContractWithCustomerExcludingAssessedTax`), so each
  concept lists candidate tags best-first and takes the first that resolves.
- **Duration vs instant.** Income items are 3-month *durations* (we filter out
  6/9/12-month YTD spans); balance-sheet items are *instant* snapshots at
  period-end. Ratios join the two at the same date.
- **I/O at the edges.** Network lives in `edgar.py`, files/print in
  `export.py`/`cli.py`; the middle is pure and unit-testable offline.

## Known limitations (by design, for now)

- **US filers only.** EDGAR won't have pure-play helium juniors that file on
  TSXV/ASX/JSE. Non-EDGAR sources are a future milestone, not milestone 1.
- **Basic ratios only.** Liquidity today; profitability/leverage/efficiency next.
- **No forecasting yet.** When added, it will be explicitly naive and for
  learning, not trading.

## Toward the north star

Public macro sources named in the original project theory — **FRED, BLS, EIA,
DOT** — become the cross-reference layer: company trajectories read against
sector demand, input costs, and logistics bottlenecks. That is how single-company
reading becomes market mapping. Sequenced in `MILESTONES.md`.
