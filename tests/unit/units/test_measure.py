"""Measurement of a unit's git, PR, pane and report state."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from lazy_harness.units import measure
from lazy_harness.units.measure import (
    banner_is_latest,
    claimed_paths,
    measure_git,
    measure_pane,
    measure_pr,
    measure_report,
)

_GIT = ["git", "-c", "user.email=t@t", "-c", "user.name=t"]


def _git(cwd: Path, *args: str) -> None:
    subprocess.run([*_GIT, *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def unit_repo(tmp_path: Path) -> Path:
    """A clone of a bare origin, on branch `feat/x` cut from a pushed `main`."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    _git(clone, "checkout", "-q", "-b", "main")
    (clone / "README.md").write_text("x\n")
    _git(clone, "add", ".")
    _git(clone, "commit", "-q", "-m", "init")
    _git(clone, "push", "-q", "-u", "origin", "main")
    _git(clone, "checkout", "-q", "-b", "feat/x")
    return clone


def _commit(repo: Path, rel: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rel)
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", rel)


def test_git_counts_commits_changes_and_dirt(unit_repo: Path) -> None:
    _commit(unit_repo, "src/a.py")
    _commit(unit_repo, "tests/test_a.py")
    (unit_repo / "scratch.txt").write_text("dirty")

    facts = measure_git(unit_repo)

    assert facts.error is None
    assert facts.branch == "feat/x"
    assert facts.commits == 2
    assert facts.uncommitted == 1
    assert facts.changed_paths == frozenset({"src/a.py", "tests/test_a.py"})


def test_changed_paths_ignore_commits_on_base_after_the_cut(unit_repo: Path) -> None:
    _commit(unit_repo, "src/a.py")
    _git(unit_repo, "checkout", "-q", "main")
    _commit(unit_repo, "src/other.py")
    _git(unit_repo, "checkout", "-q", "feat/x")

    assert measure_git(unit_repo).changed_paths == frozenset({"src/a.py"})


def test_pushed_tracks_the_remote_branch(unit_repo: Path) -> None:
    _commit(unit_repo, "src/a.py")
    assert measure_git(unit_repo).pushed is False

    _git(unit_repo, "push", "-q", "-u", "origin", "feat/x")
    assert measure_git(unit_repo).pushed is True

    _commit(unit_repo, "src/b.py")
    assert measure_git(unit_repo).pushed is False


def test_pushed_without_upstream_compares_origin_branch(unit_repo: Path) -> None:
    _commit(unit_repo, "src/a.py")
    _git(unit_repo, "push", "-q", "origin", "feat/x")

    assert measure_git(unit_repo).pushed is True


def test_not_a_repo_is_an_error_not_an_exception(tmp_path: Path) -> None:
    facts = measure_git(tmp_path)
    assert facts.error is not None and facts.commits == 0


Responder = Callable[[list[str]], tuple[int, str, str]]


