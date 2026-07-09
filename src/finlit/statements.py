"""Turn the raw companyfacts blob into a tidy, quarter-by-quarter P&L.

The hard part XBRL makes you deal with:

* A single concept holds MANY data points — every period the company ever filed,
  sometimes refiled several times. We keep the most recently *filed* value.
* Income-statement items are reported for a *duration* (a 3-month quarter, but
  also 6/9/12-month year-to-date spans). We keep only the ~3-month ones.
* Balance-sheet items are *instant* snapshots at a date; we take the value at
  each quarter-end.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

from .concepts import INCOME_STATEMENT, BALANCE_SHEET, Concept
from .edgar import Company

# A quarter is ~91 days. Accept a window so we catch 13-week fiscal quarters too.
_MIN_QUARTER_DAYS = 80
_MAX_QUARTER_DAYS = 100


def _parse(d: str) -> date:
    return date.fromisoformat(d)


def _pick_unit(units: Dict[str, list]) -> Optional[list]:
    """Choose the reporting unit. USD for money; USD/shares for per-share (EPS)."""
    for preferred in ("USD", "USD/shares", "shares"):
        if preferred in units:
            return units[preferred]
    return next(iter(units.values()), None)


def _quarterly_values(entries: list) -> Dict[date, float]:
    """From a duration concept's entries, keep one value per quarter-end date.

    Filters to ~3-month spans (drops year-to-date 6/9/12-month figures) and, when
    the same period was filed more than once, keeps the latest filing.
    """
    best: Dict[date, dict] = {}
    for e in entries:
        if "start" not in e or "end" not in e:
            continue
        span = (_parse(e["end"]) - _parse(e["start"])).days
        if not (_MIN_QUARTER_DAYS <= span <= _MAX_QUARTER_DAYS):
            continue
        end = _parse(e["end"])
        prior = best.get(end)
        if prior is None or e.get("filed", "") > prior.get("filed", ""):
            best[end] = e
    return {end: float(e["val"]) for end, e in best.items()}


def _instant_values(entries: list) -> Dict[date, float]:
    """From an instant concept's entries, keep one value per date (latest filed)."""
    best: Dict[date, dict] = {}
    for e in entries:
        if "end" not in e or "start" in e:
            continue
        end = _parse(e["end"])
        prior = best.get(end)
        if prior is None or e.get("filed", "") > prior.get("filed", ""):
            best[end] = e
    return {end: float(e["val"]) for end, e in best.items()}


def _concept_series(company: Company, concept: Concept) -> Dict[date, float]:
    """Resolve a concept to a {period_end: value} series, trying each candidate tag."""
    gaap = company.us_gaap
    for tag in concept.tags:
        node = gaap.get(tag)
        if not node:
            continue
        entries = _pick_unit(node.get("units", {}))
        if not entries:
            continue
        series = (
            _quarterly_values(entries)
            if concept.kind == "duration"
            else _instant_values(entries)
        )
        if series:
            return series
    return {}


@dataclass
class StatementLine:
    concept: Concept
    values: Dict[date, float]  # period_end -> value, for the chosen periods

    @property
    def label(self) -> str:
        return self.concept.label

    @property
    def definition(self) -> str:
        return self.concept.definition


@dataclass
class IncomeStatement:
    company: Company
    periods: List[date]                 # chosen quarter-end dates, newest first
    lines: List[StatementLine]          # P&L lines, in statement order
    balance_lines: List[StatementLine]  # balance-sheet items for the same periods

    def value(self, key: str, period: date) -> Optional[float]:
        """Look up one number by concept key + period end (used by the ratio engine)."""
        for line in self.lines + self.balance_lines:
            if line.concept.key == key:
                return line.values.get(period)
        return None


def _derive_gross_profit(lines: List[StatementLine], periods: List[date]) -> None:
    """Fill Gross Profit = Revenue − Cost of Revenue for periods where it's blank."""
    by_key = {line.concept.key: line for line in lines}
    gross = by_key.get("gross_profit")
    revenue = by_key.get("revenue")
    cost = by_key.get("cost_of_revenue")
    if not (gross and revenue and cost):
        return
    for p in periods:
        if p in gross.values:
            continue
        if p in revenue.values and p in cost.values:
            gross.values[p] = revenue.values[p] - cost.values[p]


def income_statement(company: Company, quarters: int = 2) -> IncomeStatement:
    """Build an N-quarter P&L (default 2) with balance-sheet items for the same dates.

    Period selection is driven by revenue: we take the most recent quarters that
    actually have a top-line number, then line every other concept up to those dates.
    """
    income_series = {c.key: _concept_series(company, c) for c in INCOME_STATEMENT}

    # Anchor the periods on revenue (the one line every P&L has).
    revenue_dates = sorted(income_series.get("revenue", {}).keys(), reverse=True)
    if not revenue_dates:
        # Fall back to whichever income concept has the most quarters on file.
        richest = max(income_series.values(), key=len, default={})
        revenue_dates = sorted(richest.keys(), reverse=True)
    periods = revenue_dates[:quarters]

    lines = [
        StatementLine(c, {p: income_series[c.key][p]
                          for p in periods if p in income_series[c.key]})
        for c in INCOME_STATEMENT
    ]

    # Many filers report Revenue and Cost of Revenue but leave the Gross Profit
    # subtotal untagged. It's a plain identity, so fill it in where it's missing.
    _derive_gross_profit(lines, periods)

    balance_series = {c.key: _concept_series(company, c) for c in BALANCE_SHEET}
    balance_lines = [
        StatementLine(c, {p: balance_series[c.key][p]
                          for p in periods if p in balance_series[c.key]})
        for c in BALANCE_SHEET
    ]

    return IncomeStatement(
        company=company, periods=periods, lines=lines, balance_lines=balance_lines
    )
