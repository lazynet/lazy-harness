"""SQLite metrics store for session stats."""

from __future__ import annotations

import errno
import json
import sqlite3
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from stat import S_ISREG
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from lazy_harness.monitoring.inference_rows import SESSION_COUNT_EXPR

if TYPE_CHECKING:
    from lazy_harness.plugins.contracts import MetricEvent


def _stats_schema_version(entry: Mapping[str, object]) -> int:
    """The `MetricEvent` version an entry's keys amount to.

    It has to reach the version the sinks stamp: the upserts keep a stored
    cost over a lower-versioned one, so an ingest entry that lagged behind
    would never reprice the row its own sink wrote.
    """
    if "effort" in entry:
        return 5
    enriched = {
        "billed_cost",
        "billed_cost_source",
        "api_equivalent_cost",
        "api_equivalent_status",
        "api_price_basis",
    }
    return 4 if enriched.intersection(entry) else 3


def resolve_db_path() -> Path:
    """The metrics DB every reader and writer must agree on.

    Readers honour `[monitoring] db` and fall back to the data dir; writers
    that skip that lookup silently write to a file nothing reads.
    """
    try:
        from lazy_harness.core.config import load_config
        from lazy_harness.core.paths import config_file, expand_path

        cfg = load_config(config_file())
        if cfg.monitoring.db:
            return expand_path(cfg.monitoring.db)
    except Exception:
        pass
    from lazy_harness.core.paths import data_dir

    return data_dir() / "metrics.db"


LAUNCH_ENTRIES = ("run", "exec")
"""The entry points that record a launch: `lh run` and `lh exec`."""

# Every table `rename_profile` rewrites, one entry per table carrying a
# `profile` column. `sink_outbox` is deliberately absent: it carries
# `event_id`, never `profile`, and the rename blocks on it instead
# (`rename_profile`'s pending-row guard). A table gaining a `profile` column
# and not landing here is caught by `test_rename_profile_table_list_is_complete`.
RENAME_PROFILE_TABLES: tuple[str, ...] = ("session_stats", "loop_events", "launches")


class RenameProfileError(Exception):
    """`rename_profile` refused: `old == new`, or the outbox has pending rows
    whose `event_id` the rename would change out from under them."""


# The only two SQLite error strings a read-only connection can produce that
# mean "this environment couldn't prove anything", not "this store is
# broken": failing to open the file at all, or failing to write the WAL
# side-car the read/write path unconditionally requires. Any other
# `OperationalError` (e.g. "no such table", a truly corrupt file) is a
# genuine finding and must not be classified as permission-denied. Shared
# so a read-only open (`MetricsDB.open_readonly`) and a write-path probe
# (`selftest`'s monitoring check) agree on what counts as unverifiable.
_PERMISSION_DENIED_MARKERS = ("unable to open database file", "readonly database")


def looks_like_permission_denied(message: str) -> bool:
    """True when a sqlite3 error message names an access problem, not a
    structural one — see `_PERMISSION_DENIED_MARKERS`."""
    lowered = message.lower()
    return any(marker in lowered for marker in _PERMISSION_DENIED_MARKERS)


class MetricsDBUnavailable(Exception):
    """`MetricsDB.open_readonly` refused: the file is missing, unreadable,
    or not a valid sqlite database.

    `permission_denied` tells a caller whether this is a problem this
    environment cannot see past (sandboxed/restrictive filesystem access)
    or an actual finding (corruption, wrong file) — the two must not be
    reported the same way. `not_found` is narrower still: true only for a
    genuine `FileNotFoundError` — nothing at all sits at `path` — the one
    case a caller may treat as "no DB has been created yet" rather than a
    failure to report. A directory sitting there instead, or a path
    component that should be a directory but is a plain file
    (`NotADirectoryError`), is a *misconfigured* path, not an absent one:
    `not_found` stays `False` for both, so a caller does not mistake a
    broken `monitoring.db` setting for a healthy, empty store.
    `not_found` is never true at the same time as `permission_denied`:
    the whole point of stat-ing rather than calling `Path.is_file()` is
    to tell "doesn't exist" apart from "couldn't check", which
    `is_file()` collapses into the same `False` (measured on Python 3.14:
    a `stat()` that raises `PermissionError` still makes `is_file()`
    return `False`).
    """

    def __init__(
        self, path: Path, reason: str, *, permission_denied: bool, not_found: bool = False
    ) -> None:
        super().__init__(f"{path}: {reason}")
        self.path = path
        self.reason = reason
        self.permission_denied = permission_denied
        self.not_found = not_found