def _fake_run(monkeypatch: pytest.MonkeyPatch, respond: Responder) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(args: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        code, out, err = respond(list(args))
        return subprocess.CompletedProcess(args, code, out, err)

    monkeypatch.setattr(measure.subprocess, "run", run)
    return calls


_PRS = json.dumps([{"number": 7, "state": "OPEN", "url": "u7"}])
_ALL = json.dumps(
    [
        {"bucket": "pass", "name": "test", "state": "SUCCESS"},
        {"bucket": "pending", "name": "docs", "state": "PENDING"},
    ]
)
_NO_REQUIRED = "no required checks reported on the 'feat/x' branch\n"


def test_pr_uses_required_checks_when_declared(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    required = json.dumps([{"bucket": "pass", "name": "test", "state": "SUCCESS"}])

    def respond(args: list[str]) -> tuple[int, str, str]:
        if args[:3] == ["gh", "pr", "list"]:
            return 0, _PRS, ""
        return 0, required, ""

    _fake_run(monkeypatch, respond)
    facts = measure_pr(tmp_path, "feat/x")

    assert facts.error is None and facts.number == 7 and facts.state == "OPEN"
    assert facts.checks_scope == "required"
    assert [c.name for c in facts.checks] == ["test"]


def test_pr_falls_back_to_all_checks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def respond(args: list[str]) -> tuple[int, str, str]:
        if args[:3] == ["gh", "pr", "list"]:
            return 0, _PRS, ""
        if "--required" in args:
            return 1, "", _NO_REQUIRED
        return 8, _ALL, ""

    _fake_run(monkeypatch, respond)
    facts = measure_pr(tmp_path, "feat/x")

    assert facts.error is None and facts.checks_scope == "all"
    assert [(c.name, c.bucket) for c in facts.checks] == [("test", "pass"), ("docs", "pending")]


def test_pr_with_no_checks_at_all(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def respond(args: list[str]) -> tuple[int, str, str]:
        if args[:3] == ["gh", "pr", "list"]:
            return 0, _PRS, ""
        return 1, "", "no checks reported on the 'feat/x' branch\n"

    _fake_run(monkeypatch, respond)
    facts = measure_pr(tmp_path, "feat/x")

    assert facts.error is None and facts.checks == ()


def test_branch_without_pr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = _fake_run(monkeypatch, lambda args: (0, "[]", ""))
    facts = measure_pr(tmp_path, "feat/x")

    assert facts.number is None and facts.error is None
    assert len(calls) == 1


def test_several_prs_take_the_highest_number(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    prs = json.dumps(
        [{"number": 3, "state": "CLOSED", "url": "u3"}, {"number": 9, "state": "OPEN", "url": "u9"}]
    )

    def respond(args: list[str]) -> tuple[int, str, str]:
        if args[:3] == ["gh", "pr", "list"]:
            return 0, prs, ""
        return 0, "[]", ""

    calls = _fake_run(monkeypatch, respond)
    assert measure_pr(tmp_path, "feat/x").number == 9
    assert "9" in calls[1]


def test_gh_missing_is_an_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def run(*_: Any, **__: Any) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError("gh")

    monkeypatch.setattr(measure.subprocess, "run", run)
    facts = measure_pr(tmp_path, "feat/x")
    assert facts.error is not None and "gh" in facts.error


def test_gh_not_logged_in_is_an_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _fake_run(
        monkeypatch,
        lambda args: (4, "", "To get started with GitHub CLI, please run:  gh auth login\n"),
    )
    facts = measure_pr(tmp_path, "feat/x")
    assert facts.error is not None and "gh auth login" in facts.error


_BANNER = "  ⎿  You've hit your session limit · resets 7pm"


def test_banner_as_last_block_is_latest() -> None:
    text = "\n".join(["❯ implement task 3", "⏺ Working on it", _BANNER, "", "❯ "])
    assert banner_is_latest(text) is True


def test_banner_before_a_newer_prompt_is_not_latest() -> None:
    text = "\n".join(
        ["❯ implement task 3", _BANNER, "❯ continue from where you stopped", "⏺ Resuming", "❯ "]
    )
    assert banner_is_latest(text) is False


def test_no_banner_is_not_latest() -> None:
    assert banner_is_latest("❯ hi\n⏺ hello\n❯ ") is False


_AGENT_GET = json.dumps(
    {
        "id": "cli:agent:get",
        "result": {"type": "agent", "agent": {"agent_status": "done", "pane_id": "w:p1"}},
    }
)
_NOT_FOUND = json.dumps(
    {"error": {"code": "agent_not_found", "message": "agent target w:p9 not found"}}
)


def test_pane_reads_status_and_banner(monkeypatch: pytest.MonkeyPatch) -> None:
    def respond(args: list[str]) -> tuple[int, str, str]:
        if args[:3] == ["herdr", "agent", "get"]:
            return 0, _AGENT_GET, ""
        return 0, "\n".join(["❯ go", _BANNER]), ""

    calls = _fake_run(monkeypatch, respond)
    facts = measure_pane("w:p1")

    assert facts.error is None
    assert facts.agent_status == "done"
    assert facts.limit_banner_latest is True
    assert ["herdr", "agent", "read", "w:p1", "--source", "recent-unwrapped"] == calls[1][:6]


def test_unknown_pane_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_run(monkeypatch, lambda args: (1, _NOT_FOUND, ""))
    facts = measure_pane("w:p9")
    assert facts.error == "agent_not_found" and facts.limit_banner_latest is None


def test_herdr_missing_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def run(*_: Any, **__: Any) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError("herdr")

    monkeypatch.setattr(measure.subprocess, "run", run)
    assert measure_pane("w:p1").error is not None


def test_claimed_paths_from_prose_and_backticks() -> None:
    text = "Changed `src/a.py` and tests/unit/test_a.py; see src/a.py:42 for the rule."
    assert claimed_paths(text) == frozenset({"src/a.py", "tests/unit/test_a.py"})


def test_claimed_paths_ignore_urls_and_abbreviations() -> None:
    text = "See https://github.com/o/r/blob/main/src/x.py e.g. this, i.e. that, v1.2 and 0.95.1."
    assert claimed_paths(text) == frozenset()


def test_report_missing(tmp_path: Path) -> None:
    facts = measure_report(tmp_path / "nope.md")
    assert facts.exists is False and facts.claimed_paths == frozenset()


def test_report_present(tmp_path: Path) -> None:
    report = tmp_path / "report.md"
    report.write_text("Edited `src/a.py`.\n")
    assert measure_report(report).claimed_paths == frozenset({"src/a.py"})
