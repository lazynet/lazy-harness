"""lh status — monitoring dashboard with 9 sub-views."""

from __future__ import annotations

from datetime import datetime, timedelta

import click
from rich.console import Console

from lazy_harness.core.config import Config, ConfigError, load_config
from lazy_harness.core.paths import config_file, data_dir, expand_path
from lazy_harness.monitoring.aggregate import DIMENSIONS, aggregate, resolve_period
from lazy_harness.monitoring.dashboard import render_costs
from lazy_harness.monitoring.db import MetricsDB
from lazy_harness.monitoring.views import (
    cron as cron_view,
)
from lazy_harness.monitoring.views import (
    hooks as hooks_view,
)
from lazy_harness.monitoring.views import (
    memory as memory_view,
)
from lazy_harness.monitoring.views import (
    overview as overview_view,
)
from lazy_harness.monitoring.views import (
    profiles as profiles_view,
)
from lazy_harness.monitoring.views import (
    projects as projects_view,
)
from lazy_harness.monitoring.views import (
    queue as queue_view,
)
from lazy_harness.monitoring.views import (
    sessions as sessions_view,
)
from lazy_harness.monitoring.views import (
    tokens as tokens_view,
)
from lazy_harness.monitoring.views._helpers import StatusContext


def _load() -> Config:
    cf = config_file()
    try:
        return load_config(cf)
    except ConfigError as e:
        Console().print(f"[red]Error: {e}[/red]")
        raise SystemExit(1)


def _open_db(cfg: Config) -> MetricsDB | None:
    """Open the metrics DB if monitoring is enabled and it exists."""
    if not cfg.monitoring.enabled:
        return None
    db_path = expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db"
    if not db_path.is_file():
        return None
    return MetricsDB(db_path)


@click.group(invoke_without_command=True)
@click.pass_context
def status(ctx: click.Context) -> None:
    """Monitoring dashboard. With no subcommand, prints the overview."""
    if ctx.invoked_subcommand is not None:
        return
    cfg = _load()
    sctx = StatusContext.build(cfg)
    db = _open_db(cfg)
    try:
        Console().print(overview_view.render(sctx, db))
    finally:
        if db is not None:
            db.close()


@status.command("overview")
def status_overview() -> None:
    """At-a-glance summary panel."""
    cfg = _load()
    sctx = StatusContext.build(cfg)
    db = _open_db(cfg)
    try:
        Console().print(overview_view.render(sctx, db))
    finally:
        if db is not None:
            db.close()


@status.command("profiles")
def status_profiles() -> None:
    """Per-profile config, hooks count, MCPs, auth."""
    cfg = _load()
    Console().print(profiles_view.render(StatusContext.build(cfg)))


@status.command("projects")
def status_projects() -> None:
    """Per-project session counts and last activity."""
    cfg = _load()
    Console().print(projects_view.render(StatusContext.build(cfg)))


@status.command("sessions")
@click.option(
    "--period",
    default="month",
    type=click.Choice(["today", "week", "month", "all"]),
    help="Period to summarize",
)
def status_sessions(period: str) -> None:
    """Daily breakdown of sessions, tokens, cost."""
    cfg = _load()
    db = _open_db(cfg)
    if db is None:
        Console().print("[dim]Monitoring DB not available.[/dim]")
        return
    try:
        Console().print(sessions_view.render(db, period))
    finally:
        db.close()


@status.command("tokens")
@click.option(
    "--period",
    default="month",
    help="today | week | month | all | <N>d | YYYY-MM | YYYY-MM-DD",
)
@click.option(
    "--by",
    "dimensions",
    multiple=True,
    type=click.Choice(DIMENSIONS),
    help="Group by this dimension; repeatable, flag order is column order.",
)
@click.option("--profile", default="", help="Only rows whose profile contains this.")
@click.option("--model", default="", help="Only rows whose model contains this.")
@click.option("--project", default="", help="Only rows whose project contains this.")
@click.option("--host", default="", help="Only rows whose host contains this.")
@click.option("--workload", default="", help="Only rows whose workload contains this.")
@click.option("--effort", default="", help="Only rows whose effort contains this.")
@click.option("--json", "as_json", is_flag=True, help="Emit JSON instead of a table.")
def status_tokens(
    period: str,
    dimensions: tuple[str, ...],
    profile: str,
    model: str,
    project: str,
    host: str,
    workload: str,
    effort: str,
    as_json: bool,
) -> None:
    """Token / cost breakdown across any combination of dimensions."""
    cfg = _load()
    db = _open_db(cfg)
    if db is None:
        Console().print("[dim]Monitoring DB not available.[/dim]")
        return

    dims = list(dimensions) or ["project", "model"]
    resolved = resolve_period(period)
    try:
        rows = db.query_stats(period=resolved.period, since=resolved.since)
    finally:
        db.close()

    agg = aggregate(
        rows,
        dims,
        {
            "profile": profile,
            "model": model,
            "project": project,
            "host": host,
            "workload": workload,
            "effort": effort,
        },
    )
    console = Console()
    if as_json:
        tokens_view.render_json(agg, resolved, console)
    else:
        console.print(tokens_view.render_table(agg, resolved))


@status.command("hooks")
def status_hooks() -> None:
    """Last fired hooks + log health."""
    cfg = _load()
    Console().print(hooks_view.render(StatusContext.build(cfg)))


@status.command("cron")
def status_cron() -> None:
    """Scheduled launchd jobs and their last runs."""
    cfg = _load()
    Console().print(cron_view.render(StatusContext.build(cfg)))


@status.command("queue")
def status_queue() -> None:
    """Compound-loop queue depth + recent worker activity."""
    cfg = _load()
    Console().print(queue_view.render(StatusContext.build(cfg)))


@status.command("memory")
def status_memory() -> None:
    """Per-project decisions/failures/learnings counts."""
    cfg = _load()
    Console().print(memory_view.render(StatusContext.build(cfg)))


@status.command("costs")
@click.option("--period", default="7d", help="Period: 7d, 30d, month, all")
def status_costs(period: str) -> None:
    """Show cost breakdown (legacy view, kept for back-compat)."""
    cfg = _load()
    db = _open_db(cfg)
    if db is None:
        Console().print("[dim]Monitoring DB not available.[/dim]")
        return
    since = None
    query_period = "all"
    if period.endswith("d"):
        days = int(period[:-1])
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    elif period == "month":
        query_period = datetime.now().strftime("%Y-%m")
    elif period != "all":
        query_period = period
    try:
        render_costs(db, Console(), period=query_period, since=since)
    finally:
        db.close()
