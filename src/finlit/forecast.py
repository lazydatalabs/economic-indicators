"""Naive forecasting — for *learning what a forecast is*, not for trading.

The model here is deliberately the simplest honest thing: take a line's recent
quarter-over-quarter growth rates, average them, and roll that average forward.
Then, instead of a single confident number, we show a band of ±1 standard
deviation of those historical growth rates — a visual reminder that the past
scatter is the least of the uncertainty.

What this model does NOT know: seasonality, one-off charges, guidance, the
economy, or literally anything about the future. It assumes "recent trend simply
continues," which is usually wrong. That's the lesson, not a bug.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import mean, stdev
from typing import Dict, List, Optional

from .statements import IncomeStatement, StatementLine
from .trends import line_growth, _QOQ

_QUARTER_DAYS = 91


@dataclass
class Projection:
    step: int          # 1 = next quarter out
    period_end: date   # approximate quarter-end date
    point: float       # central estimate
    low: float         # point using (mean − 1 sd) growth
    high: float        # point using (mean + 1 sd) growth


@dataclass
class Forecast:
    label: str
    method: str
    window: int                    # how many trailing growth rates were used
    growth_rates: List[float]      # the rates themselves (chronological)
    mean_growth: Optional[float]
    sd_growth: Optional[float]
    last_actual: Optional[float]
    last_period: Optional[date]
    projections: List[Projection] = field(default_factory=list)
    note: str = ""

    @property
    def ok(self) -> bool:
        return bool(self.projections)


_CAVEAT = (
    "Educational only — NOT investment advice. This is a naive extrapolation: it "
    "assumes recent quarterly growth simply continues, and ignores seasonality, "
    "one-off items, guidance, and the wider economy. Treat the band as a floor on "
    "the uncertainty, not the whole of it."
)


def _line_for(stmt: IncomeStatement, key: str) -> Optional[StatementLine]:
    for line in stmt.lines:
        if line.concept.key == key:
            return line
    return None


def naive_forecast(stmt: IncomeStatement, key: str = "revenue",
                   steps: int = 1, history: int = 4) -> Forecast:
    """Project a line forward by rolling its trailing average QoQ growth."""
    line = _line_for(stmt, key)
    label = line.label if line else key
    empty = Forecast(label, "trailing QoQ growth", 0, [], None, None, None, None,
                     projections=[], note=_CAVEAT)
    if line is None or not line.values:
        return empty

    # Trailing quarter-over-quarter growth rates, oldest→newest.
    growth = line_growth(line.values, stmt.periods, _QOQ)
    rates = [growth[p] for p in sorted(growth) if growth[p] is not None]
    rates = rates[-history:]
    if not rates:
        return empty

    mean_g = mean(rates)
    sd_g = stdev(rates) if len(rates) >= 2 else 0.0

    periods_with_values = sorted(p for p in stmt.periods if p in line.values)
    last_period = periods_with_values[-1]
    last_actual = line.values[last_period]

    projections: List[Projection] = []
    for step in range(1, steps + 1):
        # Compound each scenario's growth over the horizon.
        point = last_actual * (1 + mean_g) ** step
        low = last_actual * (1 + mean_g - sd_g) ** step
        high = last_actual * (1 + mean_g + sd_g) ** step
        proj_date = last_period + timedelta(days=_QUARTER_DAYS * step)
        projections.append(Projection(step, proj_date, point, min(low, high), max(low, high)))

    return Forecast(
        label=label, method="trailing QoQ growth", window=len(rates),
        growth_rates=rates, mean_growth=mean_g, sd_growth=sd_g,
        last_actual=last_actual, last_period=last_period,
        projections=projections, note=_CAVEAT,
    )
