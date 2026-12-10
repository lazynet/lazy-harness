"""`lh status profiles` view — per-profile config, hooks count, MCP count, auth."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from rich.console import RenderableType
from rich.table import Table

from lazy_harness.agents.base import AgentAdapter
from lazy_harness.core.paths import contract_path
from lazy_harness.monitoring.views._helpers import StatusContext


def _auth_email(config_dir: Path) -> str:
    """Best-effort: ask `claude auth status` for the email under this config dir.

    Returns "" on any error. Bounded by a 5s timeout because the command can
    block on network / login flows in the worst case.
    """
    if not config_dir.is_dir():
        return ""
    env = os.environ.copy()
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    try:
        result = subprocess.run(
            ["claude", "auth", "status"],
            capture_output=True,
            text=True,
            timeout=5,
            env=env,
        )
        if result.stdout:
            data = json.loads(result.stdout)
            return data.get("email") or data.get("user", {}).get("email", "") or ""
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return ""


def _hooks_in(document: object) -> int:
    """Handlers in a `{"hooks": {event: [group, ...]}}` document, the shape
    both Claude Code's `settings.json` and Codex's `hooks.json` use."""
    if not isinstance(document, dict):
        return 0
    events = document.get("hooks", {})
    if not isinstance(events, dict):
        return 0
    count = 0
    for groups in events.values():
        if isinstance(groups, list):
            count += sum(len(g.get("hooks", [])) if isinstance(g, dict) else 0 for g in groups)
    return count


def _profile_counts(config_dir: Path, agent: AgentAdapter | None = None) -> tuple[int, int]:
    """Return (hook_count, mcp_count) from the files this profile's agent declares.

    Hooks are read from every JSON file among the adapter's `config_targets`.
    MCP servers come from its `mcp_config_file` when it has one, otherwise from
    the `[mcp_servers]` table of its TOML target, where Codex keeps them.
    """
    import tomllib

    from lazy_harness.agents.registry import get_agent

    adapter = agent if agent is not None else get_agent("claude-code")
    hook_count = 0
    toml_targets: list[Path] = []
    # Duck-typed: not every adapter declares the files it reads (NullAdapter).
    for target in getattr(adapter, "config_targets", list)():
        path = config_dir / target
        if path.suffix == ".toml":
            toml_targets.append(path)
        if path.suffix != ".json" or not path.is_file():
            continue
        try:
            hook_count += _hooks_in(json.loads(path.read_text()))
        except (json.JSONDecodeError, OSError):
            pass

    mcp_count = 0
    mcp_file = adapter.mcp_config_file()
    if mcp_file:
        mcp_path = config_dir / mcp_file
        if mcp_path.is_file():
            try:
                servers = json.loads(mcp_path.read_text()).get("mcpServers", {})
                mcp_count = len(servers) if isinstance(servers, dict) else 0
            except (json.JSONDecodeError, OSError, AttributeError):
                pass
    else:
        for path in toml_targets:
            if not path.is_file():
                continue
            try:
                servers = tomllib.loads(path.read_text()).get("mcp_servers", {})
            except (tomllib.TOMLDecodeError, OSError):
                continue
            mcp_count += len(servers) if isinstance(servers, dict) else 0

    return hook_count, mcp_count


def render(ctx: StatusContext) -> RenderableType:
    table = Table(show_header=True, pad_edge=False)
    table.add_column("Profile", style="bold")
    table.add_column("Config Dir")
    table.add_column("Status")
    table.add_column("Auth")
    table.add_column("Hooks", justify="right")
    table.add_column("MCPs", justify="right")

    from lazy_harness.agents.registry import agent_for_profile

    for p in ctx.profiles:
        label = f"{p.name} (default)" if p.is_default else p.name
        agent = agent_for_profile(ctx.cfg, p.name)
        if not p.exists:
            status = "[red]missing[/red]"
        elif any((p.config_dir / t).is_file() for t in getattr(agent, "config_targets", list)()):
            status = "[green]configured[/green]"
        else:
            status = "[yellow]exists[/yellow]"

        hooks, mcps = _profile_counts(p.config_dir, agent)
        # `None` means the harness cannot speak for this agent's login at all,
        # which is a different answer from a login it checked and found absent.
        if agent.credentials_file() is None:
            email = "n/a"
        else:
            email = _auth_email(p.config_dir) or "—"
        table.add_row(
            label,
            contract_path(p.config_dir),
            status,
            email,
            str(hooks),
            str(mcps),
        )

    return table
