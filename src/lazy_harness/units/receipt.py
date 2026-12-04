"""Receipt facts and the verdict over them.

`decide()` is pure: measurement lives in `measure.py`, so every rule here is
testable without a git repo, `gh` or Herdr. Design:
specs/designs/2026-12-03-unit-receipt-and-supervisor-design.md, §Verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Expect(StrEnum):
    REPORT = "report"
    COMMIT = "commit"
    PR = "pr"


class Verdict(StrEnum):
    BLOCKED = "blocked"
    RUNNING = "running"
    CUT = "cut"
    FINISHED = "finished"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True)
class GitFacts:
    branch: str
    commits: int
    changed_paths: frozenset[str]
    uncommitted: int
    pushed: bool
    error: str | None


@dataclass(frozen=True)
class Check:
    name: str
    bucket: str


@dataclass(frozen=True)
class PrFacts:
    number: int | None
    state: str | None
    url: str | None
    checks: tuple[Check, ...]
    checks_scope: Literal["required", "all"]
    error: str | None
    draft: bool = False


@dataclass(frozen=True)
class PaneFacts:
    agent_status: str | None
    limit_banner_latest: bool | None
    error: str | None

    @classmethod
    def not_checked(cls) -> PaneFacts:
        return cls(agent_status=None, limit_banner_latest=None, error=None)


@dataclass(frozen=True)
class ReportFacts:
    exists: bool
    claimed_paths: frozenset[str]


def _pr_reasons(pr: PrFacts | None) -> list[str]:
    if pr is None:
        return ["PR not measured"]
    if pr.error is not None:
        return [f"gh: {pr.error}"]
    if pr.number is None:
        return ["no PR for branch"]
    reasons: list[str] = []
    if pr.state not in ("OPEN", "MERGED"):
        reasons.append(f"PR {pr.state}")
    if pr.draft:
        reasons.append("PR is draft")
    if not pr.checks:
        reasons.append("PR has no checks")
    reasons.extend(f"check {c.name}: {c.bucket}" for c in pr.checks if c.bucket != "pass")
    return reasons


def decide(
    expect: Expect,
    git: GitFacts,
    pr: PrFacts | None,
    pane: PaneFacts,
    report: ReportFacts,
) -> tuple[Verdict, tuple[str, ...]]:
    if pane.agent_status == "blocked":
        return Verdict.BLOCKED, ()
    if pane.agent_status == "working":
        return Verdict.RUNNING, ()
    if pane.limit_banner_latest:
        return Verdict.CUT, ("session limit banner is the pane's latest state",)

    reasons: list[str] = []
    if pane.error is not None:
        reasons.append(f"herdr: {pane.error}")
    elif pane.limit_banner_latest is None:
        reasons.append("pane not checked")
    elif pane.agent_status not in ("idle", "done"):
        reasons.append(f"agent status {pane.agent_status}")

    if not report.exists:
        reasons.append("report missing")

    if git.error is not None:
        reasons.append(f"git: {git.error}")
    else:
        if git.uncommitted:
            reasons.append(f"uncommitted: {git.uncommitted}")
        # A report-only unit names files it read, not files it changed.
        if expect in (Expect.COMMIT, Expect.PR):
            reasons.extend(
                f"report claims unchanged path: {p}"
                for p in sorted(report.claimed_paths - git.changed_paths)
            )
            if git.commits == 0:
                reasons.append("no commits on branch")
        if expect is Expect.PR and not git.pushed:
            reasons.append("not pushed")

    if expect is Expect.PR:
        reasons.extend(_pr_reasons(pr))

    if reasons:
        return Verdict.INCOMPLETE, tuple(reasons)
    return Verdict.FINISHED, ()
