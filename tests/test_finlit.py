"""Offline tests — they use a fixture, so no network / EDGAR call is made."""

import json
import os
from datetime import date

import pytest

from finlit import edgar
from finlit.edgar import Company
from finlit.statements import income_statement
from finlit.ratios import (
    liquidity_ratios,
    profitability_ratios,
    leverage_ratios,
    efficiency_ratios,
    all_ratios,
)
from finlit import export
from finlit import trends
from finlit import forecast

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample_companyfacts.json")

Q1 = date(2024, 3, 31)
Q2 = date(2024, 6, 30)


@pytest.fixture
def company():
    with open(FIXTURE) as fh:
        facts = json.load(fh)
    return Company(ticker="HTEC", cik=9999999, name="Helium Test Energy Corp", facts=facts)


def test_periods_are_two_most_recent_quarters(company):
    stmt = income_statement(company, quarters=2)
    assert stmt.periods == [Q2, Q1]  # newest first


def test_drops_year_to_date_and_keeps_quarterly_revenue(company):
    # Fixture has a 6-month YTD revenue row that must NOT be selected.
    stmt = income_statement(company, quarters=2)
    revenue = next(l for l in stmt.lines if l.concept.key == "revenue")
    assert revenue.values[Q1] == 500_000_000
    assert revenue.values[Q2] == 550_000_000


def test_keeps_latest_filing_when_duplicated(company):
    # Q2 net income was filed twice; the later filing (90M) wins over 85M.
    stmt = income_statement(company, quarters=2)
    net = next(l for l in stmt.lines if l.concept.key == "net_income")
    assert net.values[Q2] == 90_000_000


def test_current_ratio(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in liquidity_ratios(stmt)}
    # Q2: current assets 420M / current liabilities 250M = 1.68
    assert ratios["Current Ratio"].values[Q2] == pytest.approx(1.68, abs=0.01)


def test_quick_ratio_excludes_inventory(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in liquidity_ratios(stmt)}
    # Q2: (420M - 120M inventory) / 250M = 1.20
    assert ratios["Quick Ratio (Acid Test)"].values[Q2] == pytest.approx(1.20, abs=0.01)


def test_working_capital_is_dollar_amount(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in liquidity_ratios(stmt)}
    assert ratios["Working Capital"].values[Q2] == 420_000_000 - 250_000_000


def test_gross_margin_uses_derived_gross_profit(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in profitability_ratios(stmt)}
    # Q2: gross profit (550M rev - 320M cost = 230M) / 550M revenue = 0.4182
    assert ratios["Gross Margin"].values[Q2] == pytest.approx(0.4182, abs=0.001)


def test_return_on_equity(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in profitability_ratios(stmt)}
    # Q2: net income 90M / equity 420M = 0.2143
    assert ratios["Return on Equity (ROE)"].values[Q2] == pytest.approx(0.2143, abs=0.001)


def test_debt_to_equity(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in leverage_ratios(stmt)}
    # Q2: total liabilities 630M / equity 420M = 1.5
    assert ratios["Debt-to-Equity"].values[Q2] == pytest.approx(1.5, abs=0.001)


def test_interest_coverage(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in leverage_ratios(stmt)}
    # Q2: operating income 140M / interest 20M = 7.0
    assert ratios["Interest Coverage"].values[Q2] == pytest.approx(7.0, abs=0.001)


def test_inventory_turnover(company):
    stmt = income_statement(company, quarters=2)
    ratios = {r.name: r for r in efficiency_ratios(stmt)}
    # Q2: cost of revenue 320M / inventory 120M = 2.667
    assert ratios["Inventory Turnover"].values[Q2] == pytest.approx(2.667, abs=0.001)


def test_all_ratios_covers_four_categories(company):
    stmt = income_statement(company, quarters=2)
    categories = {r.category for r in all_ratios(stmt)}
    assert categories == {"Liquidity", "Profitability", "Leverage", "Efficiency"}


def test_ratios_csv_has_category_column(company, tmp_path):
    stmt = income_statement(company, quarters=2)
    out = tmp_path / "r.csv"
    with open(out, "w", newline="") as fh:
        export.write_ratios_csv(stmt, all_ratios(stmt), fh)
    header = out.read_text().splitlines()[0]
    assert header.split(",")[:3] == ["ticker", "company", "category"]


def test_statement_csv_is_tidy(company, tmp_path):
    stmt = income_statement(company, quarters=2)
    out = tmp_path / "s.csv"
    with open(out, "w", newline="") as fh:
        rows = export.write_statement_csv(stmt, fh)
    assert rows > 0
    header = out.read_text().splitlines()[0]
    assert header.split(",") == [
        "ticker", "company", "statement", "line_item",
        "definition", "period_end", "value",
    ]


def test_dotenv_loads_when_env_unset(tmp_path, monkeypatch):
    monkeypatch.delenv("FINLIT_USER_AGENT", raising=False)
    (tmp_path / ".env").write_text('FINLIT_USER_AGENT="Tester test@example.com"\n')
    monkeypatch.chdir(tmp_path)
    assert edgar._user_agent() == "Tester test@example.com"


def test_real_env_overrides_dotenv(tmp_path, monkeypatch):
    # An explicit environment variable must win over the .env file.
    monkeypatch.setenv("FINLIT_USER_AGENT", "Real real@example.com")
    (tmp_path / ".env").write_text('FINLIT_USER_AGENT="Dotenv dotenv@example.com"\n')
    monkeypatch.chdir(tmp_path)
    assert edgar._user_agent() == "Real real@example.com"


