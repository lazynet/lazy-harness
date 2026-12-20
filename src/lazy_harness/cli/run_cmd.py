"""lh run — launch the configured agent with profile auto-detection."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.markup import escape

from lazy_harness.agents.base import (
    Bypass,
    BypassUnsupportedError,
    UnattendedConflictError,
    UnattendedUnsupportedError,
    bypass_argv_or_raise,
    unattended_argv_or_raise,
)
from lazy_harness.agents.launch import LaunchError, resolve_launch
from lazy_harness.core.config import ConfigError, load_config
from lazy_harness.core.paths import config_file, process_exec_path
from lazy_harness.core.profiles import SOURCE_DEFAULT_FALLBACK, root_routing_is_configured
from lazy_harness.monitoring.launches import record_launch


@click.command(
    "run",
    context_settings={
        "ignore_unknown_options": True,
        "allow_extra_args": True,
    },
)
@click.option("--profile", "profile_override", default=None, help="Force a specific profile")
@click.option(
    "--agent",
    "agent_filter",
    default=None,
    help="Only consider profiles of this agent (claude, codex, copilot)",
)
@click.option("--list", "list_profiles_flag", is_flag=True, help="List profiles and exit")
@click.option("--dry-run", is_flag=True, help="Print the resolved exec invocation without running")
@click.option(
    "--bypass",
    "bypass_level",
    default=None,
    # Hyphenated on the CLI, underscored on the enum. `Bypass` is the single
    # declaration of what positions exist, so a fourth cannot be typed here
    # without being declared there first — which is what keeps this one axis
    # rather than the start of an argv translation layer.
    type=click.Choice([level.value.replace("_", "-") for level in Bypass]),
    help="Declare how far this launch may step outside the permission prompts",
)
@click.option(
    "--unattended",
    is_flag=True,
    help="Deny a tool call that would wait on a permission prompt instead of waiting",
)
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
def run(
    profile_override: str | None,
    agent_filter: str | None,
    list_profiles_flag: bool,
    dry_run: bool,
    bypass_level: str | None,
    unattended: bool,
    args: tuple[str, ...],
) -> None:
    """Launch the configured agent for the current profile.

    Resolves the profile from the cwd (or --profile), sets the agent's
    config-dir env var, and execs the agent binary with all remaining args.
    """
    console = Console(stderr=True)

    cf = config_file()
    try:
        cfg = load_config(cf)
    except ConfigError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    if list_profiles_flag:
        for name, entry in cfg.profiles.items.items():
            marker = "*" if name == cfg.profiles.default else " "
            roots = ", ".join(entry.roots) if entry.roots else "—"
            console.print(f"{marker} {name:12} {escape(entry.config_dir):30} \\[{escape(roots)}]")
        return

    try:
        plan = resolve_launch(cfg, Path.cwd(), profile_override, agent=agent_filter)
    except LaunchError as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        raise SystemExit(1)

    if plan.profile_source == SOURCE_DEFAULT_FALLBACK and root_routing_is_configured(cfg):
        # Unconditional, and on stderr. This is the one resolution outcome that
        # cannot announce itself later: the agent starts, runs against whatever
        # config dir the default happens to name, and nothing looks broken.
        # A tty check would silence exactly the scheduled callers that need it.
        # soft_wrap keeps the path on one line: without a tty rich wraps at 80
        # columns, and a path broken across lines cannot be grepped out of a log.
        console.print(
            f"[yellow]lh run:[/yellow] no configured root matches "
            f"{escape(str(Path.cwd()))} — using default profile "
            f"'{escape(plan.profile)}'",
            soft_wrap=True,
        )

    profile_name = plan.profile
    adapter = plan.adapter
    config_dir = plan.config_dir
    binary = plan.binary
    env = plan.env

    process_name = adapter.process_name()
    argv0 = process_name or str(binary)

    # Ahead of the passthrough and behind argv0, in that order. argv0 is what
    # herdr reads to identify the agent, and everything after the expansions is
    # forwarded untouched — `--bypass` and `--unattended` are the only two
    # arguments interpreted (ADR-049, ADR-073).
    bypass_args: list[str] = []
    if bypass_level is not None:
        try:
            bypass_args = bypass_argv_or_raise(adapter, Bypass(bypass_level.replace("-", "_")))
        except BypassUnsupportedError as e:
            console.print(f"[red]Error:[/red] {escape(str(e))}")
            raise SystemExit(1)

    unattended_args: list[str] = []
    if unattended:
        try:
            unattended_args = unattended_argv_or_raise(adapter, args)
        except (UnattendedUnsupportedError, UnattendedConflictError) as e:
            console.print(f"[red]Error:[/red] {escape(str(e))}", soft_wrap=True)
            raise SystemExit(1)

    exec_args = [argv0, *bypass_args, *unattended_args, *args]

    if dry_run:
        console.print(f"profile: [bold]{escape(profile_name)}[/bold]")
        console.print(f"binary:  {escape(str(binary))}")
        console.print(f"{adapter.env_var()}: {escape(str(config_dir))}")
        # soft_wrap: without a tty rich wraps at 80 columns, and the inline
        # settings JSON pushes the line past it — a wrapped argv cannot be
        # parsed back or pasted.
        console.print(f"argv:    {escape(repr(exec_args))}", soft_wrap=True)
        return

    if sys.stdin.isatty() and not profile_override:
        # Quiet by default to avoid noise in scripts. Only show when interactive
        # and the user did not explicitly pick a profile.
        if profile_name != cfg.profiles.default:
            console.print(f"[dim]lh run: profile '{profile_name}'[/dim]")

    exec_file = process_exec_path(binary, process_name) if process_name else binary
    # Last thing before the process image is replaced: `os.execvpe` never
    # returns, so a row written after it is a row never written.
    record_launch(profile=profile_name, agent=adapter.name, entry="run")
    try:
        os.execvpe(str(exec_file), exec_args, env)
    except OSError as exc:
        # `execvpe` does not return, so anything raised here reaches the user as
        # an unhandled exception through click's frames. The path and the reason
        # are what a person can act on; the stack is not.
        reason = exc.strerror or str(exc)
        console.print(f"[red]Error:[/red] cannot exec {escape(str(exec_file))}: {escape(reason)}")
        if exec_file != binary:
            # The shim is this harness's own doing — it exists to make the
            # process name read `claude` — so a failure that names only the
            # shim points the reader at a path they never chose. ENOENT here is
            # usually about neither file: `execve` reports a missing shebang
            # interpreter against the script it could not start.
            console.print(f"[dim]stands for {escape(str(binary))}[/dim]")
        raise SystemExit(1) from exc
