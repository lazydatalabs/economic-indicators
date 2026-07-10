"""The basic financial ratios, grouped into four families and explained:

* Liquidity     — can it pay its near-term bills? (balance sheet)
* Profitability — how much of each sales dollar becomes profit? (mostly P&L)
* Leverage      — how much debt, and can it cover the interest?
* Efficiency    — how much sales/throughput per dollar of assets/inventory?

Every ratio carries its formula, a plain-English definition, and a `reading()`
that puts the number in words. Readings are rules of thumb, not gospel — what's
"good" varies a lot by industry, so trend and peers matter more than any single
cutoff. Where a ratio mixes a period figure (a quarter's profit) with a
point-in-time base (assets/equity), we flag that it's a quarterly figure.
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
    category: str = "Liquidity"          # Liquidity / Profitability / Leverage / Efficiency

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


# ---------------------------------------------------------------------------
# Helpers shared by the ratio families below.
# ---------------------------------------------------------------------------
def _series(stmt: IncomeStatement,
            fn: Callable[[date], Optional[float]]) -> Dict[date, Optional[float]]:
    return {p: fn(p) for p in stmt.periods}


def _pct(v: float) -> str:
    return f"{v * 100:.1f}%"


def _margin_reading(v: float) -> str:
    if v >= 0.20:
        return f"{_pct(v)} — healthy: a fat slice of revenue survives to this line."
    if v >= 0.05:
        return f"{_pct(v)} — modest margin; watch it against peers and over time."
    if v >= 0:
        return f"{_pct(v)} — thin: very little of each sales dollar is left here."
    return f"{_pct(v)} — NEGATIVE: this line is losing money."


def _return_reading(v: float) -> str:
    # Values are QUARTERLY (quarter's profit over a point-in-time base), so a rough
    # annualized figure is ~4x — we say so rather than pretend it's annual.
    return f"{_pct(v)} for the quarter (≈{_pct(v * 4)} annualized) — higher is better."


# ---------------------------------------------------------------------------
# Profitability — 'how much of each sales dollar becomes profit?' (P&L-driven)
# ---------------------------------------------------------------------------
def profitability_ratios(stmt: IncomeStatement) -> List[RatioResult]:
    def margin(numerator_key: str) -> Callable[[date], Optional[float]]:
        return lambda p: _safe_div(stmt.value(numerator_key, p), stmt.value("revenue", p))

    def roe(p: date) -> Optional[float]:
        return _safe_div(stmt.value("net_income", p), stmt.value("equity", p))

    def roa(p: date) -> Optional[float]:
        return _safe_div(stmt.value("net_income", p), stmt.value("total_assets", p))

    cat = "Profitability"
    return [
        RatioResult(
            "Gross Margin", "Gross Profit ÷ Revenue",
            "Share of revenue left after the direct cost of the product. The ceiling on "
            "every other margin — a low gross margin caps everything downstream.",
            _series(stmt, margin("gross_profit")), _margin_reading, cat),
        RatioResult(
            "Operating Margin", "Operating Income ÷ Revenue",
            "Share of revenue left after ALL operating costs (but before interest/taxes). "
            "The cleanest read on whether the core operation is profitable.",
            _series(stmt, margin("operating_income")), _margin_reading, cat),
        RatioResult(
            "Net Margin", "Net Income ÷ Revenue",
            "Share of revenue that survives all the way to the bottom line, after "
            "everything — interest and taxes included.",
            _series(stmt, margin("net_income")), _margin_reading, cat),
        RatioResult(
            "Return on Equity (ROE)", "Net Income ÷ Shareholders' Equity",
            "Profit generated per dollar owners have in the business. The headline "
            "'how hard is shareholder money working' number.",
            _series(stmt, roe), _return_reading, cat),
        RatioResult(
            "Return on Assets (ROA)", "Net Income ÷ Total Assets",
            "Profit generated per dollar of everything the company owns — how efficiently "
            "the asset base is turned into profit.",
            _series(stmt, roa), _return_reading, cat),
    ]


# ---------------------------------------------------------------------------
# Leverage — 'how much debt, and can it cover the interest?'
# ---------------------------------------------------------------------------
def leverage_ratios(stmt: IncomeStatement) -> List[RatioResult]:
    def debt_to_equity(p: date) -> Optional[float]:
        return _safe_div(stmt.value("total_liabilities", p), stmt.value("equity", p))

    def interest_coverage(p: date) -> Optional[float]:
        return _safe_div(stmt.value("operating_income", p), stmt.value("interest_expense", p))

    def de_reading(v: float) -> str:
        if v < 1.0:
            return f"{v:.2f}x — more equity than debt; conservatively financed."
        if v <= 2.0:
            return f"{v:.2f}x — moderate leverage; common for capital-heavy industries."
        return f"{v:.2f}x — high leverage: debt is well above equity. Fragile if cash flow dips."

    def cov_reading(v: float) -> str:
        if v >= 3.0:
            return f"{v:.1f}x — operating profit covers interest comfortably."
        if v >= 1.5:
            return f"{v:.1f}x — covers interest, but not a lot of room."
        return f"{v:.1f}x — thin: interest is eating most of operating profit. Watch closely."

    cat = "Leverage"
    return [
        RatioResult(
            "Debt-to-Equity", "Total Liabilities ÷ Shareholders' Equity",
            "How many dollars of debt back each dollar of equity. Higher means more "
            "borrowed money amplifying both gains and risk.",
            _series(stmt, debt_to_equity), de_reading, cat),
        RatioResult(
            "Interest Coverage", "Operating Income ÷ Interest Expense",
            "How many times over the operating profit could pay the period's interest. "
            "Below ~1.5x is a warning the debt load is heavy for the earnings.",
            _series(stmt, interest_coverage), cov_reading, cat),
    ]


# ---------------------------------------------------------------------------
# Efficiency — 'how much sales/throughput per dollar of assets/inventory?'
# ---------------------------------------------------------------------------
def efficiency_ratios(stmt: IncomeStatement) -> List[RatioResult]:
    def asset_turnover(p: date) -> Optional[float]:
        return _safe_div(stmt.value("revenue", p), stmt.value("total_assets", p))

    def inventory_turnover(p: date) -> Optional[float]:
        return _safe_div(stmt.value("cost_of_revenue", p), stmt.value("inventory", p))

    def turn_reading(v: float) -> str:
        return (f"{v:.2f}x for the quarter — higher means the base is being turned into "
                "sales faster. Best judged against peers and prior quarters.")

    cat = "Efficiency"
    return [
        RatioResult(
            "Asset Turnover", "Revenue ÷ Total Assets",
            "Sales generated per dollar of assets this quarter. Capital-heavy businesses "
            "(like gas producers) run low here by nature — trend and peers matter more.",
            _series(stmt, asset_turnover), turn_reading, cat),
        RatioResult(
            "Inventory Turnover", "Cost of Revenue ÷ Inventory",
            "How many times inventory was sold through this quarter. Higher usually means "
            "less cash tied up in unsold product.",
            _series(stmt, inventory_turnover), turn_reading, cat),
    ]


def all_ratios(stmt: IncomeStatement) -> List[RatioResult]:
    """Every ratio family, flat, in a sensible reading order."""
    return (liquidity_ratios(stmt) + profitability_ratios(stmt)
            + leverage_ratios(stmt) + efficiency_ratios(stmt))
