"""Verdict rules of `lh unit status` (design 2026-12-03, §Verdict)."""

from __future__ import annotations

from typing import Any

from lazy_harness.units.receipt import (
    Check,
    Expect,
    GitFacts,
    PaneFacts,
    PrFacts,
    ReportFacts,
    Verdict,
    decide,
)

_DEFAULTS: dict[str, Any] = {
    "expect": Expect.PR,
    "commits": 2,
    "changed": {"src/a.py", "tests/test_a.py"},
    "uncommitted": 0,
    "pushed": True,
    "git_error": None,
    "pr_number": 7,
    "pr_state": "OPEN",
    "checks": [("test", "pass"), ("docs", "pass")],
    "gh_error": None,
    "agent_status": "done",
    "banner": False,
    "herdr_error": None,
    "report_exists": True,
    "claimed": {"src/a.py"},
}


def _facts(**overrides: Any) -> tuple[Expect, GitFacts, PrFacts | None, PaneFacts, ReportFacts]:
    f = {**_DEFAULTS, **overrides}
    git = GitFacts(
        branch="feat/x",
        commits=f["commits"],
        changed_paths=frozenset(f["changed"]),
        uncommitted=f["uncommitted"],
        pushed=f["pushed"],
        error=f["git_error"],
    )
    pr: PrFacts | None = PrFacts(
        number=f["pr_number"],
        state=f["pr_state"] if f["pr_number"] is not None else None,
        url=None,
        checks=tuple(Check(name=n, bucket=b) for n, b in f["checks"]),
        checks_scope="all",
        error=f["gh_error"],
    )
    if "pr" in overrides:
        pr = overrides["pr"]
    pane = overrides.get("pane") or PaneFacts(
        agent_status=f["agent_status"],
        limit_banner_latest=f["banner"],
        error=f["herdr_error"],
    )
    report = ReportFacts(exists=f["report_exists"], claimed_paths=frozenset(f["claimed"]))
    return f["expect"], git, pr, pane, report


def test_all_green_pr_is_finished() -> None:
    assert decide(*_facts()) == (Verdict.FINISHED, ())


def test_blocked_wins_over_banner() -> None:
    v, _ = decide(*_facts(agent_status="blocked", banner=True))
    assert v is Verdict.BLOCKED


def test_working_is_running_and_not_judged() -> None:
    v, r = decide(*_facts(agent_status="working", commits=0))
    assert v is Verdict.RUNNING and r == ()


def test_latest_banner_is_cut_even_with_pr() -> None:
    assert decide(*_facts(banner=True))[0] is Verdict.CUT


def test_pane_not_checked_is_never_finished() -> None:
    v, r = decide(*_facts(pane=PaneFacts.not_checked()))
    assert v is Verdict.INCOMPLETE and "pane not checked" in r


def test_unknown_banner_is_pane_not_checked() -> None:
    v, r = decide(*_facts(banner=None))
    assert v is Verdict.INCOMPLETE and "pane not checked" in r


def test_herdr_error_is_reason_never_finished() -> None:
    v, r = decide(*_facts(agent_status=None, banner=None, herdr_error="agent_not_found"))
    assert v is Verdict.INCOMPLETE and "herdr: agent_not_found" in r


def test_pushed_without_pr_is_incomplete() -> None:
    v, r = decide(*_facts(pr_number=None, checks=[]))
    assert v is Verdict.INCOMPLETE and "no PR for branch" in r


def test_not_pushed_is_incomplete() -> None:
    assert "not pushed" in decide(*_facts(pushed=False))[1]


def test_closed_pr_is_incomplete() -> None:
    assert "PR CLOSED" in decide(*_facts(pr_state="CLOSED"))[1]


def test_merged_pr_counts() -> None:
    assert decide(*_facts(pr_state="MERGED"))[0] is Verdict.FINISHED


def test_pending_check_is_incomplete() -> None:
    v, r = decide(*_facts(checks=[("ci", "pending")]))
    assert v is Verdict.INCOMPLETE and "check ci: pending" in r


def test_zero_checks_is_incomplete() -> None:
    assert "PR has no checks" in decide(*_facts(checks=[]))[1]


def test_gh_error_is_reason_never_finished() -> None:
    v, r = decide(*_facts(gh_error="not logged in"))
    assert v is Verdict.INCOMPLETE and "gh: not logged in" in r


def test_uncommitted_blocks_finished() -> None:
    assert "uncommitted: 2" in decide(*_facts(uncommitted=2))[1]


def test_claimed_path_missing_from_diff() -> None:
    _, r = decide(*_facts(claimed={"src/x.py"}))
    assert "report claims unchanged path: src/x.py" in r


def test_missing_report_is_incomplete() -> None:
    assert "report missing" in decide(*_facts(report_exists=False))[1]


def test_report_expect_needs_no_commits() -> None:
    v, _ = decide(*_facts(expect=Expect.REPORT, commits=0, changed=set(), claimed=set(), pr=None))
    assert v is Verdict.FINISHED


def test_commit_expect_needs_commits() -> None:
    _, r = decide(*_facts(expect=Expect.COMMIT, commits=0, pr=None))
    assert "no commits on branch" in r


def test_commit_expect_ignores_push_and_pr() -> None:
    v, _ = decide(*_facts(expect=Expect.COMMIT, pushed=False, pr=None))
    assert v is Verdict.FINISHED


def test_git_error_is_reason_never_finished() -> None:
    v, r = decide(*_facts(git_error="not a git repository"))
    assert v is Verdict.INCOMPLETE and "git: not a git repository" in r


def test_reasons_list_every_failed_rule() -> None:
    assert len(decide(*_facts(uncommitted=1, checks=[]))[1]) == 2


def test_report_expect_may_name_files_it_only_read() -> None:
    v, _ = decide(
        *_facts(expect=Expect.REPORT, commits=0, changed=set(), claimed={"src/a.py"}, pr=None)
    )
    assert v is Verdict.FINISHED


def test_unknown_agent_status_is_never_finished() -> None:
    v, r = decide(*_facts(agent_status="unknown"))
    assert v is Verdict.INCOMPLETE and "agent status unknown" in r


def test_idle_agent_can_finish() -> None:
    assert decide(*_facts(agent_status="idle"))[0] is Verdict.FINISHED


def test_draft_pr_is_not_finished() -> None:
    expect, git, pr, pane, report = _facts()
    assert pr is not None
    draft = PrFacts(pr.number, pr.state, pr.url, pr.checks, pr.checks_scope, pr.error, draft=True)
    v, r = decide(expect, git, draft, pane, report)
    assert v is Verdict.INCOMPLETE and "PR is draft" in r
