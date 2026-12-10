"""Shared helpers for builtin hooks.

Behavior-preserving extraction of the `_log` and `_find_latest_session`
helpers that were copy-pasted across the builtin hooks. Hooks bind
`_log = make_log("<hook-name>")` at module level so call sites stay
identical to the historical per-module definitions.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from lazy_harness.core.project_identity import main_repo_root as _main_repo_root

if TYPE_CHECKING:  # pragma: no cover - imported for typing only
    from lazy_harness.agents.base import AgentAdapter, TranscriptReader
    from lazy_harness.core.config import Config


# The native tool names that mean "this call edits a file", for every agent the
# harness runs. The one importable answer, because four builtins gate on it and
# the last time each kept its own copy three of them were widened for Codex's
# `apply_patch` and the fourth was not.
#
# `Edit` and `Write` are Claude Code's; `apply_patch` is Codex's native edit
# path, observed firing `PreToolUse` under that literal name (probe 4c, 0.154.0,
# `specs/designs/codex-evidence.md` §2). Codex's *other* edit path is `Bash`
# running a heredoc, and it is absent on purpose: a shell call carries no path
# to gate on, so it is a command whatever it writes.
#
# **`NotebookEdit` is deliberately excluded, and that is the whole reason this
# is a tool-name set and not `Operation.MODIFY_FILE`.** The adapters map
# `NotebookEdit` to `MODIFY_FILE` (`claude_code.py:97`), and every builtin
# below re-checks the path by *name* — `CLAUDE.md`, `MEMORY.md`, `.yml` — never
# by suffix, so a notebook whose normalised path is named `CLAUDE.md` clears
# the second gate. Switching these four to the operation would widen them onto
# notebooks for the first time, with nothing on any channel to say so.
EDIT_TOOLS: frozenset[str] = frozenset({"Edit", "Write", "apply_patch"})


def make_log(hook_name: str) -> Callable[[Path, str], None]:
    """Build a fail-soft logger that prefixes lines with `<ts> <hook_name>:`."""

    def _log(log_file: Path, msg: str) -> None:
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            ts = datetime.now().astimezone().isoformat(timespec="seconds")
            with open(log_file, "a") as f:
                f.write(f"{ts} {hook_name}: {msg}\n")
        except OSError:
            pass

    return _log


def find_latest_session(sessions_dir: Path) -> Path | None:
    """Most recently modified session JSONL in `sessions_dir`, or None."""
    if not sessions_dir.is_dir():
        return None
    jsonl_files = [p for p in sessions_dir.glob("*.jsonl") if p.is_file()]
    if not jsonl_files:
        return None
    return max(jsonl_files, key=lambda f: f.stat().st_mtime)


def _declared_transcript(payload: object) -> Path | None:
    """Transcript path as declared in a raw stdin payload, without stat'ing it.

    The payload-reading half, kept for the builtins that have not moved onto
    `HookEvent` yet. A migrated hook has `event.transcript_path` instead and
    never calls this.
    """
    if not isinstance(payload, Mapping):
        return None
    for key in ("transcript_path", "transcriptPath", "input"):
        raw = payload.get(key)
        if isinstance(raw, str) and raw:
            return Path(raw)
    return None


def existing_transcript(declared: Path | None) -> Path | None:
    """The declared transcript if it is on disk, else None.

    `HookEvent.transcript_path` is what the payload named, not what exists:
    at `SessionStart` the file is routinely not written yet. The pre-runner
    helper this replaces stat'd it as part of reading the payload, so without
    this the check disappears silently at every call site at once.
    """
    return declared if declared is not None and declared.is_file() else None


def _project_dir_of(transcript: Path | None) -> Path | None:
    """Agent-owned per-project session dir the transcript sits in.

    The agent encodes the cwd into this directory name with a scheme that has
    changed across releases, so it is read here rather than recomputed. Only
    the parent is required to exist: at SessionStart the transcript is not
    written yet, which is why this takes the declared path rather than
    `existing_transcript` of it.
    """
    if transcript is None:
        return None
    parent = transcript.parent
    return parent if parent.is_dir() else None


def resolve_project_dir(
    transcript: Path | None, *, agent_dir: Path, sessions_subdir: str, cwd: Path
) -> Path | None:
    """Per-project session dir: the agent's own, else one derived from `cwd`.

    Only a declared dir inside the adapter's sessions root is honoured, so
    harness artifacts never escape it (ADR-032). The cwd-derived fallback
    matches agents whose encoding is a plain slash-to-dash rewrite.
    """
    if not sessions_subdir:
        return None
    sessions_root = agent_dir / sessions_subdir
    declared = _project_dir_of(transcript)
    if declared is not None and declared.parent == sessions_root:
        return declared
    encoded = "-" + str(cwd).replace("/", "-").lstrip("-")
    return sessions_root / encoded


def project_key(cwd: Path) -> str:
    """Canonical project identity for `cwd`: the repo that owns it.

    Artifact subdirectories and linked worktrees both collapse onto the main
    checkout, so events raised from `<repo>/graphify-out` or
    `<repo>/.worktrees/<name>` group under `<repo>` instead of fragmenting
    into keys nothing joins back together. The shared root resolver stops at
    HOME, and outside a repo the cwd stands in for itself.

    Symlinks are resolved because only one of those two branches would do it
    otherwise: a worktree is found through the absolute gitdir git reports,
    while the parent walk keeps the path as given. On macOS that alone split
    one repo into `/var/...` and `/private/var/...`.
    """
    root = _main_repo_root(cwd)
    return str((root if root is not None else cwd).resolve())


def profile_name() -> str:
    """Configured profile whose config dir the agent runs under, or ''.

    Every profile records into a single metrics store, so a row that cannot
    name its profile cannot be told apart from another profile's after the
    fact. Degrades to '' on any failure — an unlabelled row beats a lost one.

    Survives step 5 rather than being deleted with the builtins' other
    pre-runner helpers. Step 5 of
    `specs/designs/2026-09-13-multi-agent-harness-design.md` says "delete"; the
    code says "remove from the builtins", and this is the difference. Four call
    sites remain across three modules, none of them a builtin: one in
    `cli/metrics_cmd.py`, two in `knowledge/compound_loop.py`, and one in
    `hooks/runner.py:resolve_profile`.

    That last is `resolve_profile`'s fallback, and it is live behaviour on the
    ordinary path rather than compatibility for stale settings files. Both
    entry points in `cli/hooks_cmd.py` declare `--profile` with `default=None`
    and hand it straight through, so every flagless invocation lands here, and
    `cli/doctor_cmd.py` calls `resolve_profile(None)` outright. Pinned by
    `test_hook_invoke_falls_back_to_todays_profile_resolution`, which patches
    this function and asserts `lh hook <name>` with no flag hands its answer to
    the runner.
    """
    try:
        from lazy_harness.agents.registry import agent_for_profile
        from lazy_harness.core.config import load_config
        from lazy_harness.core.paths import config_file

        cfg = load_config(config_file())
        for name, entry in cfg.profiles.items.items():
            entry_dir = getattr(entry, "config_dir", "") or ""
            if not entry_dir:
                continue
            # Each profile is asked for *its own* agent's variable. Reading
            # `[agent].type`'s variable once, above the loop, could only ever
            # find a profile running the global agent: a `agent = "codex"`
            # profile runs with `CODEX_HOME` set and `CLAUDE_CONFIG_DIR` unset,
            # so under a Claude Code default it answered "" and every row it
            # wrote went in unlabelled.
            try:
                env_var = agent_for_profile(cfg, name).env_var()
            except Exception:  # noqa: BLE001 — one bad entry must not blank the rest
                continue
            raw = os.environ.get(env_var, "") if env_var else ""
            if not raw:
                continue
            if (
                Path(os.path.expanduser(raw)).resolve()
                == Path(os.path.expanduser(entry_dir)).resolve()
            ):
                return name
    except Exception:
        return ""
    return ""


def resolve_memory_dir(
    transcript: Path | None, *, agent_dir: Path, sessions_subdir: str, cwd: Path
) -> Path | None:
    """Project dir that owns distilled memory, canonicalised across worktrees.

    Sessions belong to the checkout they ran in, but `decisions.jsonl` and
    `failures.jsonl` outlive any one worktree — writing them under a
    worktree's project dir strands them when the worktree is removed.
    """
    if not sessions_subdir:
        return None
    root = _main_repo_root(cwd)
    if root is None or root == cwd:
        return resolve_project_dir(
            transcript, agent_dir=agent_dir, sessions_subdir=sessions_subdir, cwd=cwd
        )
    sessions_root = agent_dir / sessions_subdir
    return sessions_root / ("-" + str(root).replace("/", "-").lstrip("-"))


def session_identity_cwd(transcript: Path | None, cwd: Path) -> Path:
    """The directory that names this session's project.

    The hook payload's cwd is wherever the session ended up. When it has no
    shared identity of its own (a scratch clone with no remote, a plain
    parent directory) it would key memory as `local/<dir>`, which falls back
    to the agent's legacy directory for the transcript's project and splits
    that project's memory away from the store. The directory the session
    started in names it instead: it is the project the transcript belongs to.
    """
    from lazy_harness.agents.session_paths import transcript_cwd
    from lazy_harness.core.project_identity import LOCAL_PREFIX
    from lazy_harness.core.project_identity import project_key as identity_key

    if transcript is None or not identity_key(cwd).startswith(f"{LOCAL_PREFIX}/"):
        return cwd
    started = transcript_cwd(transcript)
    if started is None or not started.is_dir():
        return cwd
    return started


def memory_dir(
    transcript: Path | None,
    *,
    agent_dir: Path,
    sessions_subdir: str,
    cwd: Path,
    knowledge_root: Path | None,
) -> Path:
    """Where this project's distilled memory lives.

    Every hook used to compute a project dir and append `/ "memory"` itself.
    That put memory inside the agent's own project directory, which is named
    after the absolute path of the checkout — so the same repository on two
    machines wrote to two places, and the second one looked untouched.

    Resolves into the knowledge store when there is one, and otherwise keeps
    writing exactly where it always did. Unshared is a smaller problem than
    losing sight of memory already written.
    """
    from lazy_harness.core.memory_store import memory_dir_for

    cwd = session_identity_cwd(transcript, cwd)
    legacy = resolve_memory_dir(
        transcript, agent_dir=agent_dir, sessions_subdir=sessions_subdir, cwd=cwd
    )
    return memory_dir_for(cwd, knowledge_root=knowledge_root, legacy_project_dir=legacy)


def knowledge_root_for(cfg: object) -> Path | None:
    """The knowledge store root, or None when there is not a usable one.

    Fail-soft on purpose: a hook that cannot find the store falls back to the
    legacy location rather than failing the session.
    """
    try:
        from lazy_harness.knowledge.marker import resolve_root

        configured = getattr(getattr(cfg, "knowledge", None), "root", "") or None
        root = resolve_root(configured)
    except Exception:  # noqa: BLE001 — hooks degrade, they do not raise
        return None
    return root if root.is_dir() else None


def agent_dir_for(cfg: Config | None, profile: str) -> tuple[AgentAdapter, Path]:
    """The agent one profile runs and the runtime dir its hooks write under.

    One importable answer to a question six builtins used to answer twice each,
    both times globally: `get_agent(cfg.agent.type)` for the adapter and
    `agent_runtime_dir(agent)` for the directory. Neither read the profile the
    hook was invoked with, so on a machine whose profiles run different agents a
    hook wrote its log, its cursor and its session export under whichever agent
    the global key happened to name.

    The step 4 contract gate measured the far end of that: `context-inject`,
    running under `--profile gate-throwaway`, wrote into the user's real
    `~/.codex` — `CODEX_HOME` is absent from a hook subprocess, the adapter
    declares no global link on purpose, and the last resort is `~/.<agent name>`.
    Passing the profile's own `config_dir` is what stops that fall-through.

    No config is the same degradation `transcript_reader` applies: a machine that
    has not run `lh init` still has an agent whose directories its hooks use.
    """
    from lazy_harness.agents.registry import agent_for_profile, get_agent
    from lazy_harness.core.paths import agent_runtime_dir

    if cfg is None:
        agent = get_agent("claude-code")
        return agent, agent_runtime_dir(agent)
    entry = cfg.profiles.items.get(profile)
    agent = agent_for_profile(cfg, profile)
    return agent, agent_runtime_dir(agent, profile_config_dir=entry.config_dir if entry else None)


def transcript_reader(profile: str, cfg: Config | None = None) -> TranscriptReader | None:
    """The `TranscriptReader` for the agent this profile runs, or None.

    One importable answer to "can this session's transcript be read, and by
    what". Decision 11 of
    `specs/designs/2026-09-13-multi-agent-harness-design.md` makes transcript
    dependence a declared capability, and a hook that needs a signal has to be
    able to learn that the signal is *absent* — `None` is that answer. A reader
    that yielded nothing instead would be indistinguishable from a session that
    genuinely carries no goal, which is the silent pass the decision exists to
    prevent.

    Resolved per profile rather than globally, because `[profiles.<name>].agent`
    is what decides whose wire format a session speaks.

    An unreadable config degrades to the defaults rather than to `None`: the
    runner resolves an absent config the same way and for the same reason — a
    machine that has not run `lh init` still has an agent whose transcript its
    hooks can read.

    `cfg` is an optional override for a caller that has already loaded one.
    Hooks pass nothing and get the load above; `lh doctor` passes its own so
    that one command does not answer the same question from two reads of the
    same file.

    The Protocol is imported under `TYPE_CHECKING` so that this module keeps
    every runtime import inside a function — a hook's import cost is paid on
    every tool call.
    """
    try:
        from lazy_harness.agents.base import TranscriptReader
        from lazy_harness.agents.registry import agent_for_profile
        from lazy_harness.core.config import Config, ConfigError, load_config
        from lazy_harness.core.paths import config_file

        if cfg is None:
            try:
                cfg = load_config(config_file())
            except (ConfigError, OSError):
                cfg = Config()
        adapter = agent_for_profile(cfg, profile)
    except Exception:  # noqa: BLE001 — hooks degrade, they do not raise
        return None
    return adapter if isinstance(adapter, TranscriptReader) else None
