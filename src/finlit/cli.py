"""The `finlit` command line — the learning surface.

    finlit describe APD              # 2-quarter P&L with a definition on every line
    finlit describe LIN --quarters 4
    finlit ratios APD                # liquidity + profitability + leverage + efficiency
    finlit trends APD --quarters 8   # QoQ growth per line + notable moves
    finlit trends APD --yoy          # year-over-year instead
    finlit forecast APD --ahead 2    # naive trailing-growth projection (educational)
    finlit export APD --out ./data   # tidy CSVs for Tableau
    finlit glossary                  # just the vocabulary
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from .concepts import INCOME_STATEMENT, BALANCE_SHEET
from .edgar import EdgarError, fetch_company
from .export import (
    write_forecast_csv,
    write_growth_csv,
    write_ratios_csv,
    write_statement_csv,
)
from .forecast import naive_forecast
from .ratios import all_ratios
from .statements import IncomeStatement, income_statement
from .trends import growth_for, key_lines, notable_moves


_LABEL_W = 32   # width of the line-item label column
_COL_W = 18     # width of each period's number column


def _fmt(value: Optional[float]) -> str:
    if value is None:
        return f"{'—':>{_COL_W}}"
    if abs(value) < 1000:          # per-share figures like EPS
        return f"{value:>{_COL_W},.2f}"
    return f"{value:>{_COL_W},.0f}"


def _print_statement(stmt: IncomeStatement) -> None:
    cols = stmt.periods
    print(f"\n{stmt.company.name}  ({stmt.company.ticker}, CIK {stmt.company.cik})")
    if not cols:
        print("  No quarterly data found on EDGAR for this filer.")
        return
    header = " " * _LABEL_W + "".join(f"{c.isoformat():>{_COL_W}}" for c in cols)
    print("\nINCOME STATEMENT (P&L)  — figures as reported (USD)")
    print(header)
    print(" " * _LABEL_W + "-" * (_COL_W * len(cols)))
    for line in stmt.lines:
        cells = "".join(_fmt(line.values.get(c)) for c in cols)
        print(f"{line.label:<{_LABEL_W}}{cells}")
        print(f"    ↳ {line.definition}")


_CATEGORY_BLURB = {
    "Liquidity": "can it pay its near-term bills? (from the balance sheet)",
    "Profitability": "how much of each sales dollar becomes profit?",
    "Leverage": "how much debt, and can it cover the interest?",
    "Efficiency": "how much sales per dollar of assets/inventory?",
}


def _print_ratios(stmt: IncomeStatement) -> None:
    current_category = None
    for ratio in all_ratios(stmt):
        if ratio.category != current_category:
            current_category = ratio.category
            blurb = _CATEGORY_BLURB.get(current_category, "")
            print(f"\n{current_category.upper()} — {blurb}")
        print(f"\n  {ratio.name}   [{ratio.formula}]")
        print(f"      {ratio.definition}")
        for period in stmt.periods:
            print(f"        {period.isoformat()}:  {ratio.reading(period)}")


def _fmt_pct(v: Optional[float]) -> str:
    return f"{'—':>9}" if v is None else f"{v * 100:>+8.1f}%"


def _print_trends(stmt: IncomeStatement, mode: str) -> None:
    lines = key_lines(stmt)
    label = "year-over-year (YoY)" if mode == "yoy" else "quarter-over-quarter (QoQ)"
    print(f"\nTREND — growth {label}, newest first")
    if len(stmt.periods) < 2:
        print("  Need at least two quarters to compute growth (try --quarters 8).")
        return
    header = f"  {'period':<12}" + "".join(f"{l.label[:9]:>10}" for l in lines)
    print(header)
    print("  " + "-" * (12 + 10 * len(lines)))
    growths = {l.concept.key: growth_for(l, stmt.periods, mode) for l in lines}
    for p in stmt.periods:
        cells = "".join(f"{_fmt_pct(growths[l.concept.key].get(p)):>10}" for l in lines)
        print(f"  {p.isoformat():<12}{cells}")

    moves = notable_moves(stmt)
    if moves:
        print("\nNOTABLE MOVES")
        for m in moves:
            print(f"  • {m}")


def _cmd_trends(args: argparse.Namespace) -> int:
    stmt = income_statement(fetch_company(args.ticker), quarters=args.quarters)
    print(f"\n{stmt.company.name}  ({stmt.company.ticker})")
    _print_trends(stmt, mode="yoy" if args.yoy else "qoq")
    return 0


def _cmd_describe(args: argparse.Namespace) -> int:
    stmt = income_statement(fetch_company(args.ticker), quarters=args.quarters)
    _print_statement(stmt)
    if not args.no_ratios:
        _print_ratios(stmt)
    return 0


def _cmd_ratios(args: argparse.Namespace) -> int:
    stmt = income_statement(fetch_company(args.ticker), quarters=args.quarters)
    print(f"\n{stmt.company.name}  ({stmt.company.ticker})")
    _print_ratios(stmt)
    return 0


def _money(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.2f}"


def _cmd_forecast(args: argparse.Namespace) -> int:
    stmt = income_statement(fetch_company(args.ticker), quarters=args.history + 4)
    fc = naive_forecast(stmt, key=args.metric, steps=args.ahead, history=args.history)
    print(f"\n{stmt.company.name}  ({stmt.company.ticker})")
    print(f"\nFORECAST — {fc.label}  ({fc.method}, educational)")
    if not fc.ok:
        print("  Not enough quarterly history to project. Try a different metric/ticker.")
        return 0
    rates = ", ".join(f"{r * 100:+.1f}%" for r in fc.growth_rates)
    print(f"  Based on last {fc.window} QoQ growth rate(s): [{rates}]")
    print(f"  Average growth {fc.mean_growth * 100:+.1f}%  (±{fc.sd_growth * 100:.1f}% 1 s.d.)")
    print(f"  Last actual {fc.last_period.isoformat()}:  ${_money(fc.last_actual)}")
    print("\n  Projected (point [low – high], band = ±1 s.d. of past growth):")
    for p in fc.projections:
        print(f"    Q+{p.step} (~{p.period_end.isoformat()}):  "
              f"${_money(p.point)}   [${_money(p.low)} – ${_money(p.high)}]")
    print(f"\n  ⚠ {fc.note}")

    if args.out:
        os.makedirs(args.out, exist_ok=True)
        line = next(l for l in stmt.lines if l.concept.key == args.metric)
        path = os.path.join(args.out, f"{stmt.company.ticker.lower()}_{args.metric}_forecast.csv")
        with open(path, "w", newline="") as fh:
            n = write_forecast_csv(stmt, fc, line, fh)
        print(f"\n  Wrote {n} rows (actuals + forecast) -> {path}")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    stmt = income_statement(fetch_company(args.ticker), quarters=args.quarters)
    os.makedirs(args.out, exist_ok=True)
    base = stmt.company.ticker.lower()
    stmt_path = os.path.join(args.out, f"{base}_statements.csv")
    ratios_path = os.path.join(args.out, f"{base}_ratios.csv")
    growth_path = os.path.join(args.out, f"{base}_growth.csv")
    with open(stmt_path, "w", newline="") as fh:
        n1 = write_statement_csv(stmt, fh)
    with open(ratios_path, "w", newline="") as fh:
        n2 = write_ratios_csv(stmt, all_ratios(stmt), fh)
    with open(growth_path, "w", newline="") as fh:
        n3 = write_growth_csv(stmt, fh)
    print(f"Wrote {n1} statement rows -> {stmt_path}")
    print(f"Wrote {n2} ratio rows     -> {ratios_path}")
    print(f"Wrote {n3} growth rows    -> {growth_path}")
    print("All three are tidy/long CSVs — open directly in Tableau.")
    return 0


def _cmd_glossary(args: argparse.Namespace) -> int:
    for section, concepts in (("INCOME STATEMENT", INCOME_STATEMENT),
                              ("BALANCE SHEET", BALANCE_SHEET)):
        print(f"\n{section}")
        for c in concepts:
            print(f"\n  {c.label}")
            print(f"    {c.definition}")
    return 0


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="finlit",
        description="Learn finance by reading real quarterly filings from SEC EDGAR.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_ticker(p, quarters_default=2):
        p.add_argument("ticker", help="Stock ticker, e.g. APD, LIN")
        p.add_argument("-q", "--quarters", type=int, default=quarters_default,
                       help="How many recent quarters (default %(default)s)")

    d = sub.add_parser("describe", help="Annotated P&L + liquidity ratios")
    add_ticker(d)
    d.add_argument("--no-ratios", action="store_true", help="Statement only")
    d.set_defaults(func=_cmd_describe)

    r = sub.add_parser("ratios", help="All financial ratios, explained")
    add_ticker(r)
    r.set_defaults(func=_cmd_ratios)

    t = sub.add_parser("trends", help="QoQ / YoY growth per line + notable moves")
    add_ticker(t, quarters_default=8)  # trends want more history
    t.add_argument("--yoy", action="store_true",
                   help="Show year-over-year growth instead of quarter-over-quarter")
    t.set_defaults(func=_cmd_trends)

    f = sub.add_parser("forecast", help="Naive trailing-growth projection (educational)")
    f.add_argument("ticker", help="Stock ticker, e.g. APD, LIN")
    f.add_argument("--metric", default="revenue",
                   help="Which P&L line to project (default: revenue; e.g. net_income)")
    f.add_argument("--ahead", type=int, default=1, help="Quarters ahead (default 1)")
    f.add_argument("--history", type=int, default=4,
                   help="Trailing quarters of growth to average (default 4)")
    f.add_argument("--out", help="Also write a fan-chart CSV to this directory")
    f.set_defaults(func=_cmd_forecast)

    e = sub.add_parser("export", help="Write tidy CSVs for Tableau")
    add_ticker(e)
    e.add_argument("--out", default="./data", help="Output directory (default %(default)s)")
    e.set_defaults(func=_cmd_export)

    g = sub.add_parser("glossary", help="Print the term definitions")
    g.set_defaults(func=_cmd_glossary)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except EdgarError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
