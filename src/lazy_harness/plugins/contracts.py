"""Stable plugin contracts.

This module is the public API of the plugin system. It defines the
`MetricEvent` wire format (schema-versioned) and the `MetricsSink` Protocol
that every metrics sink — built-in or third-party — implements.

Breaking changes to anything in this file require bumping
`METRIC_EVENT_SCHEMA_VERSION` and coordinating with every registered sink.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, ClassVar, Protocol, runtime_checkable

METRIC_EVENT_SCHEMA_VERSION: int = 5

MIXED_EFFORT = "mixed"
"""`MetricEvent.effort` for a row whose turns ran at more than one level."""


@dataclass(frozen=True, slots=True)
class MetricEvent:
    """One aggregated (profile, session, model) row destined for a sink."""

    event_id: str
    schema_version: int
    user_id: str
    tenant_id: str
    profile: str
    session: str
    model: str
    project: str
    date: str
    input_tokens: int
    output_tokens: int
    cache_read: int
    cache_create: int
    cost: float
    # Appended with defaults so a v1 payload — a pending outbox row, a stored
    # event — still loads through `from_dict` unchanged. `host` is a dimension
    # of its own and is never folded into `user_id`; `workload` is supplied by
    # whoever invoked the agent and is never interpreted here.
    host: str = ""
    workload: str = ""
    # v3 (ADR-050): appended the same way, so a v1 or v2 payload — neither
    # carries any of the three — still loads through `from_dict` unchanged.
    # `agent` and `billing_model` are persisted rather than resolved at read
    # time because the execution context that decided them (which adapter,
    # which auth mode) is mutable and the row is permanent. `cost_source`
    # gains `"subscription"`; `None` means exactly one thing: pricing was
    # attempted and failed.
    agent: str = ""
    billing_model: str = "per_token"
    cost_source: str | None = None
    billed_cost: float | None = None
    billed_cost_source: str = "unknown"
    api_equivalent_cost: float | None = None
    api_equivalent_status: str | None = None
    api_price_basis: dict[str, str] | None = None
    # v5 (ADR-074): the reasoning effort the row's turns ran at, `MIXED_EFFORT`
    # when they disagree, empty when no transcript line named one.
    effort: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MetricEvent:
        migrated = dict(data)
        if "billed_cost" not in migrated:
            flat_rate = migrated.get("billing_model") == "flat_rate"
            migrated["billed_cost"] = None if flat_rate else migrated.get("cost")
            migrated["billed_cost_source"] = (
                "subscription" if flat_rate else migrated.get("cost_source") or "unknown"
            )
        migrated.setdefault("api_equivalent_cost", None)
        migrated.setdefault("api_equivalent_status", None)
        migrated.setdefault("api_price_basis", None)
        return cls(**migrated)


@dataclass(frozen=True, slots=True)
class SinkWriteResult:
    success: bool
    error: str | None = None

    @classmethod
    def ok(cls) -> SinkWriteResult:
        return cls(success=True)

    @classmethod
    def failure(cls, error: str) -> SinkWriteResult:
        return cls(success=False, error=error)


@dataclass(frozen=True, slots=True)
class DrainResult:
    sent: int
    failed: int
    remaining: int


@dataclass(frozen=True, slots=True)
class SinkHealth:
    reachable: bool
    detail: str = ""


@runtime_checkable
class MetricsSink(Protocol):
    """Contract for anything that can receive a MetricEvent.

    All methods must be non-raising under normal operation. A sink may
    return a failed `SinkWriteResult`; it must not propagate exceptions
    to the caller because the caller is the ingest pipeline and it must
    stay alive.
    """

    name: ClassVar[str]

    def write(self, event: MetricEvent) -> SinkWriteResult: ...

    def drain(self, batch_size: int) -> DrainResult: ...

    def health(self) -> SinkHealth: ...
