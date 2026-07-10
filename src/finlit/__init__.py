"""finlit — a learn-by-reading finance toolkit.

The whole idea: point it at a public company, and instead of a wall of numbers
you get a *narrated* financial statement — every line labelled with what it
means, and the basic ratios computed and explained. Built for learning, so the
code is stdlib-only and reads top-to-bottom.

Typical use::

    from finlit import fetch_company, income_statement, liquidity_ratios

    company = fetch_company("APD")            # Air Products (has a helium business)
    pnl = income_statement(company, quarters=2)
    for line in pnl.lines:
        print(line.label, line.definition, line.values)
"""

from .edgar import Company, fetch_company
from .statements import IncomeStatement, StatementLine, income_statement
from .ratios import (
    RatioResult,
    liquidity_ratios,
    profitability_ratios,
    leverage_ratios,
    efficiency_ratios,
    all_ratios,
)
from .trends import growth_for, notable_moves
from .forecast import Forecast, naive_forecast

__all__ = [
    "Company",
    "fetch_company",
    "IncomeStatement",
    "StatementLine",
    "income_statement",
    "RatioResult",
    "liquidity_ratios",
    "profitability_ratios",
    "leverage_ratios",
    "efficiency_ratios",
    "all_ratios",
    "growth_for",
    "notable_moves",
    "Forecast",
    "naive_forecast",
]

__version__ = "0.1.0"
