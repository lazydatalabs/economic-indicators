"""The curated vocabulary of the tool.

XBRL has thousands of tags and companies don't all use the same one for the
same idea (e.g. "Revenue" might be tagged ``Revenues`` at one filer and
``RevenueFromContractWithCustomerExcludingAssessedTax`` at another). So for each
line we care about, we list the candidate tags in priority order and attach a
plain-English definition. This is deliberately *small* and *basic* — it's a
learning tool, not a full XBRL parser.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Concept:
    key: str            # our internal, stable name
    label: str          # how it prints on the statement
    definition: str     # plain-English, one or two sentences
    tags: List[str]     # candidate us-gaap XBRL tags, best first
    kind: str           # "duration" (income/flow) or "instant" (balance snapshot)


# ---------------------------------------------------------------------------
# The Profit & Loss (income statement) — the star of milestone 1.
# These are all "duration" concepts: they measure activity OVER a period.
# ---------------------------------------------------------------------------
INCOME_STATEMENT: List[Concept] = [
    Concept(
        "revenue", "Revenue",
        "The total money earned from selling goods/services in the period, before "
        "any costs. Also called the 'top line'. For a helium/gas producer this is "
        "volumes sold times realized price.",
        ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
         "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
        "duration",
    ),
    Concept(
        "cost_of_revenue", "Cost of Revenue",
        "The direct cost of producing what was sold — for a gas producer: extraction, "
        "processing, and the energy to run the plant. Revenue minus this is gross profit.",
        ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
        "duration",
    ),
    Concept(
        "gross_profit", "Gross Profit",
        "Revenue minus cost of revenue. What's left to cover overhead, R&D, interest, "
        "and taxes. A thin gross margin means the core product barely pays for itself.",
        ["GrossProfit"],
        "duration",
    ),
    Concept(
        "rd_expense", "Research & Development",
        "Money spent developing new capability. In energy this is often exploration "
        "or new-extraction technology — a bet on future, not current, revenue.",
        ["ResearchAndDevelopmentExpense"],
        "duration",
    ),
    Concept(
        "sga_expense", "Selling, General & Admin (SG&A)",
        "The cost of running the company that isn't tied to producing the product: "
        "salaries, offices, marketing, legal.",
        ["SellingGeneralAndAdministrativeExpense",
         "GeneralAndAdministrativeExpense"],
        "duration",
    ),
    Concept(
        "operating_income", "Operating Income",
        "Profit from the core business after operating costs but BEFORE interest and "
        "taxes. A clean read on whether the actual operation makes money.",
        ["OperatingIncomeLoss"],
        "duration",
    ),
    Concept(
        "interest_expense", "Interest Expense",
        "The cost of the company's debt for the period. High interest against thin "
        "operating income is a classic leverage warning sign.",
        ["InterestExpense", "InterestExpenseNonoperating"],
        "duration",
    ),
    Concept(
        "pretax_income", "Pre-Tax Income",
        "Income after interest but before income taxes.",
        ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
         "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
        "duration",
    ),
    Concept(
        "income_tax", "Income Tax Expense",
        "Taxes owed on the period's profit.",
        ["IncomeTaxExpenseBenefit"],
        "duration",
    ),
    Concept(
        "net_income", "Net Income",
        "The 'bottom line' — what remains after every cost, interest, and tax. This is "
        "what belongs to shareholders and flows into retained earnings.",
        ["NetIncomeLoss", "ProfitLoss"],
        "duration",
    ),
    Concept(
        "eps_basic", "EPS (Basic)",
        "Net income divided by the average shares outstanding — profit per share.",
        ["EarningsPerShareBasic"],
        "duration",
    ),
    Concept(
        "eps_diluted", "EPS (Diluted)",
        "Like basic EPS, but assumes all options/convertibles are exercised — a more "
        "conservative, 'fully loaded' per-share number.",
        ["EarningsPerShareDiluted"],
        "duration",
    ),
]


# ---------------------------------------------------------------------------
# Balance-sheet items we need to EXPLAIN the numbers (liquidity ratios).
# These are "instant" concepts: a snapshot AT the period-end date.
# ---------------------------------------------------------------------------
BALANCE_SHEET: List[Concept] = [
    Concept(
        "current_assets", "Current Assets",
        "Assets expected to turn into cash within a year: cash, receivables, inventory. "
        "The numerator of most liquidity ratios.",
        ["AssetsCurrent"],
        "instant",
    ),
    Concept(
        "cash", "Cash & Equivalents",
        "The most liquid asset — actual cash and things that are as good as cash.",
        ["CashAndCashEquivalentsAtCarryingValue",
         "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
        "instant",
    ),
    Concept(
        "short_term_investments", "Short-Term Investments",
        "Marketable securities that can be sold quickly for cash.",
        ["ShortTermInvestments", "MarketableSecuritiesCurrent"],
        "instant",
    ),
    Concept(
        "receivables", "Accounts Receivable",
        "Money customers owe but haven't paid yet. Liquid-ish: usually collected within months.",
        ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"],
        "instant",
    ),
    Concept(
        "inventory", "Inventory",
        "Unsold product and materials. Counted in current assets but EXCLUDED from the "
        "quick ratio because it can be slow/hard to sell at full value.",
        ["InventoryNet"],
        "instant",
    ),
    Concept(
        "current_liabilities", "Current Liabilities",
        "Bills due within a year: payables, short-term debt. The denominator of the "
        "liquidity ratios.",
        ["LiabilitiesCurrent"],
        "instant",
    ),
    Concept(
        "total_assets", "Total Assets",
        "Everything the company owns — current assets plus long-term assets like plant "
        "and equipment. The base for return-on-assets and asset-turnover.",
        ["Assets"],
        "instant",
    ),
    Concept(
        "total_liabilities", "Total Liabilities",
        "Everything the company owes — current bills plus long-term debt. Total assets "
        "minus total liabilities is shareholders' equity.",
        ["Liabilities"],
        "instant",
    ),
    Concept(
        "equity", "Shareholders' Equity",
        "What would be left for owners after paying every liability: assets − liabilities. "
        "The base for return-on-equity and debt-to-equity.",
        ["StockholdersEquity",
         "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
        "instant",
    ),
]


ALL_CONCEPTS = INCOME_STATEMENT + BALANCE_SHEET
