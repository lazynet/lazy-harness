"""lh memory — diagnostic commands for the memory stack (ADR-030 G7)."""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path

import click

from lazy_harness.agents.base import AgentAdapter
from lazy_harness.core.config import Config, ConfigError, load_config
from lazy_harness.core.decay import apply_decay, find_decay_candidates
from lazy_harness.core.memory_store import memory_dir_lock
from lazy_harness.core.paths import config_file
from lazy_harness.core.proposals import (
    _RATIONALE_PREFIX,
    _RULE_PREFIX,
    EXPIRED_PROPOSALS_FILE,
    PendingProposal,
    _remove_proposal,
    append_block,
    parse_proposals,
)
from lazy_harness.core.proposals import format_entry_block as _format_entry_block
from lazy_harness.core.reconcile import detect_schema_drift
from lazy_harness.llm.invoke import run_inference


def _load_config_for_consolidate() -> Config:
    """Load config.toml, defaulting to an empty Config on missing/unloadable.

    A default `Config()` resolves the `distill` role through the deprecated
    `[compound_loop]` bridge (`resolve_role`), which lands on `ClaudeBackend`
    and its default model — the same bootstrap default as the compound-loop
    worker.
    """
    cf = config_file()
    if not cf.is_file():
        return Config()
    try:
        return load_config(cf)
    except ConfigError:
        return Config()


@click.group("memory")
def memory() -> None:
    """Diagnostic commands for the memory stack."""


@memory.command("budget")
@click.option("--profile", default=None, help="Configured profile; defaults to [profiles].default.")
@click.option("--cwd", type=click.Path(file_okay=False, path_type=Path), default=None)
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable inventory.")
def budget(profile: str | None, cwd: Path | None, as_json: bool) -> None:
    """Show static instruction bytes for one profile and working directory."""
    from lazy_harness.agents.registry import AgentNotFoundError
    from lazy_harness.core.context_budget import inspect_context_budget
    from lazy_harness.deploy.engine import UnknownProfileError
    from lazy_harness.hooks.builtins.pre_tool_use_memory_size import load_claude_md_thresholds

    cf = config_file()
    try:
        cfg = load_config(cf)
        result = inspect_context_budget(
            cfg, profile or cfg.profiles.default, cwd or Path.cwd(), load_claude_md_thresholds(cf)
        )
    except (ConfigError, UnknownProfileError, AgentNotFoundError, OSError) as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1) from exc
    if as_json:
        click.echo(json.dumps(result, indent=2))
        return
    click.echo(f"Profile: {result['profile']} ({result['agent']})  cwd: {result['cwd']}")
    for row in result["sources"]:
        click.echo(f"{row['kind']}: {row['path']}  {row['lines']} lines  {row['bytes']} bytes")
    limits = result["limits"]
    click.echo(
        f"Selected readable source files: {result['total_lines']} lines / {result['total_bytes']} "
        f"bytes ({result['total_status']}; per-file configured limits: "
        f"{limits['lines']} lines / {limits['bytes']} bytes)"
    )
    for key in (
        "missing",
        "unreadable",
        "shadowed",
        "alternatives",
        "aliases",
        "truncated",
        "unknown",
    ):
        for value in result[key]:
            click.echo(f"{key}: {value}")
    click.echo("Model tokens: unknown; byte totals are not token measurements.")


@memory.command("legacy-check")
def legacy_check() -> None:
    """Report per-project memory still sitting outside the knowledge store.

    Memory now lives in the store, keyed by project identity. Anything left in
    a profile's `projects/` tree is read by nothing — harmless when the store
    already holds a copy, a quietly lost document when it does not.

    This replaced `cross-profile-check`, which compared profiles for a
    divergence that cannot exist: the knowledge root is global, so two profiles
    have no way to hold different copies of one project's memory.
    """
    from lazy_harness.core.memory_migration import classify_legacy_memory
    from lazy_harness.core.profiles import list_profiles
    from lazy_harness.hooks.builtins._shared import knowledge_root_for

    cf = config_file()
    if not cf.is_file():
        click.echo(f"No config at {cf} — nothing to check.")
        return
    try:
        cfg = load_config(cf)
    except ConfigError as exc:
        click.echo(f"Config invalid: {exc}", err=True)
        raise SystemExit(1) from exc

    from lazy_harness.agents.registry import agent_for_profile

    profile_dirs = [
        (p.config_dir, agent_for_profile(cfg, p.name)) for p in list_profiles(cfg) if p.exists
    ]
    statuses = classify_legacy_memory(profile_dirs, knowledge_root=knowledge_root_for(cfg))
    if not statuses:
        click.echo("No legacy memory directories.")
        return

    by_status: dict[str, list] = {}
    for s in statuses:
        by_status.setdefault(s.status, []).append(s)

    # Orphaned and diverged first: they are the ones that cost something to
    # leave alone, or to act on. A status missing from this tuple prints
    # nothing at all, so it must list every status the classifier can return.
    for status in ("orphaned", "diverged", "unkeyable", "superseded"):
        found = by_status.get(status, [])
        if not found:
            continue
        click.echo(f"{len(found)} {status}")
        for s in found:
            name = s.checkout.name if s.checkout else s.source.parent.name
            tail = f" — {s.detail}" if s.detail else ""
            click.echo(f"  · {name}{tail}")
        click.echo("")

    if by_status.get("orphaned"):
        click.echo("Orphaned memory is read by nothing. Move it: lh memory migrate")
    if by_status.get("diverged"):
        click.echo(
            "Diverged memory is NOT safe to delete: the store holds a copy, but not "
            "all of it. Diff the named files before removing anything."
        )


def _read_jsonl_tail(path: Path, last: int) -> list[str]:
    if not path.is_file():
        return []
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    return [line for line in lines[-last:] if line.strip()]


def _build_consolidate_prompt(decisions: list[str], failures: list[str]) -> str:
    sections: list[str] = [
        "You are reviewing append-only episodic logs from a coding agent's session.",
        "Identify recurring patterns and propose additions to the project's curated",
        "MEMORY.md (max 200 lines, distilled rules and conventions). Output only the",
        "additions as markdown bullets — no preamble. Each addition must include the",
        "source decisions/failures that motivate it. Skip anything that is already a",
        "one-off or session-specific.",
    ]
    if decisions:
        sections.append("\n## decisions.jsonl entries")
        sections.extend(decisions)
    if failures:
        sections.append("\n## failures.jsonl entries")
        sections.extend(failures)
    return "\n".join(sections)


