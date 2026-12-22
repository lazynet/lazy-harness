"""lh metrics — ingest agent session JSONLs into the metrics DB."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import click
from rich.console import Console
from rich.markup import escape

from lazy_harness.core.config import ConfigError, load_config
from lazy_harness.core.identity import resolve_host, resolve_identity
from lazy_harness.core.paths import config_file, data_dir, expand_path
from lazy_harness.monitoring.db import MetricsDB, RenameProfileError, resolve_db_path
from lazy_harness.monitoring.ingest import ingest_all
from lazy_harness.monitoring.pricing import load_pricing
from lazy_harness.monitoring.sink_setup import build_sinks, build_sinks_fail_soft, plan_sinks
from lazy_harness.monitoring.sinks.http_remote import HttpRemoteSink


@click.group()
def metrics() -> None:
    """Metrics ingest and inspection."""


@metrics.command("ingest")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Parse sessions without writing the DB, enqueuing events, or contacting remote sinks.",
)
@click.option("--verbose", "-v", is_flag=True, help="Show per-profile counters.")
def metrics_ingest(dry_run: bool, verbose: bool) -> None:
    """Scan each profile's agent-declared sessions directory and upsert token stats."""
    console = Console()
    stderr = Console(stderr=True)
    try:
        cfg = load_config(config_file())
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    if not cfg.monitoring.enabled:
        console.print("[yellow]monitoring disabled in config; nothing to do.[/yellow]")
        return

    if dry_run:
        stderr.print("[dim]dry-run: sink delivery disabled[/dim]")
    else:
        identity = resolve_identity(explicit=cfg.metrics.user_id or None)
        _print_active_sinks(stderr, cfg, identity)

    db_path = expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db"

    if dry_run:
        console.print(f"[dim]dry-run — target DB would be: {db_path}[/dim]")
        db = MetricsDB(Path(":memory:"))
    else:
        db = MetricsDB(Path(db_path))

    try:
        pricing = load_pricing(cfg.monitoring.pricing or None)
        sinks: list[Any] = []
        if not dry_run:
            sinks, sink_failures = build_sinks_fail_soft(cfg.metrics, db=db)
            for failure in sink_failures:
                stderr.print(
                    f"[yellow]Warning:[/yellow] metrics sink {escape(failure)}; "
                    "continuing with the sinks that built"
                )
        report = ingest_all(cfg, db, pricing, sinks=sinks)

        for sink in sinks:
            if isinstance(sink, HttpRemoteSink):
                try:
                    result = sink.drain(batch_size=0)
                    if result.failed:
                        stderr.print(
                            f"[yellow]Warning:[/yellow] {sink.name} drain: "
                            f"{result.failed} delivery failure(s)"
                        )
                except Exception as exc:
                    stderr.print(
                        f"[yellow]Warning:[/yellow] {sink.name} drain failed: {escape(str(exc))}"
                    )
    finally:
        db.close()

    error_suffix = f" · errors {len(report.errors)}" if report.errors else ""
    console.print(
        f"[green]✓[/green] scanned {report.sessions_scanned} · "
        f"updated {report.sessions_updated} · "
        f"skipped {report.sessions_skipped}{error_suffix}"
    )
    if report.unknown_models:
        names = ", ".join(sorted(report.unknown_models))
        console.print(
            f"[yellow]![/yellow] no pricing for {names} — "
            f"those sessions were priced at $0. Add rates under "
            f"[bold]\\[monitoring.pricing][/bold] in config.toml."
        )
    # A `per_token` gap is already named above; repeating it here would read as
    # a second problem.
    if no_list_price := report.no_list_price_models - report.unknown_models:
        names = ", ".join(sorted(no_list_price))
        console.print(
            f"[yellow]![/yellow] no API list price for {names} — "
            f"those sessions are missing from the API-equivalent total. "
            f"Upgrade lazy-harness for newer rates."
        )
    if report.errors and verbose:
        for err in report.errors:
            console.print(f"[red]  {escape(str(err))}[/red]")


def _print_active_sinks(console: Console, cfg, identity) -> None:
    """Report what actually runs, and name what was skipped and why.

    A sink whose `url_env` is unset is dropped for the run. Listing it as
    active — which the previous version did, straight from `cfg.metrics.sinks`
    — would make a silently-off sink look like it was delivering.
    """
    try:
        plans = plan_sinks(cfg.metrics)
    except ValueError:
        plans = []

    url_detail = ""
    for plan in plans:
        if plan.active and plan.name != "sqlite_local":
            url_detail = f" → ${plan.url_env}" if plan.url_env else f" → {plan.url}"
    active = [p.name for p in plans if p.active] or list(cfg.metrics.sinks)
    console.print(f"[dim]metrics sinks active: {', '.join(active)}{url_detail}[/dim]")
    for plan in plans:
        if not plan.active:
            console.print(
                f"[dim]metrics sink {plan.name}: inactive — "
                f"${plan.url_env} is unset or empty; continuing local-only[/dim]"
            )
    console.print(f"[dim]identity: {identity.user_id} (source: {identity.source})[/dim]")


