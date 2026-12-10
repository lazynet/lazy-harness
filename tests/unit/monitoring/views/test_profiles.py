"""Tests for monitoring/views/profiles.py — _profile_counts helper."""

from __future__ import annotations

import json
from pathlib import Path


def test_hook_count_reads_settings_json(tmp_path: Path) -> None:
    from lazy_harness.monitoring.views.profiles import _profile_counts

    (tmp_path / "settings.json").write_text(
        json.dumps(
            {
                "hooks": {
                    "Stop": [
                        {"matcher": "", "hooks": [{"type": "command", "command": "x"}]},
                        {"matcher": "", "hooks": [{"type": "command", "command": "y"}]},
                    ],
                },
            }
        )
    )

    hooks, _ = _profile_counts(tmp_path)
    assert hooks == 2


def test_mcp_count_reads_claude_json_not_settings(tmp_path: Path) -> None:
    from lazy_harness.monitoring.views.profiles import _profile_counts

    (tmp_path / "settings.json").write_text(
        json.dumps({"mcpServers": {"phantom1": {}, "phantom2": {}, "phantom3": {}}})
    )
    (tmp_path / ".claude.json").write_text(json.dumps({"mcpServers": {"qmd": {}, "engram": {}}}))

    _, mcps = _profile_counts(tmp_path)
    assert mcps == 2


def test_mcp_count_zero_when_claude_json_missing(tmp_path: Path) -> None:
    from lazy_harness.monitoring.views.profiles import _profile_counts

    (tmp_path / "settings.json").write_text(json.dumps({"hooks": {}}))

    _, mcps = _profile_counts(tmp_path)
    assert mcps == 0


def test_counts_zero_when_dir_empty(tmp_path: Path) -> None:
    from lazy_harness.monitoring.views.profiles import _profile_counts

    hooks, mcps = _profile_counts(tmp_path)
    assert hooks == 0
    assert mcps == 0


def test_counts_handle_corrupt_claude_json(tmp_path: Path) -> None:
    from lazy_harness.monitoring.views.profiles import _profile_counts

    (tmp_path / ".claude.json").write_text("{not valid json")

    _, mcps = _profile_counts(tmp_path)
    assert mcps == 0


def _codex_dir(tmp_path: Path) -> Path:
    (tmp_path / "hooks.json").write_text(
        json.dumps(
            {
                "description": "x",
                "hooks": {
                    "Stop": [{"hooks": [{"type": "command", "command": "a"}]}],
                    "PreToolUse": [
                        {"matcher": "Bash", "hooks": [{"type": "command", "command": "b"}]},
                        {"matcher": "Read", "hooks": [{"type": "command", "command": "c"}]},
                    ],
                },
            }
        )
    )
    (tmp_path / "config.toml").write_text(
        'model = "x"\n\n[mcp_servers.qmd]\ncommand = "qmd"\n\n'
        '[mcp_servers.engram]\ncommand = "engram"\n\n[mcp_servers.engram.env]\nA = "1"\n'
    )
    return tmp_path


def test_a_codex_profile_counts_the_hooks_and_servers_its_own_files_declare(
    tmp_path: Path,
) -> None:
    """`hooks.json` and `config.toml` are where Codex keeps them; reading
    `settings.json` and `.claude.json` reported 0 and 0 for a wired profile."""
    from lazy_harness.agents.registry import get_agent
    from lazy_harness.monitoring.views.profiles import _profile_counts

    assert _profile_counts(_codex_dir(tmp_path), get_agent("codex")) == (3, 2)


def test_a_codex_profile_renders_as_configured_without_a_claude_login(
    tmp_path: Path, monkeypatch
) -> None:
    """The harness cannot speak for a Codex login (`credentials_file` is None),
    so the view says so instead of asking `claude auth status`."""
    from lazy_harness.core.config import AgentConfig, Config, HarnessConfig
    from lazy_harness.core.profiles import ProfileInfo
    from lazy_harness.monitoring.views import profiles as view
    from lazy_harness.monitoring.views._helpers import StatusContext

    from ._render import render_to_text

    def _no_claude(*_a, **_k):
        raise AssertionError("a codex profile must not ask claude for its login")

    monkeypatch.setattr(view, "_auth_email", _no_claude)
    ctx = StatusContext(
        cfg=Config(harness=HarnessConfig(version="1"), agent=AgentConfig(type="codex")),
        profiles=[
            ProfileInfo(
                name="cx", config_dir=_codex_dir(tmp_path), roots=[], is_default=True, exists=True
            )
        ],
    )

    text = render_to_text(view.render(ctx))

    assert "configured" in text
    assert "n/a" in text


def test_a_profile_whose_agent_declares_no_config_files_renders(
    tmp_path: Path, monkeypatch
) -> None:
    """`config_targets` is not part of every adapter (`NullAdapter` has none).
    One such profile must not take the whole view down."""
    from lazy_harness.agents.registry import NullAdapter
    from lazy_harness.monitoring.views import profiles as view

    from ._fixtures import ctx
    from ._render import render_to_text

    monkeypatch.setattr(
        "lazy_harness.agents.registry.agent_for_profile", lambda *_a, **_k: NullAdapter()
    )
    monkeypatch.setattr(view, "_auth_email", lambda *_a, **_k: "")

    text = render_to_text(view.render(ctx(tmp_path)))

    assert "exists" in text
    assert view._profile_counts(tmp_path, NullAdapter()) == (0, 0)
