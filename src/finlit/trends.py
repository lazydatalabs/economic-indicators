"""Trends — the lead/lag layer: how each line is *moving*, not just its level.

Two growth views, both computed by matching real period-end dates (so a missing
quarter can't silently mislabel a comparison):

* QoQ — this quarter vs the prior quarter (~3 months back).
* YoY — this quarter vs the same quarter a year ago (~12 months back). YoY is the
  cleaner read for seasonal businesses, since it compares like quarter to like.

This is the primitive the roadmap's "trajectories" are built on. Kept simple and
explained, like everything else here.
"""

from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional, Tuple

from .statements import IncomeStatement, StatementLine

# Date windows for matching a comparison period (robust to slightly irregular
# fiscal calendars and to the odd missing quarter).
_QOQ = (80, 100)     # ~one quarter earlier
_YOY = (350, 385)    # ~one year earlier

# The lines worth trending in the compact view (the P&L's load-bearing numbers).
_KEY_LINES = ["revenue", "gross_profit", "operating_income", "net_income"]


def _growth(current: Optional[float], base: Optional[float]) -> Optional[float]:
    """Fractional change, or None if we can't compute it meaningfully."""
    if current is None or base is None or base == 0:
        return None
    # Growth off a negative base (e.g. a prior loss) isn't interpretable as a %,
    # so we decline rather than print a nonsense sign.
    if base < 0:
        return None
    return (current - base) / base


def _prior_period(periods: List[date], p: date,
                  window: Tuple[int, int]) -> Optional[date]:
    lo, hi = window
    for q in periods:
        if lo <= (p - q).days <= hi:
            return q
    return None


def line_growth(values: Dict[date, float], periods: List[date],
                window: Tuple[int, int]) -> Dict[date, Optional[float]]:
    """Growth of one line at each period vs the date-matched comparison period."""
    out: Dict[date, Optional[float]] = {}
    for p in periods:
        base = _prior_period(periods, p, window)
        out[p] = _growth(values.get(p), values.get(base) if base else None)
    return out


def growth_for(line: StatementLine, periods: List[date],
               mode: str = "qoq") -> Dict[date, Optional[float]]:
    window = _YOY if mode == "yoy" else _QOQ
    return line_growth(line.values, periods, window)


def _margin_series(stmt: IncomeStatement, numerator_key: str) -> Dict[date, Optional[float]]:
    out: Dict[date, Optional[float]] = {}
    for p in stmt.periods:
        rev = stmt.value("revenue", p)
        num = stmt.value(numerator_key, p)
        out[p] = None if (rev is None or num is None or rev == 0) else num / rev
    return out


def notable_moves(stmt: IncomeStatement) -> List[str]:
    """A small, honest set of flagged movements for the most recent quarter."""
    periods = stmt.periods
    if len(periods) < 2:
        return []
    latest = periods[0]
    flags: List[str] = []
    lines = {l.concept.key: l for l in stmt.lines}

    def pct(v: float) -> str:
        return f"{v * 100:+.1f}%"

    # --- Revenue: level move + acceleration --------------------------------
    revenue = lines.get("revenue")
    if revenue:
        rev_qoq = line_growth(revenue.values, periods, _QOQ)
        rev_yoy = line_growth(revenue.values, periods, _YOY)
        if rev_yoy.get(latest) is not None:
            flags.append(f"Revenue {pct(rev_yoy[latest])} YoY ({latest.isoformat()}).")
        elif rev_qoq.get(latest) is not None:
            flags.append(f"Revenue {pct(rev_qoq[latest])} QoQ ({latest.isoformat()}).")
        # Acceleration: is the latest QoQ faster or slower than the one before it?
        if len(periods) >= 3:
            this_q, prev_q = rev_qoq.get(periods[0]), rev_qoq.get(periods[1])
            if this_q is not None and prev_q is not None:
                if this_q > prev_q:
                    flags.append(f"Revenue growth accelerating ({pct(prev_q)} → {pct(this_q)} QoQ).")
                elif this_q < prev_q:
                    flags.append(f"Revenue growth decelerating ({pct(prev_q)} → {pct(this_q)} QoQ).")

    # --- Net margin compression / expansion (in percentage points) ---------
    # Only meaningful when BOTH quarters were profitable — comparing against a
    # loss quarter produces a huge, misleading "expansion". A swing into/out of a
    # loss is told by the profit/loss flag below instead.
    net_margin = _margin_series(stmt, "net_income")
    base_p = _prior_period(periods, latest, _YOY) or _prior_period(periods, latest, _QOQ)
    m_now, m_base = net_margin.get(latest), net_margin.get(base_p) if base_p else None
    if m_now is not None and m_base is not None and m_now >= 0 and m_base >= 0:
        delta_pp = (m_now - m_base) * 100
        span = "YoY" if _prior_period(periods, latest, _YOY) == base_p else "QoQ"
        if delta_pp <= -0.5:
            flags.append(f"Net margin compressed {abs(delta_pp):.1f}pp {span}.")
        elif delta_pp >= 0.5:
            flags.append(f"Net margin expanded {delta_pp:.1f}pp {span}.")

    # --- Swing between profit and loss -------------------------------------
    net = lines.get("net_income")
    if net and len(periods) >= 2:
        now, prior = net.values.get(periods[0]), net.values.get(periods[1])
        if now is not None and prior is not None:
            if now < 0 <= prior:
                flags.append("Swung to a net LOSS this quarter.")
            elif now >= 0 > prior:
                flags.append("Returned to profit this quarter.")

    return flags


def growth_rows(stmt: IncomeStatement) -> List[Tuple[StatementLine, Dict[date, Optional[float]], Dict[date, Optional[float]]]]:
    """For every income line: (line, qoq_series, yoy_series). Used by export."""
    rows = []
    for line in stmt.lines:
        rows.append((
            line,
            line_growth(line.values, stmt.periods, _QOQ),
            line_growth(line.values, stmt.periods, _YOY),
        ))
    return rows


def key_lines(stmt: IncomeStatement) -> List[StatementLine]:
    """The load-bearing P&L lines, for the compact trend table."""
    by_key = {l.concept.key: l for l in stmt.lines}
    return [by_key[k] for k in _KEY_LINES if k in by_key]