class MetricsDB:
    @classmethod
    def open_readonly(cls, path: Path | str) -> MetricsDB:
        """Open an existing metrics DB for reading only.

        Never issues a single write statement: no `PRAGMA
        journal_mode=WAL`, no `_create_tables`'s CREATE/ALTER, no journal
        mode change — a diagnostic read (`lh doctor`, selftest) must have
        no write-path side effects on the schema, journal, or data. That
        is a claim about the *statements this connection sends*, not a
        guarantee that opening always succeeds without OS-level write
        access: SQLite's read-only WAL support (3.22+) reads committed
        WAL frames without creating a `-shm` file when one already
        exists, but the realistic steady state — every writer closes its
        own connection, which checkpoints and removes the `-wal`/`-shm`
        side-cars — leaves nothing for the next reader to reuse. Opening
        a still-WAL-mode file then needs to *create* that side-car even
        just to read, which a read-only directory refuses outright
        (measured: `attempt to write a readonly database`).

        Connects with `mode=ro` only, deliberately never `immutable=1`.
        Immutable would let such an open succeed without disk access, but
        it does so by skipping the `-wal` file entirely — a write
        committed but not yet checkpointed becomes invisible (measured:
        turns a table with one committed, uncheckpointed row into "no
        such table"), and a caller has no way to tell that read apart
        from a fully caught-up one. The brief this exists for asks for
        supported data or a reported-unavailable diagnostic, not a third,
        quietly-stale option — so when `mode=ro` cannot open the file,
        this raises `MetricsDBUnavailable(permission_denied=...)` rather
        than reaching for a weaker connection mode that would.

        Raises `MetricsDBUnavailable` rather than a bare sqlite3
        exception so callers can decide whether the failure is one this
        environment cannot verify past, or a genuine one.
        """
        path = Path(path)
        # `path.stat()`, not `path.is_file()`: the latter is a boolean
        # predicate that swallows every `OSError` it treats as "doesn't
        # exist", and on Python 3.14 that set grew to include
        # `PermissionError` — measured: patching `os.stat` to raise
        # `PermissionError(EACCES)` still makes `Path.is_file()` return
        # `False`, indistinguishable from a path that was never created.
        # A caller reading that as "no DB yet" instead of "couldn't check"
        # is exactly the inaccessible-reads-as-empty failure this method
        # exists to avoid.
        try:
            mode = path.stat().st_mode
        except FileNotFoundError as e:
            # The only shape that means "nothing has been created here
            # yet" — a caller may treat this as an empty, healthy store.
            raise MetricsDBUnavailable(
                path, "no such file", permission_denied=False, not_found=True
            ) from e
        except OSError as e:
            # Includes `NotADirectoryError` (a path component that should
            # be a directory is a plain file): a misconfigured path, not
            # an absent one, so it falls through to the generic branch
            # rather than being folded into `not_found` — `not_found`
            # tells a caller "nothing to report", and a bad path is
            # something to report.
            permission_denied = e.errno in (errno.EACCES, errno.EPERM)
            raise MetricsDBUnavailable(path, str(e), permission_denied=permission_denied) from e
        if not S_ISREG(mode):
            # Something exists at `path` (most likely a directory) but it
            # is not a regular file — also a misconfigured path, not an
            # absent one.
            raise MetricsDBUnavailable(
                path, f"not a regular file: {path}", permission_denied=False, not_found=False
            )

        # `quote` (default safe="/") percent-encodes `#` and `?`: left raw,
        # `#` starts a URI fragment and `?` starts the query string, so a
        # filename containing either silently truncates the path SQLite
        # opens and drops `mode=ro` from what's left of the query string —
        # measured to open a *different*, truncated path in default
        # read/write/create mode instead of raising.
        uri = f"file:{quote(path.as_posix())}?mode=ro"
        try:
            conn = sqlite3.connect(uri, uri=True)
        except sqlite3.OperationalError as e:
            raise MetricsDBUnavailable(
                path, str(e), permission_denied=looks_like_permission_denied(str(e))
            ) from e
        except sqlite3.DatabaseError as e:
            raise MetricsDBUnavailable(path, str(e), permission_denied=False) from e

        try:
            conn.row_factory = sqlite3.Row
            # Forces the actual file open now, inside this try, rather than
            # lazily on the caller's first query — where an access failure
            # would be indistinguishable from a real "no such table" finding.
            # Reads sqlite_master, not a bare `SELECT 1`: a constant-only
            # query never opens the pager on some SQLite builds (measured:
            # 3.47 lets it through, 3.51 does not), so it can silently skip
            # validating a corrupt file's header depending on which SQLite
            # the interpreter links.
            conn.execute("SELECT name FROM sqlite_master LIMIT 1")
        except sqlite3.OperationalError as e:
            conn.close()
            raise MetricsDBUnavailable(
                path, str(e), permission_denied=looks_like_permission_denied(str(e))
            ) from e
        except sqlite3.DatabaseError as e:
            conn.close()
            raise MetricsDBUnavailable(path, str(e), permission_denied=False) from e
        except BaseException:
            conn.close()
            raise

        instance = cls.__new__(cls)
        instance._conn = conn
        return instance

    def __init__(self, path: Path | str) -> None:
        path = Path(path)
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        # WAL + a generous busy timeout let concurrent `lh` processes share the
        # store without spurious "database is locked"; synchronous=NORMAL is the
        # recommended durability/throughput tradeoff under WAL.
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA busy_timeout=30000")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._create_tables()

    def _create_tables(self) -> None:
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS session_stats (
                session TEXT NOT NULL,
                date TEXT NOT NULL,
                model TEXT NOT NULL,
                profile TEXT NOT NULL DEFAULT '',
                project TEXT NOT NULL DEFAULT '',
                input_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0,
                cache_read INTEGER NOT NULL DEFAULT 0,
                cache_create INTEGER NOT NULL DEFAULT 0,
                cost REAL NOT NULL DEFAULT 0.0,
                user_id TEXT NOT NULL DEFAULT 'local',
                tenant_id TEXT NOT NULL DEFAULT 'local',
                event_id TEXT NOT NULL DEFAULT '',
                host TEXT NOT NULL DEFAULT '',
                workload TEXT NOT NULL DEFAULT '',
                agent TEXT NOT NULL DEFAULT '',
                billing_model TEXT NOT NULL DEFAULT 'per_token',
                billed_cost REAL,
                billed_cost_source TEXT NOT NULL DEFAULT 'unknown',
                api_equivalent_cost REAL,
                api_equivalent_status TEXT,
                api_price_basis TEXT,
                effort TEXT NOT NULL DEFAULT '',
                event_schema_version INTEGER NOT NULL DEFAULT 0,
                UNIQUE(session, model)
            )
        """)
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_stats_date ON session_stats(date)")
        # Written by `lh exec` before it spawns the agent, read by the ingest.
        # Keyed by the session id `lh exec` pins, which is the stem the agent
        # writes its transcript under and therefore the ingest's own join key.
        # A run that dies before writing a transcript leaves a row no session
        # joins; orphans are harmless to every reader and are not pruned.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS session_attribution (
                session TEXT PRIMARY KEY,
                workload TEXT NOT NULL DEFAULT '',
                host TEXT NOT NULL DEFAULT '',
                created_ts REAL NOT NULL
            )
        """)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS ingest_meta (
                session TEXT PRIMARY KEY,
                mtime_ns INTEGER NOT NULL
            )
        """)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS sink_outbox (
                sink_name TEXT NOT NULL,
                event_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT NOT NULL DEFAULT '',
                next_attempt_ts REAL,
                lease_until REAL,
                created_ts REAL NOT NULL,
                pending_since_ts REAL,
                PRIMARY KEY (sink_name, event_id)
            )
        """)
        self._migrate_outbox_pending_since()
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_outbox_pending "
            "ON sink_outbox(sink_name, status, next_attempt_ts)"
        )
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS loop_events (
                session TEXT NOT NULL,
                ts      REAL NOT NULL,
                project TEXT NOT NULL DEFAULT '',
                profile TEXT NOT NULL DEFAULT '',
                kind    TEXT NOT NULL,
                detail  TEXT NOT NULL DEFAULT ''
            )
        """)
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_loop_events_session ON loop_events(session, ts)"
        )
        # One row per agent launch actually started — written by `lh run` and
        # `lh exec` after every validation and after the dry-run diversion, not
        # by `resolve_launch`, which both callers reach before honouring
        # `--dry-run`. Append-only with no primary key: an event log, not state.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS launches (
                ts      REAL NOT NULL,
                profile TEXT NOT NULL,
                agent   TEXT NOT NULL,
                host    TEXT NOT NULL DEFAULT '',
                entry   TEXT NOT NULL
            )
        """)
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_launches_ts ON launches(ts)")
        self._migrate_identity_columns()
        self._conn.commit()

    def _migrate_outbox_pending_since(self) -> None:
        """Add `pending_since_ts` to an outbox created before it existed.

        Backfilled from `created_ts`, the only age such a row has: a row that
        was requeued before the column existed keeps the age doctor already
        reported for it, rather than one invented to look healthy.
        """
        cols = {row[1] for row in self._conn.execute("PRAGMA table_info(sink_outbox)")}
        if "pending_since_ts" not in cols:
            self._conn.execute("ALTER TABLE sink_outbox ADD COLUMN pending_since_ts REAL")
            self._conn.execute("UPDATE sink_outbox SET pending_since_ts = created_ts")

    def _migrate_identity_columns(self) -> None:
        """Add columns added after a database's creation to session_stats.

        Older databases created before the plugin system rename have a
        narrower schema. Use PRAGMA table_info to detect missing columns
        and ALTER TABLE them in. event_id is backfilled deterministically
        from (profile, session, model) for legacy rows so the remote sink
        has a stable idempotency key.

        host and workload (ADR-037) are added the same way and are *not*
        backfilled: nothing on disk can say which machine wrote a historical
        row or which caller asked for it, and an invented value would read as
        a fact.

        agent and billing_model (ADR-050) follow the same mechanism. `agent`
        is left unbackfilled like host/workload — nothing on disk says which
        adapter produced a historical row. `billing_model` defaults to
        `'per_token'` rather than empty: every row that predates the split
        was already priced against the per-token table, so that default
        recovers a fact rather than inventing one.
        """
        cols = {row[1] for row in self._conn.execute("PRAGMA table_info(session_stats)")}
        if "user_id" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN user_id TEXT NOT NULL DEFAULT 'local'"
            )
        if "tenant_id" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN tenant_id TEXT NOT NULL DEFAULT 'local'"
            )
        if "host" not in cols:
            self._conn.execute("ALTER TABLE session_stats ADD COLUMN host TEXT NOT NULL DEFAULT ''")
        if "workload" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN workload TEXT NOT NULL DEFAULT ''"
            )
        if "agent" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN agent TEXT NOT NULL DEFAULT ''"
            )
        if "billing_model" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN billing_model "
                "TEXT NOT NULL DEFAULT 'per_token'"
            )
        if "event_id" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN event_id TEXT NOT NULL DEFAULT ''"
            )
            from lazy_harness.monitoring.event_id import derive_event_id

            rows = self._conn.execute(
                "SELECT rowid, profile, session, model FROM session_stats WHERE event_id = ''"
            ).fetchall()
            for row in rows:
                eid = derive_event_id(
                    profile=row["profile"], session=row["session"], model=row["model"]
                )
                self._conn.execute(
                    "UPDATE session_stats SET event_id = ? WHERE rowid = ?",
                    (eid, row["rowid"]),
                )
        if "billed_cost" not in cols:
            self._conn.execute("ALTER TABLE session_stats ADD COLUMN billed_cost REAL")
            self._conn.execute(
                "UPDATE session_stats SET billed_cost = cost WHERE billing_model <> 'flat_rate'"
            )
        if "billed_cost_source" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN billed_cost_source "
                "TEXT NOT NULL DEFAULT 'unknown'"
            )
            self._conn.execute(
                "UPDATE session_stats SET billed_cost_source = 'subscription' "
                "WHERE billing_model = 'flat_rate'"
            )
        if "api_equivalent_cost" not in cols:
            self._conn.execute("ALTER TABLE session_stats ADD COLUMN api_equivalent_cost REAL")
        if "api_equivalent_status" not in cols:
            self._conn.execute("ALTER TABLE session_stats ADD COLUMN api_equivalent_status TEXT")
        if "api_price_basis" not in cols:
            self._conn.execute("ALTER TABLE session_stats ADD COLUMN api_price_basis TEXT")
        if "effort" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN effort TEXT NOT NULL DEFAULT ''"
            )
        if "event_schema_version" not in cols:
            self._conn.execute(
                "ALTER TABLE session_stats ADD COLUMN event_schema_version "
                "INTEGER NOT NULL DEFAULT 0"
            )

    def upsert_stats(self, entries: list[dict[str, Any]]) -> int:
        affected = 0
        for entry in entries:
            billing_model = str(entry.get("billing_model", "per_token"))
            billed_cost = (
                entry["billed_cost"]
                if "billed_cost" in entry
                else (None if billing_model == "flat_rate" else entry.get("cost", 0.0))
            )
            billed_source = str(
                entry.get(
                    "billed_cost_source",
                    "subscription" if billing_model == "flat_rate" else "unknown",
                )
            )
            basis = entry.get("api_price_basis")
            basis_json = json.dumps(basis, sort_keys=True) if isinstance(basis, dict) else basis
            self._conn.execute(
                """INSERT INTO session_stats
                (session, date, model, profile, project, input_tokens, output_tokens,
                 cache_read, cache_create, cost, agent, billing_model, billed_cost,
                 billed_cost_source, api_equivalent_cost, api_equivalent_status,
                 api_price_basis, effort, event_schema_version)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session, model) DO UPDATE SET
                    date=excluded.date,
                    profile=excluded.profile,
                    project=excluded.project,
                    input_tokens=excluded.input_tokens,
                    output_tokens=excluded.output_tokens,
                    cache_read=excluded.cache_read,
                    cache_create=excluded.cache_create,
                    cost=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.cost ELSE session_stats.cost END,
                    agent=excluded.agent,
                    billing_model=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.billing_model ELSE session_stats.billing_model END,
                    billed_cost=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.billed_cost ELSE session_stats.billed_cost END,
                    billed_cost_source=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.billed_cost_source ELSE session_stats.billed_cost_source END,
                    api_equivalent_cost=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.api_equivalent_cost
                        ELSE session_stats.api_equivalent_cost END,
                    api_equivalent_status=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.api_equivalent_status
                        ELSE session_stats.api_equivalent_status END,
                    api_price_basis=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.api_price_basis ELSE session_stats.api_price_basis END,
                    effort=CASE
                        WHEN excluded.event_schema_version >= session_stats.event_schema_version
                        THEN excluded.effort ELSE session_stats.effort END,
                    event_schema_version=MAX(
                        session_stats.event_schema_version, excluded.event_schema_version
                    )""",
                (
                    entry["session"],
                    entry["date"],
                    entry["model"],
                    entry.get("profile", ""),
                    entry.get("project", ""),
                    entry.get("input", 0),
                    entry.get("output", 0),
                    entry.get("cache_read", 0),
                    entry.get("cache_create", 0),
                    entry.get("cost", 0.0),
                    entry.get("agent", ""),
                    billing_model,
                    billed_cost,
                    billed_source,
                    entry.get("api_equivalent_cost"),
                    entry.get("api_equivalent_status"),
                    basis_json,
                    entry.get("effort", ""),
                    _stats_schema_version(entry),
                ),
            )
            affected += 1
        self._conn.commit()
        return affected

    def upsert_event(self, event: MetricEvent) -> None:
        # A receiver can see a v3 event and later the enriched v4 replay.  The
        # event id, not arrival order, identifies that one logical row.
        self._conn.execute(
            "DELETE FROM session_stats WHERE event_id = ? AND event_id <> '' "
            "AND (session <> ? OR model <> ?)",
            (event.event_id, event.session, event.model),
        )
        basis_json = (
            json.dumps(event.api_price_basis, sort_keys=True)
            if event.api_price_basis is not None
            else None
        )
        if event.schema_version < 4:
            flat_rate = event.billing_model == "flat_rate"
            billed_cost = None if flat_rate else event.cost
            billed_cost_source = "subscription" if flat_rate else event.cost_source or "unknown"
        else:
            billed_cost = event.billed_cost
            billed_cost_source = event.billed_cost_source
        self._conn.execute(
            """
            INSERT INTO session_stats
                (session, date, model, profile, project,
                 input_tokens, output_tokens, cache_read, cache_create, cost,
                 user_id, tenant_id, event_id, host, workload, agent, billing_model,
                 billed_cost, billed_cost_source, api_equivalent_cost,
                 api_equivalent_status, api_price_basis, effort, event_schema_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session, model) DO UPDATE SET
                date=excluded.date,
                profile=excluded.profile,
                project=excluded.project,
                input_tokens=excluded.input_tokens,
                output_tokens=excluded.output_tokens,
                cache_read=excluded.cache_read,
                cache_create=excluded.cache_create,
                cost=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.cost ELSE session_stats.cost END,
                user_id=excluded.user_id,
                tenant_id=excluded.tenant_id,
                event_id=excluded.event_id,
                host=excluded.host,
                workload=excluded.workload,
                agent=excluded.agent,
                billing_model=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.billing_model ELSE session_stats.billing_model END,
                billed_cost=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.billed_cost ELSE session_stats.billed_cost END,
                billed_cost_source=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.billed_cost_source ELSE session_stats.billed_cost_source END,
                api_equivalent_cost=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.api_equivalent_cost ELSE session_stats.api_equivalent_cost END,
                api_equivalent_status=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.api_equivalent_status
                    ELSE session_stats.api_equivalent_status END,
                api_price_basis=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.api_price_basis ELSE session_stats.api_price_basis END,
                effort=CASE
                    WHEN excluded.event_schema_version >= session_stats.event_schema_version
                    THEN excluded.effort ELSE session_stats.effort END,
                event_schema_version=MAX(
                    session_stats.event_schema_version, excluded.event_schema_version
                )
            """,
            (
                event.session,
                event.date,
                event.model,
                event.profile,
                event.project,
                event.input_tokens,
                event.output_tokens,
                event.cache_read,
                event.cache_create,
                event.cost,
                event.user_id,
                event.tenant_id,
                event.event_id,
                event.host,
                event.workload,
                event.agent,
                event.billing_model,
                billed_cost,
                billed_cost_source,
                event.api_equivalent_cost,
                event.api_equivalent_status,
                basis_json,
                event.effort,
                event.schema_version,
            ),
        )
        self._conn.commit()

    def set_attribution(self, *, session: str, workload: str, host: str = "") -> None:
        """Record who a session's cost belongs to, keyed by session id."""
        self._conn.execute(
            """INSERT INTO session_attribution (session, workload, host, created_ts)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(session) DO UPDATE SET
                   workload=excluded.workload,
                   host=excluded.host,
                   created_ts=excluded.created_ts""",
            (session, workload, host, time.time()),
        )
        self._conn.commit()

    def delete_attribution(self, session: str) -> None:
        """Drop one attribution row. Used when reconciliation moves it."""
        self._conn.execute("DELETE FROM session_attribution WHERE session = ?", (session,))
        self._conn.commit()

    def attribution_map(self) -> dict[str, str]:
        """session -> workload for every recorded attribution."""
        rows = self._conn.execute("SELECT session, workload FROM session_attribution").fetchall()
        return {r["session"]: r["workload"] for r in rows}

    def backfill_host(self, host: str, *, dry_run: bool = False) -> BackfillReport:
        """Stamp `host` on every stats row that has none, and re-queue what was
        already sent without it.

        Safe because of what a local metrics DB is: the ingest reads only the
        transcripts on the machine it runs on and writes only that machine's
        store, so a row here with no host was produced here. Stamping the local
        answer recovers a fact rather than inventing one — but only on this
        machine's own DB, which is why the host is passed in by the caller that
        resolved it rather than read from the environment down here.

        The remote upserts by `event_id`, and `derive_event_id` does not take
        `host`, so a re-queued payload corrects the remote row in place instead
        of landing as a second one. Only rows the outbox already carries are
        re-queued: a row it never carried was never sent, and minting an entry
        for it would push unsent history under the guise of a fix.
        """
        if dry_run:
            return self._backfill_host_preview(host)

        cur = self._conn.execute(
            "UPDATE session_stats SET host = ? WHERE host = ''",
            (host,),
        )
        rows_stamped = cur.rowcount

        requeued = 0
        for sink_name, event_id, payload_json in self._conn.execute(
            """
            SELECT o.sink_name, o.event_id, o.payload_json
            FROM sink_outbox o
            JOIN session_stats s ON s.event_id = o.event_id
            WHERE s.host = ?
            """,
            (host,),
        ).fetchall():
            try:
                payload = json.loads(payload_json)
            except (TypeError, ValueError):
                continue
            if not isinstance(payload, dict) or payload.get("host"):
                continue
            payload["host"] = host
            self._conn.execute(
                """
                UPDATE sink_outbox
                SET payload_json = ?, status = 'pending', attempts = 0,
                    last_error = '', next_attempt_ts = NULL, lease_until = NULL
                WHERE sink_name = ? AND event_id = ?
                """,
                (json.dumps(payload), sink_name, event_id),
            )
            requeued += 1

        self._conn.commit()
        return BackfillReport(rows_stamped=rows_stamped, events_requeued=requeued)

    def _backfill_host_preview(self, host: str) -> BackfillReport:
        """Count what `backfill_host` would change, touching nothing.

        Counts the outbox side by the same join the apply path uses, against
        the rows that are *about* to be stamped rather than the ones already
        stamped — the one place the two paths cannot share a query.
        """
        rows = self._conn.execute("SELECT COUNT(*) FROM session_stats WHERE host = ''").fetchone()[
            0
        ]
        candidates = self._conn.execute(
            """
            SELECT o.payload_json
            FROM sink_outbox o
            JOIN session_stats s ON s.event_id = o.event_id
            WHERE s.host = ''
            """
        ).fetchall()
        requeued = 0
        for (payload_json,) in candidates:
            try:
                payload = json.loads(payload_json)
            except (TypeError, ValueError):
                continue
            if isinstance(payload, dict) and not payload.get("host"):
                requeued += 1
        return BackfillReport(rows_stamped=rows, events_requeued=requeued)

    def rename_profile(self, old: str, new: str) -> dict[str, int]:
        """Rename `old` to `new` everywhere `RENAME_PROFILE_TABLES` names, in
        one transaction.

        `session_stats` rows also get a fresh `event_id`
        (`derive_event_id(profile=new, ...)`): the remote sink upserts by that
        id, and leaving it derived from `old` means the next re-ingest or
        re-send of a continuing session mints a second remote row instead of
        updating the first. Refused up front when a pending `sink_outbox` row
        still references profile `old` — by its payload, or by an `event_id`
        that still matches a `session_stats` row for `old`, or by an
        `event_id` that matches no local `session_stats` row at all (an
        already re-keyed row a plain JOIN on `event_id` would miss:
        `upsert_event` moves a row's `event_id` in place). The operator drains
        it first (`lh metrics drain`), so the row it eventually sends carries
        an id the remote can still recognise. `BEGIN IMMEDIATE` covers the
        guard and every write in one transaction, so a concurrent ingest
        cannot enqueue a pending row for `old` between the guard and the
        commit; any failure rolls back rather than leaving a half-applied
        rename for the connection's next `commit()`.
        """
        if old == new:
            raise RenameProfileError(f"old and new profile are both {old!r}")

        self._conn.execute("BEGIN IMMEDIATE")
        try:
            pending = self._conn.execute(
                """
                SELECT COUNT(*) FROM sink_outbox o
                WHERE o.status = 'pending' AND (
                    o.event_id IN (SELECT event_id FROM session_stats WHERE profile = ?)
                    OR json_extract(o.payload_json, '$.profile') = ?
                    OR o.event_id NOT IN (SELECT event_id FROM session_stats)
                )
                """,
                (old, old),
            ).fetchone()[0]
            if pending:
                raise RenameProfileError(
                    f"{pending} pending outbox row(s) reference event_ids for profile {old!r}; "
                    "drain them first with `lh metrics drain`"
                )

            from lazy_harness.monitoring.event_id import derive_event_id

            rows = self._conn.execute(
                "SELECT rowid, session, model FROM session_stats WHERE profile = ?", (old,)
            ).fetchall()
            for row in rows:
                new_event_id = derive_event_id(
                    profile=new, session=row["session"], model=row["model"]
                )
                self._conn.execute(
                    "UPDATE session_stats SET profile = ?, event_id = ? WHERE rowid = ?",
                    (new, new_event_id, row["rowid"]),
                )

            counts: dict[str, int] = {"session_stats": len(rows)}
            for table in ("loop_events", "launches"):
                cur = self._conn.execute(
                    f"UPDATE {table} SET profile = ? WHERE profile = ?", (new, old)
                )
                counts[table] = cur.rowcount

            self._conn.commit()
        except BaseException:
            self._conn.rollback()
            raise
        return counts

    def get_ingest_mtime(self, session: str) -> int | None:
        row = self._conn.execute(
            "SELECT mtime_ns FROM ingest_meta WHERE session = ?", (session,)
        ).fetchone()
        return int(row["mtime_ns"]) if row is not None else None

    def set_ingest_mtime(self, session: str, mtime_ns: int) -> None:
        self._conn.execute(
            """INSERT INTO ingest_meta (session, mtime_ns) VALUES (?, ?)
               ON CONFLICT(session) DO UPDATE SET mtime_ns=excluded.mtime_ns""",
            (session, mtime_ns),
        )
        self._conn.commit()

    def insert_stats(self, entries: list[dict[str, Any]]) -> int:
        inserted = 0
        for entry in entries:
            billing_model = str(entry.get("billing_model", "per_token"))
            billed_cost = (
                entry["billed_cost"]
                if "billed_cost" in entry
                else (None if billing_model == "flat_rate" else entry.get("cost", 0.0))
            )
            billed_source = str(
                entry.get(
                    "billed_cost_source",
                    "subscription" if billing_model == "flat_rate" else "unknown",
                )
            )
            basis = entry.get("api_price_basis")
            basis_json = json.dumps(basis, sort_keys=True) if isinstance(basis, dict) else basis
            try:
                self._conn.execute(
                    """INSERT OR IGNORE INTO session_stats
                    (session, date, model, profile, project, input_tokens, output_tokens,
                     cache_read, cache_create, cost, agent, billing_model, billed_cost,
                     billed_cost_source, api_equivalent_cost, api_equivalent_status,
                     api_price_basis, effort, event_schema_version)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        entry["session"],
                        entry["date"],
                        entry["model"],
                        entry.get("profile", ""),
                        entry.get("project", ""),
                        entry.get("input", 0),
                        entry.get("output", 0),
                        entry.get("cache_read", 0),
                        entry.get("cache_create", 0),
                        entry.get("cost", 0.0),
                        entry.get("agent", ""),
                        billing_model,
                        billed_cost,
                        billed_source,
                        entry.get("api_equivalent_cost"),
                        entry.get("api_equivalent_status"),
                        basis_json,
                        entry.get("effort", ""),
                        _stats_schema_version(entry),
                    ),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                pass
        self._conn.commit()
        return inserted

    def query_stats(self, period: str = "all", since: str | None = None) -> list[dict[str, Any]]:
        if since:
            rows = self._conn.execute(
                "SELECT * FROM session_stats WHERE date >= ? ORDER BY date DESC", (since,)
            ).fetchall()
        elif period == "all":
            rows = self._conn.execute("SELECT * FROM session_stats ORDER BY date DESC").fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM session_stats WHERE date LIKE ? ORDER BY date DESC", (f"{period}%",)
            ).fetchall()

        return [
            {
                "session": r["session"],
                "date": r["date"],
                "model": r["model"],
                "profile": r["profile"],
                "project": r["project"],
                "input": r["input_tokens"],
                "output": r["output_tokens"],
                "cache_read": r["cache_read"],
                "cache_create": r["cache_create"],
                "cost": r["cost"],
                "host": r["host"],
                "workload": r["workload"],
                "agent": r["agent"],
                "billing_model": r["billing_model"],
                "billed_cost": r["billed_cost"],
                "billed_cost_source": r["billed_cost_source"],
                "api_equivalent_cost": r["api_equivalent_cost"],
                "api_equivalent_status": r["api_equivalent_status"],
                "api_price_basis": r["api_price_basis"],
                "effort": r["effort"],
            }
            for r in rows
        ]

    def aggregate_costs(self, period: str = "all", since: str | None = None) -> dict[str, Any]:
        if since:
            row = self._conn.execute(
                f"""
                SELECT COALESCE(SUM(cost), 0) as total_cost,
                       COALESCE(SUM(billed_cost), 0) as billed_cost,
                       SUM(api_equivalent_cost) as api_equivalent_cost,
                       COUNT(billed_cost) as billed_coverage,
                       COUNT(api_equivalent_cost) as api_equivalent_coverage,
                       COALESCE(SUM(input_tokens), 0) as total_input,
                       COALESCE(SUM(output_tokens), 0) as total_output,
                       COUNT(DISTINCT {SESSION_COUNT_EXPR}) as session_count
                FROM session_stats WHERE date >= ?""",
                (since,),
            ).fetchone()
        elif period == "all":
            row = self._conn.execute(f"""
                SELECT COALESCE(SUM(cost), 0) as total_cost,
                       COALESCE(SUM(billed_cost), 0) as billed_cost,
                       SUM(api_equivalent_cost) as api_equivalent_cost,
                       COUNT(billed_cost) as billed_coverage,
                       COUNT(api_equivalent_cost) as api_equivalent_coverage,
                       COALESCE(SUM(input_tokens), 0) as total_input,
                       COALESCE(SUM(output_tokens), 0) as total_output,
                       COUNT(DISTINCT {SESSION_COUNT_EXPR}) as session_count
                FROM session_stats""").fetchone()
        else:
            row = self._conn.execute(
                f"""
                SELECT COALESCE(SUM(cost), 0) as total_cost,
                       COALESCE(SUM(billed_cost), 0) as billed_cost,
                       SUM(api_equivalent_cost) as api_equivalent_cost,
                       COUNT(billed_cost) as billed_coverage,
                       COUNT(api_equivalent_cost) as api_equivalent_coverage,
                       COALESCE(SUM(input_tokens), 0) as total_input,
                       COALESCE(SUM(output_tokens), 0) as total_output,
                       COUNT(DISTINCT {SESSION_COUNT_EXPR}) as session_count
                FROM session_stats WHERE date LIKE ?""",
                (f"{period}%",),
            ).fetchone()

        return {
            "total_cost": round(row["total_cost"], 2),
            "billed_cost": round(row["billed_cost"], 2),
            "api_equivalent_cost": (
                round(row["api_equivalent_cost"], 2)
                if row["api_equivalent_cost"] is not None
                else None
            ),
            "billed_coverage": row["billed_coverage"],
            "api_equivalent_coverage": row["api_equivalent_coverage"],
            "total_input": row["total_input"],
            "total_output": row["total_output"],
            "session_count": row["session_count"],
        }

    def outbox_enqueue(self, *, sink_name: str, event_id: str, payload_json: str) -> None:
        now = time.time()
        self._conn.execute(
            """
            INSERT INTO sink_outbox (
                sink_name, event_id, payload_json, status, attempts,
                last_error, next_attempt_ts, lease_until, created_ts, pending_since_ts
            ) VALUES (?, ?, ?, 'pending', 0, '', NULL, NULL, ?, ?)
            ON CONFLICT(sink_name, event_id) DO UPDATE SET
                payload_json = excluded.payload_json,
                pending_since_ts = CASE
                    WHEN sink_outbox.status = 'sent' THEN excluded.pending_since_ts
                    ELSE sink_outbox.pending_since_ts
                END,
                status = 'pending',
                next_attempt_ts = NULL,
                lease_until = NULL,
                last_error = ''
            WHERE sink_outbox.payload_json <> excluded.payload_json
            """,
            (sink_name, event_id, payload_json, now, now),
        )
        self._conn.commit()

    def outbox_claim(
        self, *, sink_name: str, batch_size: int, lease_seconds: int
    ) -> list[OutboxRow]:
        now = time.time()
        lease_until = now + lease_seconds
        # Acquire the write lock up front so the SELECT-then-UPDATE claim is
        # atomic against other processes: a second claimer blocks here (on
        # busy_timeout) instead of reading the same pending rows and double-sending.
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            candidates = self._conn.execute(
                """
                SELECT sink_name, event_id, payload_json, status, attempts,
                       last_error, next_attempt_ts, lease_until
                FROM sink_outbox
                WHERE sink_name = ?
                  AND (
                    (status = 'pending' AND (next_attempt_ts IS NULL OR next_attempt_ts <= ?))
                    OR (status = 'sending' AND (lease_until IS NULL OR lease_until <= ?))
                  )
                ORDER BY created_ts ASC
                LIMIT ?
                """,
                (sink_name, now, now, batch_size),
            ).fetchall()
            claimed: list[OutboxRow] = []
            for row in candidates:
                self._conn.execute(
                    """
                    UPDATE sink_outbox
                    SET status = 'sending', lease_until = ?
                    WHERE sink_name = ? AND event_id = ?
                    """,
                    (lease_until, row["sink_name"], row["event_id"]),
                )
                claimed.append(
                    OutboxRow(
                        sink_name=row["sink_name"],
                        event_id=row["event_id"],
                        payload_json=row["payload_json"],
                        status="sending",
                        attempts=row["attempts"],
                        last_error=row["last_error"],
                        next_attempt_ts=row["next_attempt_ts"],
                        lease_until=lease_until,
                    )
                )
            self._conn.commit()
        except BaseException:
            # Without this the RESERVED lock survives the failure: the next
            # claim on this connection cannot BEGIN, and other processes see
            # "database is locked".
            self._conn.rollback()
            raise
        return claimed

    def outbox_mark_sent(self, sink_name: str, event_id: str) -> None:
        self._conn.execute(
            "UPDATE sink_outbox SET status = 'sent', lease_until = NULL "
            "WHERE sink_name = ? AND event_id = ?",
            (sink_name, event_id),
        )
        self._conn.commit()

    def outbox_mark_failed(
        self, sink_name: str, event_id: str, *, error: str, retry_after_seconds: float
    ) -> None:
        next_ts = time.time() + retry_after_seconds
        self._conn.execute(
            """
            UPDATE sink_outbox
            SET status = 'pending',
                attempts = attempts + 1,
                last_error = ?,
                next_attempt_ts = ?,
                lease_until = NULL
            WHERE sink_name = ? AND event_id = ?
            """,
            (error, next_ts, sink_name, event_id),
        )
        self._conn.commit()

    def outbox_list_pending(self, *, sink_name: str, due_now: bool = True) -> list[OutboxRow]:
        now = time.time()
        if due_now:
            rows = self._conn.execute(
                """
                SELECT sink_name, event_id, payload_json, status, attempts,
                       last_error, next_attempt_ts, lease_until
                FROM sink_outbox
                WHERE sink_name = ? AND status = 'pending'
                  AND (next_attempt_ts IS NULL OR next_attempt_ts <= ?)
                ORDER BY created_ts ASC
                """,
                (sink_name, now),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT sink_name, event_id, payload_json, status, attempts,
                       last_error, next_attempt_ts, lease_until
                FROM sink_outbox
                WHERE sink_name = ? AND status = 'pending'
                ORDER BY created_ts ASC
                """,
                (sink_name,),
            ).fetchall()
        return [
            OutboxRow(
                sink_name=r["sink_name"],
                event_id=r["event_id"],
                payload_json=r["payload_json"],
                status=r["status"],
                attempts=r["attempts"],
                last_error=r["last_error"],
                next_attempt_ts=r["next_attempt_ts"],
                lease_until=r["lease_until"],
            )
            for r in rows
        ]

    def outbox_list_sending(self, *, sink_name: str) -> list[OutboxRow]:
        rows = self._conn.execute(
            """
            SELECT sink_name, event_id, payload_json, status, attempts,
                   last_error, next_attempt_ts, lease_until
            FROM sink_outbox
            WHERE sink_name = ? AND status = 'sending'
            ORDER BY created_ts ASC
            """,
            (sink_name,),
        ).fetchall()
        return [
            OutboxRow(
                sink_name=r["sink_name"],
                event_id=r["event_id"],
                payload_json=r["payload_json"],
                status=r["status"],
                attempts=r["attempts"],
                last_error=r["last_error"],
                next_attempt_ts=r["next_attempt_ts"],
                lease_until=r["lease_until"],
            )
            for r in rows
        ]

    def outbox_stats(self, sink_name: str) -> dict[str, Any]:
        row = self._conn.execute(
            """
            SELECT
                SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status='sending' THEN 1 ELSE 0 END) AS sending,
                SUM(CASE WHEN status='sent' THEN 1 ELSE 0 END) AS sent,
                MIN(CASE WHEN status='pending' THEN created_ts END) AS oldest_pending_ts,
                MAX(next_attempt_ts) AS next_attempt_ts
            FROM sink_outbox
            WHERE sink_name = ?
            """,
            (sink_name,),
        ).fetchone()
        return {
            "pending": int(row["pending"] or 0),
            "sending": int(row["sending"] or 0),
            "sent": int(row["sent"] or 0),
            "oldest_pending_ts": row["oldest_pending_ts"],
            "next_attempt_ts": row["next_attempt_ts"],
        }

    def outbox_delivery_health(self, sink_name: str) -> dict[str, Any]:
        """How badly this sink's undelivered rows are going, by attempt count.

        `status != 'sent'` rather than `status = 'pending'`: a process killed
        mid-POST leaves its row in 'sending', and `outbox_claim` only takes it
        back once the lease expires. Scoping to 'pending' would hide exactly
        the crash this is meant to catch.

        Attempts and age, because neither alone is sufficient. `attempts`
        counts what the drain actually tried, which cannot be confused with a
        machine nobody used — but it is blind to a queue that stalls while
        every POST succeeds. An unchanged re-enqueue used to resurrect a
        delivered row, so the drain re-sent the same oldest batch forever with
        `attempts` pinned at 0 and a backlog six days deep.

        `oldest_undelivered_ts` catches a queue whose rows are never delivered.
        It is safe against the machine nobody used, which is why age was
        rejected here before: an idle machine has nothing undelivered to age.
        Callers cross it with enqueue freshness to tell a stalled queue from a
        cold one.

        It reads `pending_since_ts`, not `created_ts`: a reprice returns
        delivered history to the queue, and that is new work, not a stall.
        The price is that a row delivered and then resurrected starts a new
        age, so the treadmill above is no longer visible here. It is stopped at
        its cause instead: an unchanged payload never requeues, and a test
        asserts that ingesting an unchanged session twice yields byte-identical
        payloads.
        """
        row = self._conn.execute(
            """
            SELECT
                COUNT(*) AS undelivered,
                COALESCE(MAX(attempts), 0) AS max_attempts,
                MIN(pending_since_ts) AS oldest_undelivered_ts,
                COALESCE((
                    SELECT last_error FROM sink_outbox
                    WHERE sink_name = ? AND status != 'sent'
                    ORDER BY attempts DESC, created_ts ASC
                    LIMIT 1
                ), '') AS last_error
            FROM sink_outbox
            WHERE sink_name = ? AND status != 'sent'
            """,
            (sink_name, sink_name),
        ).fetchone()
        return {
            "undelivered": int(row["undelivered"] or 0),
            "max_attempts": int(row["max_attempts"] or 0),
            "oldest_undelivered_ts": row["oldest_undelivered_ts"],
            "last_error": row["last_error"] or "",
        }

    def outbox_last_enqueued_ts(self, sink_name: str) -> float | None:
        """When this sink last had an event enqueued, across every status.

        Deliberately not scoped to `status='sent'`: a sink that drained its
        entire backlog days ago and has taken nothing new since is stale, not
        healthy — `lh doctor`'s freshness check reads this to tell "nothing
        new is happening" apart from "everything is flowing".
        """
        row = self._conn.execute(
            "SELECT MAX(created_ts) AS last_ts FROM sink_outbox WHERE sink_name = ?",
            (sink_name,),
        ).fetchone()
        return row["last_ts"]

    def outbox_reset_backoff(self, sink_name: str) -> None:
        self._conn.execute(
            """
            UPDATE sink_outbox
            SET next_attempt_ts = NULL
            WHERE sink_name = ? AND status = 'pending'
            """,
            (sink_name,),
        )
        self._conn.commit()

    def _now(self) -> float:
        """Seam for tests that need a cutoff between two writes."""
        return time.time()

    def record_loop_event(
        self,
        session: str,
        kind: str,
        project: str = "",
        profile: str = "",
        detail: str = "",
    ) -> None:
        self._conn.execute(
            "INSERT INTO loop_events (session, ts, project, profile, kind, "
            "detail) VALUES (?, ?, ?, ?, ?, ?)",
            (session, self._now(), project, profile, kind, detail),
        )
        self._conn.commit()

    def clear_goal_verdict(self, session: str) -> None:
        """Delete any prior goal_declared/goal_absent row for `session`.

        Call before `record_loop_event` when recording the compound-loop
        worker's per-session goal verdict. The worker re-evaluates a session
        as it grows (`should_reprocess`), and `loop_events` carries no
        per-session unique constraint — a naive insert on every reprocess
        would double-count the ratio this table exists to produce. Deleting
        the previous verdict first makes the most recent processing's
        judgment the one that counts, so a reprocessed session still
        contributes exactly one row toward `goal_declared`/`goal_absent`.
        """
        self._conn.execute(
            "DELETE FROM loop_events WHERE session = ? AND kind IN "
            "('goal_declared', 'goal_absent')",
            (session,),
        )
        self._conn.commit()

    def clear_agent_dispatches(self, session: str) -> None:
        """Delete any prior `agent_dispatched` rows for `session`.

        Same idempotency shape as `clear_goal_verdict`, for the same reason:
        the compound-loop worker rescans the whole transcript on every
        reprocess (`should_reprocess`), so inserting one row per dispatch
        found on every scan would double-count already-recorded dispatches.
        Clearing first makes the latest scan authoritative.
        """
        self._conn.execute(
            "DELETE FROM loop_events WHERE session = ? AND kind = 'agent_dispatched'",
            (session,),
        )
        self._conn.commit()

    def has_loop_event(self, session: str, kind: str) -> bool:
        """True once at least one `kind` row exists for `session`.

        Used by the Stop-hook soft-enforcement guard to check whether
        verification already ran (`verify_ran`) or whether it already fired
        its once-per-session block (`verify_block`), without loading and
        counting every row for the session.
        """
        row = self._conn.execute(
            "SELECT 1 FROM loop_events WHERE session = ? AND kind = ? LIMIT 1",
            (session, kind),
        ).fetchone()
        return row is not None

    def loop_event_counts(self, since_ts: float | None = None) -> dict[str, int]:
        if since_ts is None:
            rows = self._conn.execute(
                "SELECT kind, COUNT(*) AS n FROM loop_events GROUP BY kind"
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT kind, COUNT(*) AS n FROM loop_events WHERE ts >= ? GROUP BY kind",
                (since_ts,),
            ).fetchall()
        return {row["kind"]: row["n"] for row in rows}

    def record_launch(self, *, profile: str, agent: str, entry: str, host: str = "") -> None:
        """Append one launch event.

        `entry` is validated rather than stored as given: the column is the
        dimension the adoption check groups by, and a third spelling reaching
        it would split one entry point's count in two without any reader
        noticing.
        """
        if entry not in LAUNCH_ENTRIES:
            raise ValueError(f"unknown launch entry {entry!r}; expected one of {LAUNCH_ENTRIES}")
        self._conn.execute(
            "INSERT INTO launches (ts, profile, agent, host, entry) VALUES (?, ?, ?, ?, ?)",
            (self._now(), profile, agent, host, entry),
        )
        self._conn.commit()

    def launch_counts(self, since_ts: float | None = None) -> dict[tuple[str, str, str], int]:
        """Launches per `(profile, agent, entry)`, optionally since `since_ts`.

        The adoption check in the blast-radius design reads one cell of this:
        launches on a non-Claude profile over a trailing window.
        """
        sql = "SELECT profile, agent, entry, COUNT(*) AS n FROM launches"
        params: tuple[float, ...] = ()
        if since_ts is not None:
            sql += " WHERE ts >= ?"
            params = (since_ts,)
        sql += " GROUP BY profile, agent, entry"
        rows = self._conn.execute(sql, params).fetchall()
        return {(r["profile"], r["agent"], r["entry"]): r["n"] for r in rows}

    def launch_to_session_ratio(self, *, days: int = 28) -> dict[str, LaunchRatio]:
        """Launches per ingested session, per profile, over one trailing window.

        The blast-radius design of 2026-09-13, at `:1035-1056`, records that
        this could not be computed at all: `git log -S "CREATE TABLE launches"`
        found the string only in that document's own SQL block, so there was
        no numerator at any window. The table above supplies it, but the
        *number* still needs an accumulated window, so an
        empty result here means "not measured yet", never "zero".

        The two halves are keyed differently — `launches.ts` is an epoch
        instant, `session_stats.date` a local day — so both cutoffs come from
        one `_now()` floored to the same local midnight. Bounding only the
        numerator would divide a month of launches by every session ever
        ingested: the same design rejects `session_stats` as an unwindowed
        denominator precisely because its rows outlive their transcripts.

        `ratio` is None when the window holds no sessions for a profile.
        Launches with no denominator are uncalibrated, not infinite.
        """
        cutoff_day = date.fromtimestamp(self._now()) - timedelta(days=days)
        cutoff_ts = datetime.combine(cutoff_day, datetime.min.time()).timestamp()

        launches = {
            r["profile"]: r["n"]
            for r in self._conn.execute(
                "SELECT profile, COUNT(*) AS n FROM launches WHERE ts >= ? GROUP BY profile",
                (cutoff_ts,),
            ).fetchall()
        }
        sessions = {
            r["profile"]: r["n"]
            for r in self._conn.execute(
                f"SELECT profile, COUNT(DISTINCT {SESSION_COUNT_EXPR}) AS n FROM session_stats "
                "WHERE date >= ? GROUP BY profile",
                (cutoff_day.isoformat(),),
            ).fetchall()
        }
        out: dict[str, LaunchRatio] = {}
        for profile in sorted(set(launches) | set(sessions)):
            seen = launches.get(profile, 0)
            ingested = sessions.get(profile, 0)
            out[profile] = LaunchRatio(
                profile=profile,
                launches=seen,
                sessions=ingested,
                ratio=None if ingested == 0 else seen / ingested,
            )
        return out

    def close(self) -> None:
        self._conn.close()


@dataclass(frozen=True, slots=True)
class LaunchRatio:
    """One profile's launch-to-session ratio over a stated window."""

    profile: str
    launches: int
    sessions: int
    ratio: float | None


@dataclass(frozen=True, slots=True)
class BackfillReport:
    """What one `backfill_host` pass changed.

    Two counters rather than one: a pass can stamp local rows while re-queueing
    nothing, which is the normal shape for history the outbox no longer holds.
    Collapsing them would report that as a full correction.
    """

    rows_stamped: int
    events_requeued: int


@dataclass(frozen=True, slots=True)
class OutboxRow:
    sink_name: str
    event_id: str
    payload_json: str
    status: str
    attempts: int
    last_error: str
    next_attempt_ts: float | None
    lease_until: float | None
