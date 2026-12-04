"""`lh unit status`."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from lazy_harness.cli import unit_cmd
from lazy_harness.cli.main import cli
from lazy_harness.units.receipt import Check, GitFacts, PaneFacts, PrFacts, ReportFacts

_GIT = GitFacts("feat/x", 1, frozenset({"src/a.py"}), 0, True, None)
_PR = PrFacts(7, "OPEN", "u7", (Check("test", "pass"),), "all", None)
_PANE = PaneFacts("done", False, None)
_REPORT = ReportFacts(True, frozenset({"src/a.py"}))


@pytest.fixture
def measured(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    calls = {"pane": 0, "pr": 0}

    def pane(target: str) -> PaneFacts:
        calls["pane"] += 1
        return _PANE

    def pr(worktree: Path, branch: str) -> PrFacts:
        calls["pr"] += 1
        return _PR

    monkeypatch.setattr(unit_cmd, "measure_git", lambda worktree, base="main": _GIT)
    monkeypatch.setattr(unit_cmd, "measure_pr", pr)
    monkeypatch.setattr(unit_cmd, "measure_pane", pane)
    monkeypatch.setattr(unit_cmd, "measure_report", lambda path, root=None: _REPORT)
    return calls


def _invoke(*args: str) -> Any:
    return CliRunner().invoke(cli, ["unit", "status", *args])


def test_json_receipt_for_a_finished_pr(measured: dict[str, int], tmp_path: Path) -> None:
    result = _invoke(
        "--worktree",
        str(tmp_path),
        "--expect",
        "pr",
        "--report",
        "r.md",
        "--pane",
        "w:p1",
        "--json",
    )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["verdict"] == "finished" and data["reasons"] == []
    assert data["expect"] == "pr"
    assert set(data) >= {"git", "pr", "pane", "report"}
    assert data["pr"]["number"] == 7
    assert data["git"]["changed_paths"] == ["src/a.py"]


def test_pr_is_null_and_not_measured_unless_expected(
    measured: dict[str, int], tmp_path: Path
) -> None:
    result = _invoke(
        "--worktree",
        str(tmp_path),
        "--expect",
        "commit",
        "--report",
        "r.md",
        "--pane",
        "w:p1",
        "--json",
    )

    assert json.loads(result.output)["pr"] is None
    assert measured["pr"] == 0


def test_without_pane_it_is_not_measured_and_not_finished(
    measured: dict[str, int], tmp_path: Path
) -> None:
    result = _invoke("--worktree", str(tmp_path), "--expect", "pr", "--report", "r.md", "--json")

    data = json.loads(result.output)
    assert measured["pane"] == 0
    assert data["pane"] == {"checked": False}
    assert data["verdict"] == "incomplete" and "pane not checked" in data["reasons"]
    assert result.exit_code == 1


def test_human_output(measured: dict[str, int], tmp_path: Path) -> None:
    result = _invoke("--worktree", str(tmp_path), "--expect", "pr", "--report", "r.md")

    lines = result.output.splitlines()
    assert lines[0] == "verdict: incomplete"
    assert "- pane not checked" in lines


def test_not_a_git_repo_is_one_line_exit_1(tmp_path: Path) -> None:
    result = _invoke("--worktree", str(tmp_path), "--expect", "commit", "--report", "r.md")

    assert result.exit_code == 1
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert str(tmp_path) in result.output
    assert "Traceback" not in result.output


def test_real_repo_without_report_or_pane(tmp_path: Path) -> None:
    base = ["git", "-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run([*base, "init", "-q", "-b", "main", str(tmp_path)], check=True)
    subprocess.run(
        [*base, "-C", str(tmp_path), "commit", "-q", "--allow-empty", "-m", "i"], check=True
    )

    result = _invoke(
        "--worktree",
        str(tmp_path),
        "--expect",
        "commit",
        "--report",
        str(tmp_path / "no.md"),
        "--json",
    )

    data = json.loads(result.output)
    assert data["verdict"] == "incomplete"
    assert {"report missing", "pane not checked", "no commits on branch"} <= set(data["reasons"])


def test_bare_command_is_a_usage_error() -> None:
    result = _invoke()

    assert result.exit_code == 2
    for option in ("--worktree", "--expect", "--report"):
        assert option in result.output