@memory.command("consolidate")
@click.option(
    "--memory-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Memory directory to read from. Defaults to <cwd>/memory.",
)
@click.option(
    "--last",
    type=int,
    default=50,
    show_default=True,
    help="Tail this many entries from each JSONL.",
)
@click.option(
    "--model",
    default=None,
    help="Headless model for the proposal. Defaults to the model of the distill role.",
)
@click.option(
    "--timeout",
    type=int,
    default=120,
    show_default=True,
    help="LLM invocation timeout in seconds.",
)
def consolidate(memory_dir: Path | None, last: int, model: str | None, timeout: int) -> None:
    """Propose MEMORY.md additions from recent decisions/failures (read-only)."""
    target = memory_dir or (Path.cwd() / "memory")
    decisions = _read_jsonl_tail(target / "decisions.jsonl", last)
    failures = _read_jsonl_tail(target / "failures.jsonl", last)
    if not decisions and not failures:
        click.echo(
            f"No entries in decisions.jsonl/failures.jsonl — nothing to consolidate at {target}."
        )
        return

    prompt = _build_consolidate_prompt(decisions, failures)
    cfg = _load_config_for_consolidate()
    result = run_inference(prompt, role="distill", cfg=cfg, timeout=timeout, model=model)
    if not result.success:
        error = result.error.message if result.error else "unknown error"
        click.echo(f"The LLM backend failed ({error}). Try again or increase --timeout.")
        return
    click.echo(result.output)
    click.echo(
        "\n# Above is a proposal — review before pasting into MEMORY.md.\n"
        "# Use LH_MEMORY_SIZE_BYPASS=1 if your edit transiently exceeds 200 lines."
    )


# --- claude-md proposals lifecycle (Phase 3c) ---


def _atomic_write(path: Path, content: str) -> None:
    """Atomic write via tempfile + os.replace.

    A separate copy from `knowledge.compound_loop._atomic_write`, not a mirror
    of it: this one uses a fixed temp name and takes no lock, so it is not
    safe against a concurrent writer to the same path (specs/backlog.md
    §Open).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with open(tmp, "w") as f:
        f.write(content)
    os.replace(tmp, path)


def _durable_write(path: Path, content: str) -> None:
    """Flush a ledger replacement before the next step of a two-file transition."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            try:
                os.fsync(directory_fd)
            except OSError as exc:
                if exc.errno not in {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP}:
                    raise
        finally:
            os.close(directory_fd)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _append_block(path: Path, header_comment: str, block: str) -> None:
    append_block(path, header_comment, block, write=_atomic_write)


def _agent_for_active_profile() -> tuple[Config | None, AgentAdapter, Path]:
    """The config, the agent this invocation's profile runs, and its runtime dir.

    `lh memory` reads directories the hooks write, and the hooks name them with
    `agent_dir_for(cfg, event.profile)`. Resolving the adapter from
    `[agent].type` here made the reader and the writer disagree the moment a
    profile declared its own agent: the CLI reported no pending proposals from
    the default agent's directory while `session-end` had been writing them
    under the profile's, which is exactly the drift `_project_memory_dir`'s
    docstring already warns about one level up.

    An unresolved profile is "nobody said" and keeps the global answer, the same
    contract `agent_runtime_dir` applies to an absent `profile_config_dir`.
    """
    from lazy_harness.agents.registry import get_agent
    from lazy_harness.core.paths import agent_runtime_dir
    from lazy_harness.hooks.builtins._shared import agent_dir_for
    from lazy_harness.hooks.runner import resolve_profile

    cfg = None
    cf = config_file()
    if cf.is_file():
        try:
            cfg = load_config(cf)
        except ConfigError:
            cfg = None

    profile = resolve_profile(None)
    if profile:
        agent, agent_dir = agent_dir_for(cfg, profile)
        return cfg, agent, agent_dir

    agent = get_agent(cfg.agent.type if cfg is not None else "claude-code")
    return cfg, agent, agent_runtime_dir(agent)


def _project_memory_dir() -> Path:
    """Where this project's distilled memory lives.

    The same resolver the hooks use. Answering this question twice is how one
    side ends up reading a directory the other stopped writing to: the hooks
    moved `MEMORY.md` into the knowledge store, and a CLI still resolving the
    legacy path reports no pending proposals rather than failing.
    """
    from lazy_harness.agents.session_paths import session_subdir
    from lazy_harness.hooks.builtins._shared import knowledge_root_for
    from lazy_harness.hooks.builtins._shared import memory_dir as shared_memory_dir

    cfg, agent, agent_dir = _agent_for_active_profile()
    return shared_memory_dir(
        None,
        agent_dir=agent_dir,
        sessions_subdir=session_subdir(agent, "sessions"),
        cwd=Path.cwd(),
        knowledge_root=knowledge_root_for(cfg),
    )


def _legacy_memory_dir() -> Path | None:
    """The pre-store location: memory inside the agent's own project directory.

    Resolved through the same helper the store path falls back to, so the two
    answers cannot drift apart.
    """
    from lazy_harness.agents.session_paths import session_subdir
    from lazy_harness.hooks.builtins._shared import resolve_memory_dir

    _cfg, agent, agent_dir = _agent_for_active_profile()
    resolved = resolve_memory_dir(
        None,
        agent_dir=agent_dir,
        sessions_subdir=session_subdir(agent, "sessions"),
        cwd=Path.cwd(),
    )
    return resolved / "memory" if resolved is not None else None


def _load_pending(memory_dir: Path | None) -> tuple[Path, str, list[PendingProposal]]:
    target = memory_dir or _project_memory_dir()
    pending_file = target / "claude-md.proposal.md"
    text = pending_file.read_text() if pending_file.is_file() else ""
    return pending_file, text, parse_proposals(text)


_HELD_FILE = "proposals-held.jsonl"
_HELD_DISPOSITIONS = "proposals-held-requeued.jsonl"
_HELD_MARKER = re.compile(r"<!-- held-requeue: ([0-9]+:[0-9a-f]{16}) -->")


def _single_line(value: str) -> bool:
    return value.splitlines() == [value]