@metrics.command("drain")
def metrics_drain() -> None:
    """Force-drain the outbox for every configured remote sink."""
    console = Console(stderr=True)
    try:
        cfg = load_config(config_file())
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    identity = resolve_identity(explicit=cfg.metrics.user_id or None)
    _print_active_sinks(console, cfg, identity)

    db_path = expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db"
    db = MetricsDB(Path(db_path))
    try:
        sinks = build_sinks(cfg.metrics, db=db)
        total_sent = 0
        total_failed = 0
        for sink in sinks:
            if isinstance(sink, HttpRemoteSink):
                result = sink.drain(batch_size=0)
                total_sent += result.sent
                total_failed += result.failed
    finally:
        db.close()

    Console().print(f"[green]drain complete:[/green] {total_sent} sent, {total_failed} failed")


@metrics.command("backfill-host")
@click.option("--host", default="", help="Host to stamp. Defaults to this machine's.")
@click.option("--dry-run", is_flag=True, help="Report what would change without applying it.")
def metrics_backfill_host(host: str, dry_run: bool) -> None:
    """Stamp `host` on stats rows that predate it, and re-queue what was sent without it.

    Rows ingested before the dimension existed carry an empty host, and the
    transcripts they came from are long deleted — so re-ingesting cannot
    recover it. What can: a local metrics DB only ever holds sessions ingested
    on the machine that owns it, which makes this machine's host the right
    answer for every unstamped row in it. Run it on the machine that owns the
    DB; the default host is that machine's own.
    """
    console = Console(stderr=True)
    try:
        cfg = load_config(config_file())
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    resolved_host = host or resolve_host()
    db_path = expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db"
    db = MetricsDB(Path(db_path))
    try:
        report = db.backfill_host(resolved_host, dry_run=dry_run)
    finally:
        db.close()

    prefix = "would stamp" if dry_run else "stamped"
    Console().print(
        f"[green]{prefix}[/green] {report.rows_stamped} rows as {escape(resolved_host)} · "
        f"{report.events_requeued} events re-queued for resend"
    )


@metrics.command("rename-profile")
@click.argument("old")
@click.argument("new")
@click.option("--db", "db_override", type=click.Path(path_type=Path), default=None)
def metrics_rename_profile(old: str, new: str, db_override: Path | None) -> None:
    """Rename a profile in the local metrics store's session_stats, loop_events
    and launches tables, recomputing session_stats' event_id in the same
    transaction.

    `new` must already be a configured profile — this command renames rows
    that exist, it does not declare a profile config.toml has never heard of.
    A pending remote-sink row for one of the affected event_ids blocks the
    rename; drain it first with `lh metrics drain`.
    """
    console = Console(stderr=True)
    try:
        cfg = load_config(config_file())
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    if new not in cfg.profiles.items:
        console.print(f"[red]Error:[/red] {new!r} is not a configured profile")
        raise SystemExit(1)

    db_path = (
        db_override
        if db_override is not None
        else (expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db")
    )
    db = MetricsDB(Path(db_path))
    try:
        counts = db.rename_profile(old, new)
    except RenameProfileError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)
    finally:
        db.close()

    out = Console()
    out.print(f"[green]renamed[/green] {escape(old)!r} -> {escape(new)!r}:")
    for table, count in counts.items():
        out.print(f"  {table}: {count}")


@metrics.command("status")
def metrics_status() -> None:
    """Show pending/sent counts per remote sink."""
    console = Console()
    try:
        cfg = load_config(config_file())
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    db_path = expand_path(cfg.monitoring.db) if cfg.monitoring.db else data_dir() / "metrics.db"
    db = MetricsDB(Path(db_path))
    try:
        totals = db.aggregate_costs(period="all")
        equivalent = totals["api_equivalent_cost"]
        equivalent_cell = f"${equivalent}" if equivalent is not None else "—"
        console.print(
            f"[bold]sqlite_local[/bold]  {totals['session_count']} sessions  "
            f"billed ${totals['billed_cost']}  "
            f"API-equivalent {equivalent_cell}  "
            f"{db_path}"
        )

        remote_sinks = [name for name in cfg.metrics.sinks if name != "sqlite_local"]
        if not remote_sinks:
            console.print("No remote sinks configured; nothing is queued for delivery.")
        for name in remote_sinks:
            stats = db.outbox_stats(name)
            console.print(
                f"[bold]{name}[/bold]  pending: {stats['pending']}  "
                f"sending: {stats['sending']}  sent: {stats['sent']}"
            )
    finally:
        db.close()


def _resolve_metrics_db(db_override: Path | None) -> Path:
    """The one answer to "which metrics DB", shared with every hook that writes one.

    `resolve_db_path` is the importable rule; deriving a second copy here is
    how a writer ends up filling a file no reader opens.
    """
    return db_override if db_override is not None else resolve_db_path()


