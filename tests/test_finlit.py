"""Offline tests — they use a fixture, so no network / EDGAR call is made."""

import json
import os
from datetime import date

import pytest

from finlit import edgar
from finlit.edgar import Company
from finlit.statements import income_statement
from finlit.ratios import liquidity_ratios
from finlit import export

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


def test_missing_data_yields_none_not_crash(company):
    # Fixture has no operating income; its line should simply be empty, no error.
    stmt = income_statement(company, quarters=2)
    op = next(l for l in stmt.lines if l.concept.key == "operating_income")
    assert op.values == {}