def _held_rows(memory_dir: Path) -> list[tuple[int, str, dict[str, str] | None]]:
    path = memory_dir / _HELD_FILE
    if not path.is_file():
        return []
    rows = []
    for index, line in enumerate(path.read_text().splitlines(), 1):
        identity = f"{index}:{hashlib.sha256(line.encode()).hexdigest()[:16]}"
        try:
            raw = json.loads(line)
        except ValueError:
            raw = None
        valid = (
            isinstance(raw, dict)
            and isinstance(raw.get("ts"), str)
            and _single_line(raw["ts"])
            and isinstance(raw.get("rule"), str)
            and bool(raw["rule"].strip())
            and _single_line(raw["rule"])
            and isinstance(raw.get("rationale", ""), str)
            and (not raw.get("rationale") or _single_line(raw["rationale"]))
        )
        rows.append((index, identity, raw if valid else None))
    return rows


def _held_dispositions(memory_dir: Path) -> dict[str, dict[str, str]]:
    path = memory_dir / _HELD_DISPOSITIONS
    if not path.is_file():
        return {}
    result = {}
    for line in path.read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise click.ClickException(f"Malformed held disposition at {path}.") from exc
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or not re.fullmatch(r"[1-9][0-9]*:[0-9a-f]{16}", row["id"])
        ):
            raise click.ClickException(f"Malformed held disposition 'id' at {path}.")
        if not isinstance(row.get("rule"), str):
            raise click.ClickException(f"Malformed held disposition 'rule' at {path}.")
        result[row["id"]] = row
    return result


def outstanding_held_rows(memory_dir: Path) -> list[tuple[int, str, dict[str, str] | None]]:
    """Held lines not yet requeued, malformed ones included: what `held list` reports."""
    dispositions = _held_dispositions(memory_dir)
    return [r for r in _held_rows(memory_dir) if r[1] not in dispositions]


def _record_held_disposition(memory_dir: Path, identity: str, rule: str) -> None:
    path = memory_dir / _HELD_DISPOSITIONS
    existing = path.read_text() if path.is_file() else ""
    row = json.dumps({"id": identity, "rule": rule}, ensure_ascii=False)
    _durable_write(path, existing + row + "\n")


def _reconcile_held(memory_dir: Path, pending_text: str) -> dict[str, dict[str, str]]:
    dispositions = _held_dispositions(memory_dir)
    markers = set(_HELD_MARKER.findall(pending_text))
    if not markers:
        return dispositions
    rows = {identity: row for _, identity, row in _held_rows(memory_dir)}
    for identity in sorted(markers - dispositions.keys()):
        row = rows.get(identity)
        if row is None:
            raise click.ClickException(f"Held source for pending marker {identity} is missing.")
        _record_held_disposition(memory_dir, identity, row["rule"])
        dispositions[identity] = {"id": identity, "rule": row["rule"]}
    return dispositions


def _get_proposal_or_fail(proposals: list[PendingProposal], index: int) -> PendingProposal:
    if index < 1 or index > len(proposals):
        raise click.ClickException(
            f"No proposal #{index} — {len(proposals)} pending. Run `lh memory proposals list`."
        )
    return proposals[index - 1]


_MEMORY_DIR_OPTION = click.option(
    "--memory-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Project memory directory. Defaults to this project's directory in the "
    "knowledge store, falling back to the agent runtime dir when there is no "
    "usable store.",
)


def _read_text(path: Path) -> str:
    return path.read_text() if path.is_file() else ""


def _count_rules(path: Path) -> int:
    """Rules, not timestamped blocks.

    One block can carry several rules, and `proposals list` numbers rules — so
    counting blocks here would disagree with the command that drains the queue.
    """
    return sum(1 for line in _read_text(path).splitlines() if line.startswith(_RULE_PREFIX))


def _jsonl_summary(path: Path) -> tuple[int | None, str]:
    """Record count and the most recent date, or (None, "") when absent.

    Rows spell the timestamp two ways — `ts` on everything the compound loop
    writes today, `timestamp` on rows predating the rename — so a reader
    honouring one key silently reports the wrong last-written date. A line that
    does not parse still counts as a record: it was appended, and dropping it
    would report a smaller file than exists.
    """
    if not path.is_file():
        return None, ""
    count = 0
    latest = ""
    for line in path.read_text(errors="replace").splitlines():
        if not line.strip():
            continue
        count += 1
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        stamp = row.get("ts") or row.get("timestamp") or ""
        if isinstance(stamp, str) and stamp[:10] > latest:
            latest = stamp[:10]
    return count, latest


def _memory_documents(target: Path) -> list[Path]:
    """The curated memories, without the index or the proposal ledgers.

    `MEMORY.md` is the index and `claude-md.accepted/rejected/proposal.md` are
    the compound loop's ledgers. Counting every `.md` reports the bookkeeping
    as if it were memory.
    """
    if not target.is_dir():
        return []
    return sorted(
        p
        for p in target.glob("*.md")
        if p.name != "MEMORY.md" and not p.name.startswith("claude-md.")
    )


def _human_bytes(n: int) -> str:
    """Bytes at the scale a curated memory file actually reaches."""
    if n < 1000:
        return f"{n} B"
    return f"{n / 1000:.1f} KB"


@memory.command("status")
@_MEMORY_DIR_OPTION
def status(memory_dir: Path | None) -> None:
    """Report where this project's memory lives and what is in it."""
    target = memory_dir or _project_memory_dir()
    if memory_dir is None:
        from lazy_harness.core.project_identity import LOCAL_PREFIX, project_key

        key = project_key(Path.cwd())
        reason = (
            " — no git remote, so memory stays out of the shared store"
            if key.startswith(f"{LOCAL_PREFIX}/")
            else ""
        )
        click.echo(f"{'Project':<8} {key}{reason}")
    click.echo(f"{'Store':<8} {target}")
    click.echo("")

    index = target / "MEMORY.md"
    if index.is_file():
        text = index.read_text()
        click.echo(
            f"  MEMORY.md        {len(text.splitlines())} lines · "
            f"{_human_bytes(len(text.encode()))}"
        )
    else:
        click.echo("  MEMORY.md        absent")

    docs = _memory_documents(target)
    total = sum(d.stat().st_size for d in docs)
    click.echo(f"  memories         {len(docs)} files · {_human_bytes(total)}")

    for name in ("decisions", "failures", "grades", "coherence-drift"):
        count, last = _jsonl_summary(target / f"{name}.jsonl")
        if count is None:
            continue
        tail = f" · last {last}" if last else ""
        click.echo(f"  {name + '.jsonl':<16} {count} records{tail}")

    pending = len(parse_proposals(_read_text(target / "claude-md.proposal.md")))
    rejected = _count_rules(target / "claude-md.rejected.md")
    accepted = _count_rules(target / "claude-md.accepted.md")
    click.echo(f"  proposals        {pending} pending · {rejected} rejected · {accepted} accepted")

    if memory_dir is not None:
        return
    legacy = _legacy_memory_dir()
    if legacy is None or legacy == target or not any(legacy.glob("*")):
        return
    index = legacy / "MEMORY.md"
    lines = len(index.read_text().splitlines()) if index.is_file() else 0
    click.echo("")
    click.echo(f"Also present, outside the store: {legacy}")
    click.echo(
        f"  MEMORY.md {lines} lines · {len(_memory_documents(legacy))} memories — "
        "classify it: lh memory legacy-check"
    )