def test_qoq_growth_matches_by_date():
    periods = [date(2024, 6, 30), date(2024, 3, 31)]
    values = {date(2024, 6, 30): 110.0, date(2024, 3, 31): 100.0}
    g = trends.line_growth(values, periods, trends._QOQ)
    assert g[date(2024, 6, 30)] == pytest.approx(0.10)
    assert g[date(2024, 3, 31)] is None  # nothing a quarter before the oldest


def test_yoy_growth_matches_year_ago():
    periods = [date(2025, 3, 31), date(2024, 3, 31)]
    values = {date(2025, 3, 31): 120.0, date(2024, 3, 31): 100.0}
    g = trends.line_growth(values, periods, trends._YOY)
    assert g[date(2025, 3, 31)] == pytest.approx(0.20)


def test_growth_declines_on_negative_base():
    # Growth off a prior loss isn't a meaningful %, so it must be None, not a sign.
    periods = [date(2024, 6, 30), date(2024, 3, 31)]
    values = {date(2024, 6, 30): 50.0, date(2024, 3, 31): -10.0}
    g = trends.line_growth(values, periods, trends._QOQ)
    assert g[date(2024, 6, 30)] is None


def test_notable_moves_flags_revenue(company):
    # Fixture revenue rises 500M -> 550M QoQ, so a revenue move should be flagged.
    stmt = income_statement(company, quarters=2)
    moves = trends.notable_moves(stmt)
    assert any("Revenue" in m for m in moves)


def test_growth_csv_columns(company, tmp_path):
    stmt = income_statement(company, quarters=2)
    out = tmp_path / "g.csv"
    with open(out, "w", newline="") as fh:
        export.write_growth_csv(stmt, fh)
    header = out.read_text().splitlines()[0].split(",")
    assert header == ["ticker", "company", "line_item",
                      "period_end", "value", "qoq_growth", "yoy_growth"]


def _stmt_with(rev, ni, periods):
    """Build a minimal IncomeStatement with just revenue + net income lines."""
    from finlit.statements import IncomeStatement, StatementLine
    from finlit.concepts import INCOME_STATEMENT
    by_key = {c.key: c for c in INCOME_STATEMENT}
    lines = [StatementLine(by_key["revenue"], rev),
             StatementLine(by_key["net_income"], ni)]
    return IncomeStatement(Company("T", 1, "Test Co", {}), periods, lines, [])


def test_margin_flag_suppressed_when_base_is_a_loss():
    # Profit now vs a loss a year ago: "expanded Npp" would be misleading, so skip it.
    p0, p1 = date(2026, 3, 31), date(2025, 3, 31)
    stmt = _stmt_with({p0: 100.0, p1: 100.0}, {p0: 20.0, p1: -30.0}, [p0, p1])
    moves = trends.notable_moves(stmt)
    assert not any("margin" in m.lower() for m in moves)
    assert any("profit" in m.lower() for m in moves)  # told as a profit/loss swing


def test_margin_flag_fires_when_both_quarters_profitable():
    p0, p1 = date(2026, 3, 31), date(2025, 3, 31)
    stmt = _stmt_with({p0: 100.0, p1: 100.0}, {p0: 25.0, p1: 20.0}, [p0, p1])
    moves = trends.notable_moves(stmt)
    assert any("margin expanded" in m.lower() for m in moves)


def test_forecast_rolls_average_growth_forward(company):
    # Fixture revenue 500M -> 550M is +10% QoQ; one rate, so band collapses to point.
    stmt = income_statement(company, quarters=2)
    fc = forecast.naive_forecast(stmt, key="revenue", steps=1, history=4)
    assert fc.ok
    assert fc.projections[0].point == pytest.approx(550_000_000 * 1.10, rel=1e-6)
    assert fc.sd_growth == 0.0
    assert fc.projections[0].low == fc.projections[0].high  # no spread from one rate


def test_forecast_band_widens_with_variable_growth():
    p = [date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30)]
    # +20% then 0%: mean +10%, non-zero s.d., so low < point < high.
    stmt = _stmt_with({p[0]: 100.0, p[1]: 120.0, p[2]: 120.0},
                      {p[0]: 10.0, p[1]: 10.0, p[2]: 10.0}, list(reversed(p)))
    fc = forecast.naive_forecast(stmt, key="revenue", steps=1, history=4)
    assert fc.sd_growth > 0
    assert fc.projections[0].low < fc.projections[0].point < fc.projections[0].high


def test_forecast_without_history_is_not_ok(company):
    # R&D isn't in the fixture, so there's nothing to project.
    stmt = income_statement(company, quarters=2)
    fc = forecast.naive_forecast(stmt, key="rd_expense")
    assert not fc.ok
    assert fc.projections == []


def test_forecast_csv_has_actual_and_forecast_rows(company, tmp_path):
    stmt = income_statement(company, quarters=2)
    fc = forecast.naive_forecast(stmt, key="revenue", steps=2)
    line = next(l for l in stmt.lines if l.concept.key == "revenue")
    out = tmp_path / "f.csv"
    with open(out, "w", newline="") as fh:
        export.write_forecast_csv(stmt, fc, line, fh)
    body = out.read_text().splitlines()
    assert body[0].split(",") == ["ticker", "company", "metric", "period_end",
                                  "kind", "value", "low", "high"]
    kinds = {row.split(",")[4] for row in body[1:]}
    assert kinds == {"actual", "forecast"}


def test_missing_data_yields_none_not_crash(company):
    # Fixture has no R&D line; it should simply be empty, no error.
    stmt = income_statement(company, quarters=2)
    rd = next(l for l in stmt.lines if l.concept.key == "rd_expense")
    assert rd.values == {}
