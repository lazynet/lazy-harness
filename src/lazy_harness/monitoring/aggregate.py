"""Period resolution and dimensional aggregation for token/cost reporting.

Deliberately free of Rich so the table renderer and the JSON emitter can be fed
from one `Aggregation` instead of two aggregation paths that drift apart.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from lazy_harness.monitoring.inference_rows import counts_as_session

DIMENSIONS = (
    "profile",
    "project",
    "model",
    "host",
    "workload",
    "agent",
    "effort",
    "day",
    "week",
    "month",
)

_N_DAYS = re.compile(r"^(\d+)d$")


@dataclass(frozen=True)
class Period:
    """A resolved `--period` spec, in the shape `MetricsDB.query_stats` wants."""

    spec: str
    period: str
    since: str | None
    label: str


def resolve_period(spec: str, *, now: datetime | None = None) -> Period:
    """Translate a `--period` string into a DB filter plus a human label."""
    today = now or datetime.now()

    if spec == "today":
        stamp = today.strftime("%Y-%m-%d")
        return Period(spec=spec, period=stamp, since=None, label="Today")
    if spec == "all":
        return Period(spec=spec, period="all", since=None, label="All time")
    if spec == "month":
        return Period(
            spec=spec,
            period=today.strftime("%Y-%m"),
            since=None,
            label=today.strftime("%B %Y"),
        )
    if spec == "week":
        return _since_days(spec, today, 7, "Last 7 days")

    match = _N_DAYS.match(spec)
    if match:
        days = int(match.group(1))
        return _since_days(spec, today, days, f"Last {days} days")

    return Period(spec=spec, period=spec, since=None, label=spec)


def _since_days(spec: str, today: datetime, days: int, label: str) -> Period:
    since = (today - timedelta(days=days)).strftime("%Y-%m-%d")
    return Period(spec=spec, period="all", since=since, label=label)


@dataclass
class Bucket:
    """Accumulated token counts and cost for one group of rows."""

    key: dict[str, str] = field(default_factory=dict)
    input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_create: int = 0
    cost: float = 0.0
    billed_cost: float = 0.0
    api_equivalent_cost: float = 0.0
    row_count: int = 0
    billed_covered: int = 0
    api_equivalent_covered: int = 0
    billed_cost_sources: set[str] = field(default_factory=set)
    api_equivalent_statuses: set[str] = field(default_factory=set)
    sessions: set[str] = field(default_factory=set)
    billing_models: set[str] = field(default_factory=set)

    def add(self, row: dict[str, Any]) -> None:
        self.input += int(row.get("input", 0) or 0)
        self.output += int(row.get("output", 0) or 0)
        self.cache_read += int(row.get("cache_read", 0) or 0)
        self.cache_create += int(row.get("cache_create", 0) or 0)
        self.cost += float(row.get("cost", 0.0) or 0.0)
        self.row_count += 1
        if "billed_cost" in row:
            billed = row.get("billed_cost")
        else:
            billed = None if row.get("billing_model") == "flat_rate" else row.get("cost", 0.0)
        if billed is not None:
            self.billed_cost += float(billed)
            self.billed_covered += 1
        self.billed_cost_sources.add(str(row.get("billed_cost_source") or "unknown"))
        equivalent = row.get("api_equivalent_cost")
        if equivalent is not None:
            self.api_equivalent_cost += float(equivalent)
            self.api_equivalent_covered += 1
        status = row.get("api_equivalent_status")
        if status:
            self.api_equivalent_statuses.add(str(status))
        session = str(row.get("session") or "")
        if session and counts_as_session(row):
            self.sessions.add(session)
        self.billing_models.add(str(row.get("billing_model") or "per_token"))

    @property
    def all_flat_rate(self) -> bool:
        """True when every row this bucket has seen bills at a flat rate.

        An empty bucket is not "all flat rate" — it has seen no rows to make
        that claim about, and a renderer must not read `—` into a group with
        no data.
        """
        return self.billing_models == {"flat_rate"}

    @property
    def total_input(self) -> int:
        """Input as the table has always reported it: prompt plus both caches."""
        return self.input + self.cache_read + self.cache_create

    @property
    def cache_pct(self) -> int:
        total = self.total_input
        return int(self.cache_read * 100 / total) if total > 0 else 0

    @property
    def session_count(self) -> int:
        return len(self.sessions)


@dataclass
class Aggregation:
    dimensions: list[str]
    filters: dict[str, str]
    groups: list[Bucket]
    subtotals: list[Bucket]
    total: Bucket


# `workload` reads "unknown" when unset rather than blank: an empty cell in the
# table renders as a rendering bug, and an unlabelled run is genuinely one whose
# caller we cannot name.
_STRING_DIMENSIONS = ("profile", "project", "model", "host", "workload", "agent", "effort")


def _dimension_value(row: dict[str, Any], dimension: str) -> str:
    if dimension in _STRING_DIMENSIONS:
        return str(row.get(dimension) or "") or "unknown"

    date = str(row.get("date") or "")
    if not date:
        return "unknown"
    if dimension == "day":
        return date
    if dimension == "month":
        return date[:7]
    # week
    try:
        parsed = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return "unknown"
    iso = parsed.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


FILTERABLE = _STRING_DIMENSIONS


def _matches(row: dict[str, Any], filters: dict[str, str]) -> bool:
    """Case-insensitive substring match on each supplied filter."""
    for name, needle in filters.items():
        if not needle:
            continue
        haystack = str(row.get(name) or "").lower()
        if needle.lower() not in haystack:
            return False
    return True


def aggregate(
    rows: list[dict[str, Any]],
    dimensions: list[str],
    filters: dict[str, str] | None = None,
) -> Aggregation:
    """Group `rows` by `dimensions`, in the order given."""
    unknown = [d for d in dimensions if d not in DIMENSIONS]
    if unknown:
        raise ValueError(
            f"unknown dimension(s): {', '.join(unknown)}; valid: {', '.join(DIMENSIONS)}"
        )

    active = {k: v for k, v in (filters or {}).items() if v}
    groups: dict[tuple[str, ...], Bucket] = {}
    subtotals: dict[str, Bucket] = {}
    total = Bucket()
    lead = dimensions[0] if len(dimensions) > 1 else None

    for row in rows:
        if not _matches(row, active):
            continue
        values = tuple(_dimension_value(row, d) for d in dimensions)
        bucket = groups.get(values)
        if bucket is None:
            bucket = Bucket(key=dict(zip(dimensions, values, strict=True)))
            groups[values] = bucket
        bucket.add(row)
        total.add(row)

        if lead is not None:
            sub = subtotals.get(values[0])
            if sub is None:
                sub = Bucket(key={lead: values[0]})
                subtotals[values[0]] = sub
            sub.add(row)

    return Aggregation(
        dimensions=list(dimensions),
        filters=dict(active),
        groups=[groups[k] for k in sorted(groups)],
        subtotals=[subtotals[k] for k in sorted(subtotals)],
        total=total,
    )