@memory.group("proposals")
def proposals() -> None:
    """Review compound-loop claude-md proposals, including held entries."""


@proposals.group("held", invoke_without_command=True)
@click.pass_context
@_MEMORY_DIR_OPTION
def proposals_held(ctx: click.Context, memory_dir: Path | None) -> None:
    """List held entries or explicitly requeue one."""
    ctx.obj = memory_dir
    if ctx.invoked_subcommand is None:
        _list_held(memory_dir or _project_memory_dir(), as_json=False)


def _held_target(memory_dir: Path | None) -> Path:
    """Resolve the held queue from the subcommand's or the group's --memory-dir."""
    parent = click.get_current_context().parent
    group_dir = parent.obj if parent else None
    if memory_dir and group_dir and memory_dir.resolve() != group_dir.resolve():
        raise click.UsageError(
            f"--memory-dir given twice with different values: {group_dir} and {memory_dir}."
        )
    return memory_dir or group_dir or _project_memory_dir()


def _list_held(memory_dir: Path, *, as_json: bool) -> None:
    rows = outstanding_held_rows(memory_dir)
    listed = [
        {
            "index": index,
            "id": identity,
            "timestamp": row["ts"],
            "rule": row["rule"],
            "rationale": row.get("rationale", ""),
        }
        for index, identity, row in rows
        if row is not None
    ]
    malformed_lines = [index for index, _, row in rows if row is None]
    if as_json:
        click.echo(
            json.dumps(
                {"proposals": listed, "malformed_lines": malformed_lines},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if not listed and not any(row is None for _, _, row in rows):
        click.echo(f"No held claude-md proposals at {memory_dir / _HELD_FILE}.")
    for item in listed:
        click.echo(f"  {item['index']:>3}  {item['timestamp'][:10]}  {item['rule']}")
    for index, _, row in rows:
        if row is None:
            click.echo(f"malformed line {index} in {memory_dir / _HELD_FILE}")


@proposals_held.command("list")
@click.option("--json", "as_json", is_flag=True)
@_MEMORY_DIR_OPTION
def proposals_held_list(as_json: bool, memory_dir: Path | None) -> None:
    """List held entries without changing either queue."""
    _list_held(_held_target(memory_dir), as_json=as_json)


@proposals_held.command("requeue")
@click.argument("index", type=int)
@click.option("--max-pending", type=click.IntRange(min=1), default=None)
@_MEMORY_DIR_OPTION
def proposals_held_requeue(index: int, max_pending: int | None, memory_dir: Path | None) -> None:
    """Move one selected held line into the pending review queue."""
    target = _held_target(memory_dir)
    cap = max_pending or _load_config_for_consolidate().compound_loop.max_pending_proposals
    with memory_dir_lock(target):
        rows = _held_rows(target)
        if index < 1 or index > len(rows):
            raise click.ClickException(f"No held line {index} — {len(rows)} lines.")
        _, identity, row = rows[index - 1]
        if row is None:
            raise click.ClickException(f"Held line {index} is malformed.")
        pending_file, text, pending = _load_pending(target)
        dispositions = _reconcile_held(target, text)
        if identity in dispositions:
            click.echo(f"Held line {index} was already requeued.")
            return
        if row["rule"].strip() in {p.rule.strip() for p in pending} | {
            disposition["rule"].strip() for disposition in dispositions.values()
        }:
            _record_held_disposition(target, identity, row["rule"].strip())
            click.echo(f"Held line {index} duplicates a reviewed rule.")
            return
        if len(pending) >= cap:
            raise click.ClickException(f"Queue full: {len(pending)} pending >= cap {cap}.")
        block = f"## {row['ts']}\n\n<!-- held-requeue: {identity} -->\n"
        block += f"{_RULE_PREFIX} {row['rule']}\n"
        if row.get("rationale"):
            block += f"  {_RATIONALE_PREFIX} {row['rationale']}\n"
        header = (
            "<!-- claude-md proposals (append-only). "
            "Review and merge into CLAUDE.md or discard. -->\n\n"
        )
        _durable_write(pending_file, (text.rstrip("\n") + "\n\n" if text else header) + block)
        _record_held_disposition(target, identity, row["rule"])
    click.echo(f"Requeued held line {index}: {row['rule']}")


_EXPIRED_REQUEUED = "claude-md.expired-requeued.jsonl"


@proposals.group("expired", invoke_without_command=True)
@click.pass_context
@_MEMORY_DIR_OPTION
def proposals_expired(ctx: click.Context, memory_dir: Path | None) -> None:
    """List proposals the age limit moved out of the queue, or revive one."""
    ctx.obj = memory_dir
    if ctx.invoked_subcommand is None:
        _list_expired(memory_dir or _project_memory_dir())


def _expired_target(memory_dir: Path | None) -> Path:
    parent = click.get_current_context().parent
    group_dir = parent.obj if parent else None
    if memory_dir and group_dir and memory_dir.resolve() != group_dir.resolve():
        raise click.UsageError(
            f"--memory-dir given twice with different values: {group_dir} and {memory_dir}."
        )
    return memory_dir or group_dir or _project_memory_dir()


def _load_expired(memory_dir: Path) -> tuple[Path, str, list[PendingProposal]]:
    path = memory_dir / EXPIRED_PROPOSALS_FILE
    text = path.read_text() if path.is_file() else ""
    return path, text, parse_proposals(text)


def _list_expired(memory_dir: Path) -> None:
    _, _, expired = _load_expired(memory_dir)
    if not expired:
        click.echo(f"No expired claude-md proposals at {memory_dir / EXPIRED_PROPOSALS_FILE}.")
    for index, proposal in enumerate(expired, start=1):
        click.echo(f"  {index:>3}  {proposal.timestamp[:10]}  {proposal.rule}")


@proposals_expired.command("list")
@_MEMORY_DIR_OPTION
def proposals_expired_list(memory_dir: Path | None) -> None:
    """List expired proposals without changing either file."""
    _list_expired(_expired_target(memory_dir))


@proposals_expired.command("requeue")
@click.argument("index", type=int)
@click.option("--max-pending", type=click.IntRange(min=1), default=None)
@_MEMORY_DIR_OPTION
def proposals_expired_requeue(index: int, max_pending: int | None, memory_dir: Path | None) -> None:
    """Move one expired proposal back into the pending queue, dated now."""
    target = _expired_target(memory_dir)
    cap = max_pending or _load_config_for_consolidate().compound_loop.max_pending_proposals
    with memory_dir_lock(target):
        expired_file, expired_text, expired = _load_expired(target)
        if index < 1 or index > len(expired):
            raise click.ClickException(f"No expired proposal {index} — {len(expired)} listed.")
        proposal = expired[index - 1]
        pending_file, text, pending = _load_pending(target)
        if len(pending) >= cap:
            raise click.ClickException(f"Queue full: {len(pending)} pending >= cap {cap}.")
        # A fresh header: the original one is already past the age limit and the
        # next run would expire the rule again.
        now = datetime.now(UTC).astimezone().isoformat(timespec="seconds")
        revived = PendingProposal(now, proposal.rule, proposal.rationale, 0, 0, -1)
        block = _format_entry_block(revived, [])
        header = (
            "<!-- claude-md proposals (append-only). "
            "Review and merge into CLAUDE.md or discard. -->\n\n"
        )
        _durable_write(pending_file, (text.rstrip("\n") + "\n\n" if text else header) + block)
        _durable_write(expired_file, _remove_proposal(expired_text, expired, index - 1))
        log = target / _EXPIRED_REQUEUED
        entry = json.dumps({"ts": now, "rule": proposal.rule}, ensure_ascii=False) + "\n"
        _durable_write(log, (log.read_text() if log.is_file() else "") + entry)
    click.echo(f"Requeued expired proposal {index}: {proposal.rule}")


@proposals.command("list")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Emit the listing as JSON, indices included, for `proposals apply`.",
)
@_MEMORY_DIR_OPTION
def proposals_list(as_json: bool, memory_dir: Path | None) -> None:
    """List pending claude-md proposals."""
    pending_file, _, pending = _load_pending(memory_dir)
    if as_json:
        click.echo(
            json.dumps(
                [
                    {
                        "index": i,
                        "timestamp": p.timestamp,
                        "rule": p.rule,
                        "rationale": p.rationale,
                    }
                    for i, p in enumerate(pending, start=1)
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if not pending:
        click.echo(f"No pending claude-md proposals at {pending_file}.")
        return
    click.echo(f"Pending claude-md proposals ({pending_file}):")
    for i, p in enumerate(pending, start=1):
        excerpt = p.rule if len(p.rule) <= 72 else p.rule[:69] + "..."
        click.echo(f"  {i:>3}  {p.timestamp[:10] or '????-??-??'}  {excerpt}")
    click.echo(
        "\nAccept: lh memory proposals accept <N> — reject: "
        'lh memory proposals reject <N> --reason "..."\n'
        "Whole queue at once: lh memory proposals list --json, then "
        "lh memory proposals apply --verdicts <file>"
    )


_VERDICTS = ("accept", "reject")


def _parse_verdicts(raw: object, pending_count: int) -> list[tuple[int, str, str]]:
    """Validate the whole verdict document before a single write happens.

    Half-applying a hundred verdicts and then failing leaves a queue nobody can
    reconcile against the listing the verdicts were written from, so every
    check runs up front.
    """
    if not isinstance(raw, list):
        raise click.ClickException(
            "The verdicts document must be a JSON list of "
            '{"index": N, "verdict": "accept"|"reject", "reason": "..."} objects.'
        )
    seen: set[int] = set()
    parsed: list[tuple[int, str, str]] = []
    for i, item in enumerate(raw):
        where = f"entry {i + 1}"
        if not isinstance(item, dict):
            raise click.ClickException(f"{where}: expected an object, got {type(item).__name__}.")
        index = item.get("index")
        if not isinstance(index, int) or isinstance(index, bool):
            raise click.ClickException(f"{where}: 'index' must be an integer.")
        if index < 1 or index > pending_count:
            raise click.ClickException(
                f"{where}: no proposal #{index} — {pending_count} pending. "
                "Re-read the queue with `lh memory proposals list --json`."
            )
        if index in seen:
            raise click.ClickException(f"{where}: duplicate verdict for proposal #{index}.")
        seen.add(index)
        verdict = item.get("verdict")
        if verdict not in _VERDICTS:
            raise click.ClickException(
                f"{where}: unknown verdict {verdict!r} — expected 'accept' or 'reject'."
            )
        reason = item.get("reason") or ""
        if verdict == "reject" and not str(reason).strip():
            raise click.ClickException(
                f"{where}: a rejection needs a 'reason'. The reason is what the "
                "immunity registry teaches the grader; without it the rule comes back."
            )
        parsed.append((index, verdict, str(reason)))
    return parsed


@proposals.command("apply")
@click.option(
    "--verdicts",
    "verdicts_file",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="JSON list of {index, verdict, reason} against `proposals list --json`.",
)
@_MEMORY_DIR_OPTION
def proposals_apply(verdicts_file: Path, memory_dir: Path | None) -> None:
    """Accept or reject many proposals in one pass.

    Indices are resolved against the listing the verdicts were written from.
    `accept N`/`reject N` index into a file that shrinks under them, so a caller
    draining 1, 2, 3 in that order silently hits the wrong entries; this applies
    them back-to-front so that footgun is gone.
    """
    try:
        raw = json.loads(verdicts_file.read_text())
    except ValueError as exc:
        raise click.ClickException(f"{verdicts_file} is not valid JSON: {exc}") from exc

    target_dir = memory_dir or _project_memory_dir()
    with memory_dir_lock(target_dir):
        pending_file, text, pending = _load_pending(target_dir)
        _reconcile_held(target_dir, text)
        decisions = _parse_verdicts(raw, len(pending))
        if not decisions:
            click.echo("No verdicts — nothing to apply.")
            return

        today = date.today().isoformat()
        accepted_rules: list[str] = []
        n_accepted = n_rejected = 0
        # Descending: every removal shifts the positions after it.
        for index, verdict, reason in sorted(decisions, key=lambda d: -d[0]):
            target = pending[index - 1]
            if verdict == "accept":
                _append_block(
                    pending_file.with_name("claude-md.accepted.md"),
                    "<!-- accepted claude-md proposals (append-only). -->\n\n",
                    _format_entry_block(target, [f"accepted: {today}"]),
                )
                accepted_rules.append(target.rule)
                n_accepted += 1
            else:
                _append_block(
                    pending_file.with_name("claude-md.rejected.md"),
                    "<!-- rejected claude-md proposals (append-only immunity registry). -->\n\n",
                    _format_entry_block(target, [f"rejected: {today}", f"reason: {reason}"]),
                )
                n_rejected += 1
            text = _remove_proposal(text, pending, index - 1)
        _atomic_write(pending_file, text)
        remaining = len(parse_proposals(text))
    click.echo(f"{n_accepted} accepted · {n_rejected} rejected · {remaining} pending")
    if accepted_rules:
        click.echo("\nAccepted rules were NOT applied automatically — merge them yourself:")
        for rule in reversed(accepted_rules):
            click.echo(f"  · {rule}")


@proposals.command("accept")
@click.argument("index", type=int)
@_MEMORY_DIR_OPTION
def proposals_accept(index: int, memory_dir: Path | None) -> None:
    """Accept proposal N: archive it and print the rule for manual merge."""
    target_dir = memory_dir or _project_memory_dir()
    with memory_dir_lock(target_dir):
        pending_file, text, pending = _load_pending(target_dir)
        _reconcile_held(target_dir, text)
        target = _get_proposal_or_fail(pending, index)

        block = _format_entry_block(target, [f"accepted: {date.today().isoformat()}"])
        _append_block(
            pending_file.with_name("claude-md.accepted.md"),
            "<!-- accepted claude-md proposals (append-only). -->\n\n",
            block,
        )
        _atomic_write(pending_file, _remove_proposal(text, pending, index - 1))

    click.echo(f"Accepted proposal #{index}:\n")
    click.echo(f"  {target.rule}")
    if target.rationale:
        click.echo(f"  Rationale: {target.rationale}")
    click.echo(
        "\nThis was NOT applied automatically — "
        "add it to MEMORY.md or the project CLAUDE.md yourself."
    )


@proposals.command("reject")
@click.argument("index", type=int)
@click.option("--reason", required=True, help="Why this rule is rejected (immunity registry).")
@_MEMORY_DIR_OPTION
def proposals_reject(index: int, reason: str, memory_dir: Path | None) -> None:
    """Reject proposal N: move it to the rejected registry with a reason."""
    target_dir = memory_dir or _project_memory_dir()
    with memory_dir_lock(target_dir):
        pending_file, text, pending = _load_pending(target_dir)
        _reconcile_held(target_dir, text)
        target = _get_proposal_or_fail(pending, index)

        block = _format_entry_block(
            target,
            [f"rejected: {date.today().isoformat()}", f"reason: {reason}"],
        )
        _append_block(
            pending_file.with_name("claude-md.rejected.md"),
            "<!-- rejected claude-md proposals (append-only immunity registry). -->\n\n",
            block,
        )
        _atomic_write(pending_file, _remove_proposal(text, pending, index - 1))
    click.echo(f"Rejected proposal #{index}: {target.rule}")
    click.echo("Recorded in claude-md.rejected.md — the grader will be told not to re-propose it.")


# Never worth walking into: version control internals, this repo's own linked
# worktrees (each carries its own CLAUDE.md that would otherwise double-count
# the repo), and dependency trees that can be arbitrarily deep and are never a
# checkout in their own right.
_NOISE_DIR_NAMES = frozenset({".git", ".worktrees", "node_modules", ".venv", "graphify-out"})

# A ceiling, not the discovery rule: real layouts are pruned by hitting a repo
# root or a noise directory long before this. It only stops a pathological
# tree (or a symlink cycle) from recursing forever.
_MAX_ROOT_SCAN_DEPTH = 6


# A repository contract is CLAUDE.md or, since ADR-060, AGENTS.md; a repo
# mid-migration can carry both, and both load.
_CONTRACT_NAMES = ("CLAUDE.md", "AGENTS.md")


def _find_contracts(root: Path, *, max_depth: int = _MAX_ROOT_SCAN_DEPTH) -> list[Path]:
    """Every contract (`CLAUDE.md`, `AGENTS.md`) reachable under `root`.

    Discovered by walking down to wherever a repository actually is rather than
    assuming a fixed depth.

    `~/repos/lazy` keeps checkouts one level down; `~/repos/flex` groups them
    under `apps/`, `infra/`, `mngt/`, `spikes/`, `others/` — a fixed-depth scan
    silently dropped every project in the second shape, including four of the
    most expensive repos of a month. Recursion stops at a repository's own
    root (its contract, if any, is the whole contract — nothing inside it,
    submodule or linked worktree, needs walking) and at `_NOISE_DIR_NAMES`.
    """
    found: list[Path] = []

    def walk(directory: Path, depth: int) -> None:
        if depth > max_depth:
            return
        for name in _CONTRACT_NAMES:
            contract = directory / name
            if contract.is_file():
                found.append(contract)
        if (directory / ".git").exists():
            # A repository root: everything under it belongs to this one
            # project, worktrees and submodules included.
            return
        try:
            children = sorted(p for p in directory.iterdir() if p.is_dir())
        except OSError:
            return
        for child in children:
            if child.name in _NOISE_DIR_NAMES:
                continue
            walk(child, depth + 1)

    walk(root, 0)
    return found


def _project_contracts(cfg: Config) -> list[tuple[str, Path]]:
    """`(label, path)` for every reachable contract under a configured root.

    Walks the profile `roots` used for cwd-based profile routing — `roots`
    names the directory that holds checkouts, at whatever depth they sit.
    `core.project_identity.project_key` is the resolver this command uses
    deliberately (see `tests/unit/hooks/builtins/test_shared.py` for the
    integration test asserting it agrees with the other resolver on where a
    worktree's root is) — purely to label the row, never to filter it.
    Whether a project already has memory in the knowledge store is a separate
    question from whether its CLAUDE.md is oversized: a repo nobody has
    instrumented yet is exactly the kind most likely to carry an unpruned
    contract, so a missing store entry (or a missing git remote, which falls
    back to a `local/<name>` key) must not exclude it.
    """
    from lazy_harness.core.paths import expand_path
    from lazy_harness.core.project_identity import project_key

    found: list[tuple[str, Path]] = []
    seen_paths: set[Path] = set()
    for entry in cfg.profiles.items.values():
        for root in entry.roots:
            root_path = expand_path(root)
            if not root_path.is_dir():
                continue
            for contract in _find_contracts(root_path):
                # Keyed on the file: roots of two profiles can overlap, and a
                # repo mid-migration carries two contracts that both load.
                if contract in seen_paths:
                    continue
                seen_paths.add(contract)
                found.append((f"project:{project_key(contract.parent)}", contract))
    return _prefer_cwd_worktree(found)


def _prefer_cwd_worktree(found: list[tuple[str, Path]]) -> list[tuple[str, Path]]:
    """Swap the main checkout's contracts for the cwd worktree's own.

    The scan stops at a repository's root, so a linked worktree is never
    walked and its (possibly different) contract would go unmeasured. When
    `lh` runs from inside one, the file in front of the user is the
    worktree's, so it replaces the main checkout's rows. A working-tree file
    is being measured here, not a project key: `main_repo_root` stays the
    identity resolver, `.git` marks the checkout.
    """
    from lazy_harness.core.project_identity import main_repo_root

    cwd = Path.cwd().resolve()
    main = main_repo_root(cwd)
    if main is None:
        return found
    checkout = next((d for d in (cwd, *cwd.parents) if (d / ".git").exists()), None)
    if checkout is None or checkout == main.resolve():
        return found
    main_rows = [(label, path) for label, path in found if path.parent.resolve() == main.resolve()]
    if not main_rows:
        return found
    own = [(label, checkout / path.name) for label, path in main_rows]
    own = [(label, path) for label, path in own if path.is_file()]
    return [row for row in found if row not in main_rows] + own


@memory.command("rightsize")
def rightsize() -> None:
    """List every contract the harness can reach and which ceiling it breaches.

    Read-only (ADR-030, Track 1b of the September 2026 harness improvements
    design). Covers profile contracts — each system doc the profile's agent
    loads (`CLAUDE.md` or `AGENTS.md`) — and the `CLAUDE.md`/`AGENTS.md` of
    every project reachable under a configured `[profiles.*].roots` entry,
    whether or not it has memory in the knowledge store yet. Thresholds are the same ones
    `pre_tool_use_memory_size` warns against, read from the same
    `[hooks.pre_tool_use]` config so the two cannot silently disagree.
    """
    from lazy_harness.agents.registry import agent_for_profile
    from lazy_harness.core.profiles import list_profiles
    from lazy_harness.hooks.builtins.pre_tool_use_memory_size import load_claude_md_thresholds

    cf = config_file()
    try:
        cfg = load_config(cf) if cf.is_file() else Config()
    except ConfigError as exc:
        click.echo(f"Config invalid: {exc}", err=True)
        raise SystemExit(1) from exc

    max_lines, max_bytes = load_claude_md_thresholds(cf)

    entries: list[tuple[str, Path]] = []
    for profile in list_profiles(cfg):
        if not profile.exists:
            continue
        for doc in agent_for_profile(cfg, profile.name).system_docs():
            system_doc = profile.config_dir / doc
            if system_doc.is_file():
                entries.append((f"profile:{profile.name}", system_doc))

    entries.extend(_project_contracts(cfg))

    if not entries:
        click.echo("No CLAUDE.md or AGENTS.md files found.")
        return

    breach_count = 0
    for label, path in entries:
        text = path.read_text(errors="replace")
        lines = len(text.splitlines())
        size = len(text.encode("utf-8"))
        breaches: list[str] = []
        if lines > max_lines:
            breaches.append(f"{lines} lines > {max_lines}")
        if size > max_bytes:
            breaches.append(f"{size} bytes > {max_bytes}")
        if breaches:
            breach_count += 1
        breach_text = "; ".join(breaches) if breaches else "-"
        click.echo(f"{label:<40} {lines:>6} lines  {size:>8} bytes  {breach_text}")

    click.echo("")
    click.echo(
        f"{breach_count}/{len(entries)} over threshold ({max_lines} lines / {max_bytes} bytes)"
    )


@memory.command("migrate")
@click.option("--apply", "do_apply", is_flag=True, help="Move the files. Off by default.")
def memory_migrate(do_apply: bool) -> None:
    """Move project memory to its identity-keyed home in the knowledge store.

    Dry by default: this moves documents a person curated over months, and the
    plan is worth reading before any of it moves.

    Nothing is merged. A target that already holds files is reported as a
    conflict and left alone — two machines that each wrote a MEMORY.md have two
    curated documents, and choosing one silently loses the other.
    """
    from lazy_harness.core.memory_migration import apply_migration, plan_migration
    from lazy_harness.core.profiles import list_profiles
    from lazy_harness.hooks.builtins._shared import knowledge_root_for

    cf = config_file()
    try:
        cfg = load_config(cf)
    except ConfigError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)

    root = knowledge_root_for(cfg)
    if root is None:
        click.echo("No knowledge store; nothing to migrate into.", err=True)
        raise SystemExit(1)

    from lazy_harness.agents.registry import agent_for_profile

    profile_dirs = [
        (p.config_dir, agent_for_profile(cfg, p.name)) for p in list_profiles(cfg) if p.exists
    ]
    moves = plan_migration(profile_dirs, knowledge_root=root)
    movable = [m for m in moves if m.target is not None]

    click.echo(f"{len(moves)} legacy memory directories")
    click.echo(f"{len(movable)} would move into {root}")
    click.echo("")

    reasons: dict[str, int] = {}
    for m in moves:
        if m.target is None:
            reasons[m.reason] = reasons.get(m.reason, 0) + 1
    for reason, count in sorted(reasons.items(), key=lambda kv: -kv[1]):
        click.echo(f"  {count:4} left alone: {reason}")
    if reasons:
        click.echo("")

    for m in movable:
        click.echo(f"  {m.source.parent.name}")
        click.echo(f"    -> {m.target.relative_to(root)}")

    if not do_apply:
        click.echo("")
        click.echo("Dry run. Re-run with --apply to move them.")
        return

    result = apply_migration(movable)
    click.echo("")
    click.echo(f"Moved {result.moved}.")
    for m in result.conflicts:
        click.echo(f"  conflict: {m.target} already holds files; left {m.source} in place")
    for m, err in result.failures:
        click.echo(f"  failed: {m.source}: {err}")


# --- decay + reconcile (ADR-040) ---


def _default_learnings_dir() -> Path | None:
    """The knowledge store's global `learnings/` tree, or None with no store.

    Unlike `decisions.jsonl`, learnings are not per-project: `directory.py`
    puts every learning under one `learnings/` root regardless of `origin`,
    so there is nothing to scope by `--memory-dir` here the way `consolidate`
    scopes by project.
    """
    from lazy_harness.hooks.builtins._shared import knowledge_root_for
    from lazy_harness.knowledge.directory import learnings_dir as store_learnings_dir
    from lazy_harness.knowledge.marker import MarkerError

    cfg = _load_config_for_consolidate()
    root = knowledge_root_for(cfg)
    if root is None:
        return None
    try:
        return store_learnings_dir(root)
    except MarkerError:
        return None


@memory.command("decay")
@click.option(
    "--learnings-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Learnings directory to scan. Defaults to the knowledge store's learnings/ tree.",
)
@click.option(
    "--horizon-days",
    type=int,
    default=90,
    show_default=True,
    help="Mark active learnings last stated at least this many days ago.",
)
@click.option("--apply", "do_apply", is_flag=True, help="Write status: superseded. Off by default.")
def decay(learnings_dir: Path | None, horizon_days: int, do_apply: bool) -> None:
    """Mark learnings with no reference in --horizon-days as superseded.

    Nothing in the harness logs when a learning is retrieved, so
    age since `origin_session`, or since the newest `## Also seen` line when
    that is later, is the deterministic proxy for "unreferenced": a learning
    still `active` after `--horizon-days` is a candidate. Never deletes — a
    learning already marked anything but `active` is skipped on every later
    run, so decay is safe to repeat.
    Propose-only by default; pass --apply to write.
    """
    target = learnings_dir if learnings_dir is not None else _default_learnings_dir()
    if target is None:
        click.echo("No knowledge store configured; nothing to scan.", err=True)
        raise SystemExit(1)

    today = date.today()
    candidates = find_decay_candidates(target, horizon_days=horizon_days, today=today)
    if not candidates:
        click.echo(f"No active learnings older than {horizon_days} days at {target}.")
        return

    click.echo(f"{len(candidates)} learnings with no reference in {horizon_days}+ days:")
    for c in candidates:
        try:
            rel = c.path.relative_to(target)
        except ValueError:
            rel = c.path
        seen = f", last seen {c.last_seen}" if c.last_seen != c.origin_session else ""
        click.echo(f"  {rel}  (origin_session {c.origin_session}{seen}, {c.age_days}d) — {c.title}")

    if not do_apply:
        click.echo("")
        click.echo("Dry run. Re-run with --apply to mark them status: superseded (never deletes).")
        return

    reason = f"no reference within {horizon_days} days"
    written = apply_decay(candidates, reason=reason, today=today)
    click.echo("")
    click.echo(f"Marked {len(written)} learnings status: superseded.")


def _all_project_memory_dirs() -> list[Path]:
    from lazy_harness.core.memory_store import store_memory_dirs
    from lazy_harness.hooks.builtins._shared import knowledge_root_for

    cfg = _load_config_for_consolidate()
    root = knowledge_root_for(cfg)
    return store_memory_dirs(root)


def _build_reconcile_prompt(entries: list[str]) -> str:
    sections = [
        "You are reviewing one project's distilled decisions.jsonl, an",
        "append-only log of engineering decisions made over time. Find pairs",
        "of entries whose summaries contradict each other — e.g. one adopts X",
        "and a later one adopts something incompatible with X for the same",
        "problem. Do not decide which one is current and do not rewrite",
        "either entry. Quote both summaries verbatim for every contradicting",
        "pair you find. If there are none, output exactly the line",
        "'No contradictions found.' and nothing else.",
        "\n## decisions.jsonl entries",
    ]
    sections.extend(entries)
    return "\n".join(sections)


@memory.command("reconcile")
@click.option(
    "--memory-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Single project's memory dir. Defaults to every project in the knowledge store.",
)
@click.option(
    "--last",
    type=int,
    default=50,
    show_default=True,
    help="Tail this many decisions.jsonl entries per project for --check-contradictions.",
)
@click.option(
    "--check-contradictions",
    is_flag=True,
    help="Also run the LLM contradiction pass (detection 2). Off by default.",
)
@click.option(
    "--model",
    default=None,
    help="Headless model for --check-contradictions. Defaults to the model of the distill role.",
)
@click.option(
    "--timeout",
    type=int,
    default=120,
    show_default=True,
    help="LLM invocation timeout in seconds, for --check-contradictions.",
)
def reconcile(
    memory_dir: Path | None,
    last: int,
    check_contradictions: bool,
    model: str | None,
    timeout: int,
) -> None:
    """Report decisions.jsonl schema drift and, optionally, contradictions.

    Read-only: reconcile never writes and never has an --apply. Detection 1
    (schema drift — lines that do not share the current field set) is
    deterministic and always runs. Detection 2 (contradicting decisions) is
    a judgement call an LLM makes and a human resolves; reconcile never picks
    a winner, so it only runs when --check-contradictions is passed.
    """
    targets = [memory_dir] if memory_dir is not None else _all_project_memory_dirs()
    if not targets:
        click.echo("No project memory found in the knowledge store.")
        return

    any_drift = False
    for target in targets:
        report = detect_schema_drift(target / "decisions.jsonl")
        if report is None or not report.has_drift:
            continue
        any_drift = True
        drifted = sum(g.count for g in report.minority_groups)
        click.echo(f"{target}")
        click.echo(
            f"  {report.total_lines} lines · current schema "
            f"({report.total_lines - drifted} lines): {', '.join(report.majority_fields)}"
        )
        for g in report.minority_groups:
            plural = "" if g.count == 1 else "s"
            click.echo(
                f"  {g.count} line{plural} on a different schema "
                f"(e.g. line {g.example_line_numbers[0]}): {', '.join(g.fields)}"
            )
        click.echo("")
    if not any_drift:
        click.echo("No schema drift found.")

    if not check_contradictions:
        return

    click.echo("")
    click.echo("Checking for contradicting decisions (LLM, read-only)...")
    cfg = _load_config_for_consolidate()
    for target in targets:
        entries = _read_jsonl_tail(target / "decisions.jsonl", last)
        if not entries:
            continue
        prompt = _build_reconcile_prompt(entries)
        result = run_inference(prompt, role="distill", cfg=cfg, timeout=timeout, model=model)
        if not result.success:
            error = result.error.message if result.error else "unknown error"
            click.echo(f"{target}: LLM backend failed ({error})")
            continue
        output = result.output.strip()
        if not output or output.lower().startswith("no contradictions"):
            continue
        click.echo(f"\n{target}")
        click.echo(output)
