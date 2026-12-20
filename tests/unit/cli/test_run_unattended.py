"""`lh run --unattended` — the second declared axis on the passthrough.

Reuses the two-profile fixture from the bypass suite: the flag is expanded by
the resolved profile's adapter, so a single-agent suite would pass on an
implementation that ignored the adapter.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from tests.unit.cli import test_run_bypass
from tests.unit.cli.test_run_bypass import _argv, _run

two_profiles = test_run_bypass.two_profiles

_SETTINGS = ["--settings", json.dumps({"permissions": {"denyInsteadOfPrompting": True}})]


@pytest.mark.usefixtures("two_profiles")
def test_unattended_expands_to_the_claude_setting(tmp_path: Path) -> None:
    code, _, out = _run(["--profile", "cc", "--dry-run", "--unattended"], tmp_path)

    assert code == 0
    argv = _argv(out)
    assert argv[0] == "claude"
    assert argv[1] == "--settings"
    assert json.loads(argv[2]) == {"permissions": {"denyInsteadOfPrompting": True}}


@pytest.mark.usefixtures("two_profiles")
def test_it_lands_after_the_bypass_flags_and_before_the_passthrough(tmp_path: Path) -> None:
    """The orchestrator's launch line: `--bypass=enable --unattended -- --model m`."""
    code, _, out = _run(
        [
            "--profile",
            "cc",
            "--dry-run",
            "--bypass",
            "enable",
            "--unattended",
            "--",
            "--model",
            "sonnet",
            "task",
        ],
        tmp_path,
    )

    assert code == 0
    argv = _argv(out)
    assert argv[:2] == ["claude", "--allow-dangerously-skip-permissions"]
    assert argv[2] == "--settings"
    assert json.loads(argv[3]) == {"permissions": {"denyInsteadOfPrompting": True}}
    assert argv[4:] == ["--model", "sonnet", "task"]


@pytest.mark.usefixtures("two_profiles")
def test_without_the_flag_argv_is_unchanged(tmp_path: Path) -> None:
    code, _, out = _run(
        ["--profile", "cc", "--dry-run", "--bypass", "enable", "--", "--model", "sonnet"],
        tmp_path,
    )

    assert code == 0
    assert _argv(out) == ["claude", "--allow-dangerously-skip-permissions", "--model", "sonnet"]


@pytest.mark.usefixtures("two_profiles")
def test_a_codex_profile_refuses_by_name(tmp_path: Path) -> None:
    code, _, stderr = _run(["--profile", "cx", "--dry-run", "--unattended"], tmp_path)

    assert code == 1
    assert "codex" in stderr
    assert "argv:" not in stderr


@pytest.mark.usefixtures("two_profiles")
def test_a_forwarded_settings_is_refused(tmp_path: Path) -> None:
    code, _, stderr = _run(
        ["--profile", "cc", "--dry-run", "--unattended", "--", "--settings", "x.json"],
        tmp_path,
    )

    assert code == 1
    assert "--settings" in stderr
    assert "argv:" not in stderr


def test_help_offers_the_flag() -> None:
    """Parameter-less smoke: the option is registered and documented."""
    from lazy_harness.cli.run_cmd import run

    result = CliRunner().invoke(run, ["--help"], catch_exceptions=False)

    assert result.exit_code == 0
    assert "--unattended" in result.stdout
    assert "prompt" in result.stdout


@pytest.mark.usefixtures("two_profiles")
def test_settings_json_is_unchanged_by_the_expansion(tmp_path: Path) -> None:
    """Exact bytes the adapter declares, so a dry-run is copy-pasteable."""
    code, _, out = _run(["--profile", "cc", "--dry-run", "--unattended"], tmp_path)

    assert code == 0
    assert _argv(out)[1:3] == _SETTINGS