@metrics.command("record-verify")
@click.option(
    "--session",
    "session",
    default="",
    help="Session id. Defaults to $CLAUDE_CODE_SESSION_ID.",
)
@click.option("--db", "db_override", type=click.Path(path_type=Path), default=None)
def metrics_record_verify(session: str, db_override: Path | None) -> None:
    """Record that this session verified its work before closing.

    The producer `stop-verify-guard` waits for: without it the guard blocks
    once per session on a condition nothing can satisfy, which is why it ships
    unwired until this command is deployed. Invoke it as the final step of a
    verification procedure, not on its own.
    """
    from lazy_harness.hooks.builtins._shared import profile_name, project_key

    session_id = session or os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session_id:
        raise click.ClickException(
            "No session id: pass --session, or run where CLAUDE_CODE_SESSION_ID is set."
        )

    db = MetricsDB(_resolve_metrics_db(db_override))
    db.record_loop_event(
        session=session_id,
        kind="verify_ran",
        project=project_key(Path.cwd()),
        profile=profile_name(),
    )
    Console().print(f"Recorded verify_ran for session {escape(session_id)}.")


@metrics.command("loops")
@click.option("--days", type=int, default=None, help="Only count events from the last N days.")
@click.option("--db", "db_override", type=click.Path(path_type=Path), default=None)
def metrics_loops(days: int | None, db_override: Path | None) -> None:
    """Report per-kind loop-event counts and the declared-goal rate."""
    console = Console()

    if db_override is not None:
        db_path = db_override
    else:
        try:
            cfg = load_config(config_file())
        except ConfigError:
            cfg = None
        configured = cfg.monitoring.db if cfg and cfg.monitoring.db else None
        db_path = expand_path(configured) if configured else data_dir() / "metrics.db"

    since = None if days is None else time.time() - days * 86400
    db = MetricsDB(db_path)
    try:
        counts = db.loop_event_counts(since_ts=since)

        if counts:
            for kind in sorted(counts):
                console.print(f"{kind:<20} {counts[kind]}")
            console.print()

        # goal_declared/goal_absent are emitted by the compound-loop worker
        # (one verdict per graded session, idempotent across reprocessing —
        # see MetricsDB.clear_goal_verdict) — not by the UserPromptSubmit
        # hook, which fires before any assistant text exists and structurally
        # cannot know whether a goal was declared. nontrivial_prompt is the
        # separate, per-prompt denominator that hook does record.
        declared = counts.get("goal_declared", 0)
        considered = declared + counts.get("goal_absent", 0)
        rate = 0 if considered == 0 else round(100 * declared / considered)
        console.print(f"declared rate: {rate}% ({declared}/{considered})")
    finally:
        db.close()


@metrics.command("launches")
@click.option("--days", type=int, default=28, help="Window size in days, shared by both blocks.")
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable JSON.")
@click.option("--db", "db_override", type=click.Path(path_type=Path), default=None)
def metrics_launches(days: int, as_json: bool, db_override: Path | None) -> None:
    """Report launches per profile/agent/entry, and the launch-to-session ratio.

    The kill criterion for blast-radius decision 1 reads both counters
    (`specs/designs/2026-09-13-multi-agent-blast-radius-design.md:275-373`);
    this is their first human-visible surface.
    """
    console = Console()

    if db_override is not None:
        db_path = db_override
    else:
        try:
            cfg = load_config(config_file())
        except ConfigError:
            cfg = None
        configured = cfg.monitoring.db if cfg and cfg.monitoring.db else None
        db_path = expand_path(configured) if configured else data_dir() / "metrics.db"

    since = time.time() - days * 86400
    db = MetricsDB(db_path)
    try:
        counts = db.launch_counts(since_ts=since)
        ratios = db.launch_to_session_ratio(days=days)
    finally:
        db.close()

    if as_json:
        payload = {
            "launches": [
                {"profile": profile, "agent": agent, "entry": entry, "count": n}
                for (profile, agent, entry), n in sorted(counts.items())
            ],
            "ratios": [
                {
                    "profile": r.profile,
                    "launches": r.launches,
                    "sessions": r.sessions,
                    "ratio": r.ratio,
                }
                for r in sorted(ratios.values(), key=lambda r: r.profile)
            ],
        }
        console.print(json.dumps(payload))
        return

    if counts:
        for (profile, agent, entry), n in sorted(counts.items()):
            console.print(f"{profile:<15} {agent:<12} {entry:<6} {n}")
    else:
        console.print("no launches recorded")
    console.print()

    for profile in sorted(ratios):
        r = ratios[profile]
        ratio_display = "—" if r.ratio is None else f"{r.ratio:.2f}"
        console.print(
            f"{profile:<15} launches={r.launches} sessions={r.sessions} ratio={ratio_display}"
        )
