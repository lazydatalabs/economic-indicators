"""Export to CSV for Tableau.

Tableau is happiest with *tidy* (a.k.a. long) data: one row per observation,
not a grid. So instead of a column per quarter, we emit:

    ticker, company, statement, line_item, definition, period_end, value

That shape lets Tableau pivot, filter by period, and colour by line item without
any reshaping. The ratios export follows the same idea.
"""

from __future__ import annotations

import csv
from typing import List, TextIO

from .ratios import RatioResult
from .statements import IncomeStatement


def write_statement_csv(stmt: IncomeStatement, fh: TextIO) -> int:
    """Write the P&L + balance-sheet lines in tidy form. Returns rows written."""
    writer = csv.writer(fh)
    writer.writerow(
        ["ticker", "company", "statement", "line_item",
         "definition", "period_end", "value"]
    )
    rows = 0
    sections = [("Income Statement", stmt.lines),
                ("Balance Sheet", stmt.balance_lines)]
    for statement_name, lines in sections:
        for line in lines:
            for period in stmt.periods:
                if period in line.values:
                    writer.writerow([
                        stmt.company.ticker, stmt.company.name, statement_name,
                        line.label, line.definition,
                        period.isoformat(), f"{line.values[period]:.4f}",
                    ])
                    rows += 1
    return rows


def write_ratios_csv(stmt: IncomeStatement, ratios: List[RatioResult], fh: TextIO) -> int:
    """Write computed ratios in tidy form. Returns rows written."""
    writer = csv.writer(fh)
    writer.writerow(
        ["ticker", "company", "category", "ratio", "formula",
         "definition", "period_end", "value", "reading"]
    )
    rows = 0
    for ratio in ratios:
        for period in stmt.periods:
            value = ratio.values.get(period)
            if value is None:
                continue
            writer.writerow([
                stmt.company.ticker, stmt.company.name, ratio.category,
                ratio.name, ratio.formula, ratio.definition,
                period.isoformat(), f"{value:.4f}", ratio.reading(period),
            ])
            rows += 1
    return rows
