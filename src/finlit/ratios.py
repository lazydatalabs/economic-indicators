"""The basic liquidity ratios — 'can this company pay its bills?' — explained.

Liquidity ratios all compare current assets (cash coming in soon) against
current liabilities (bills due soon). They come off the BALANCE SHEET, not the
P&L — a common early point of confusion, so we say so out loud.

Rule-of-thumb reading (not gospel; varies by industry):

* > 1.0  — more short-term assets than short-term bills. Generally healthy.
* ~ 1.0  — right at the line.
* < 1.0  — may need to raise cash or roll over debt to cover near-term bills.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable, Dict, List, Optional

from .statements import IncomeStatement


@dataclass
class RatioResult:
    name: str
    formula: str
    definition: str
    values: Dict[date, Optional[float]]  # period_end -> ratio (None if data missing)
    interpret: Callable[[float], str]

    def reading(self, period: date) -> str:
        v = self.values.get(period)
        return "n/a (missing data)" if v is None else self.interpret(v)


def _safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def _liquidity_reading(v: float) -> str:
    if v >= 1.5:
        return f"{v:.2f} — comfortable cushion of short-term assets over bills."
    if v >= 1.0:
        return f"{v:.2f} — covers near-term bills, but not much slack."
    return f"{v:.2f} — below 1.0: short-term bills exceed liquid assets. Watch closely."


def liquidity_ratios(stmt: IncomeStatement) -> List[RatioResult]:
    """Compute current ratio, quick ratio, cash ratio, and working capital."""
    periods = stmt.periods

    def series(fn: Callable[[date], Optional[float]]) -> Dict[date, Optional[float]]:
        return {p: fn(p) for p in periods}

    def current_ratio(p: date) -> Optional[float]:
        return _safe_div(stmt.value("current_assets", p),
                         stmt.value("current_liabilities", p))

    def quick_ratio(p: date) -> Optional[float]:
        ca = stmt.value("current_assets", p)
        inv = stmt.value("inventory", p) or 0.0
        return _safe_div(None if ca is None else ca - inv,
                         stmt.value("current_liabilities", p))

    def cash_ratio(p: date) -> Optional[float]:
        cash = stmt.value("cash", p)
        sti = stmt.value("short_term_investments", p) or 0.0
        return _safe_div(None if cash is None else cash + sti,
                         stmt.value("current_liabilities", p))

    def working_capital(p: date) -> Optional[float]:
        ca = stmt.value("current_assets", p)
        cl = stmt.value("current_liabilities", p)
        return None if ca is None or cl is None else ca - cl

    def wc_reading(v: float) -> str:
        if v >= 0:
            return f"${v:,.0f} — positive buffer of current assets over current bills."
        return f"${v:,.0f} — NEGATIVE: current bills exceed current assets."

    return [
        RatioResult(
            "Current Ratio",
            "Current Assets ÷ Current Liabilities",
            "The broadest liquidity check: every dollar of near-term bills, how many "
            "dollars of near-term assets stand behind it?",
            series(current_ratio), _liquidity_reading,
        ),
        RatioResult(
            "Quick Ratio (Acid Test)",
            "(Current Assets − Inventory) ÷ Current Liabilities",
            "Stricter than the current ratio: it drops inventory, since inventory can "
            "be slow to sell. Tests whether the company can pay bills WITHOUT selling stock.",
            series(quick_ratio), _liquidity_reading,
        ),
        RatioResult(
            "Cash Ratio",
            "(Cash + Short-Term Investments) ÷ Current Liabilities",
            "The most conservative test: only truly liquid assets count. Rarely above "
            "1.0 and that's fine — it's a worst-case 'pay everything today' view.",
            series(cash_ratio), _liquidity_reading,
        ),
        RatioResult(
            "Working Capital",
            "Current Assets − Current Liabilities",
            "Not a ratio but a dollar amount: the cash buffer funding day-to-day "
            "operations. Positive is the comfortable norm.",
            series(working_capital), wc_reading,
        ),
    ]
