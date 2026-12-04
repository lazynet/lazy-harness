"""Measure a unit: git, its PR, its Herdr pane and its report.

Every function returns facts and never raises on a failed probe — a failure
becomes the facts' `error`, which `receipt.decide()` turns into a reason.
Shapes probed in specs/designs/herdr-evidence.md.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from lazy_harness.units.receipt import Check, GitFacts, PaneFacts, PrFacts, ReportFacts

# herdr 0.9.5, probed 2026-12-03 (specs/designs/herdr-evidence.md §2-§3). The
# banner text comes from a 2026-09-16 pane read: no live sample was on disk.
LIMIT_BANNER = "hit your session limit"
PROMPT_MARKER = "❯ "
PANE_LINES = 200

_NO_REQUIRED = "no required checks reported"
_NO_CHECKS = "no checks reported"


def _run(args: list[str], cwd: Path) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    except (FileNotFoundError, NotADirectoryError) as exc:
        return 127, "", f"{args[0]}: {exc}"
    return proc.returncode, proc.stdout, proc.stderr


def _git(worktree: Path, *args: str) -> tuple[int, str, str]:
    return _run(["git", "-C", str(worktree), *args], worktree)


def _is_pushed(worktree: Path, branch: str) -> bool:
    for ref in ("@{upstream}", f"refs/remotes/origin/{branch}"):
        code, out, _ = _git(worktree, "rev-list", "--count", f"{ref}..HEAD")
        if code == 0:
            return out.strip() == "0"
    return False


def measure_git(worktree: Path, base: str = "main") -> GitFacts:
    code, out, err = _git(worktree, "rev-parse", "--abbrev-ref", "HEAD")
    if code != 0:
        return GitFacts("", 0, frozenset(), 0, False, err.strip() or "git rev-parse failed")
    branch = out.strip()

    code, count, err = _git(worktree, "rev-list", "--count", f"{base}..HEAD")
    if code != 0:
        return GitFacts(branch, 0, frozenset(), 0, False, err.strip())
    _, names, _ = _git(worktree, "diff", "--name-only", f"{base}...HEAD")
    _, status, _ = _git(worktree, "status", "--porcelain")

    return GitFacts(
        branch=branch,
        commits=int(count.strip()),
        changed_paths=frozenset(line for line in names.splitlines() if line),
        uncommitted=sum(1 for line in status.splitlines() if line),
        pushed=_is_pushed(worktree, branch),
        error=None,
    )


def _checks(worktree: Path, number: int) -> tuple[tuple[Check, ...], str, str | None]:
    base = ["gh", "pr", "checks", str(number), "--json", "bucket,name,state"]
    for scope, args in (("required", [*base, "--required"]), ("all", base)):
        code, out, err = _run(args, worktree)
        if _NO_REQUIRED in err:
            continue
        if _NO_CHECKS in err:
            return (), scope, None
        # Exit 8 means checks pending; stdout still carries the JSON.
        if code not in (0, 8):
            return (), scope, err.strip() or f"gh pr checks exited {code}"
        rows = json.loads(out or "[]")
        if not rows and scope == "required":
            continue
        return tuple(Check(name=r["name"], bucket=r["bucket"]) for r in rows), scope, None
    return (), "all", None


def measure_pr(worktree: Path, branch: str) -> PrFacts:
    code, out, err = _run(
        ["gh", "pr", "list", "--head", branch, "--state", "all", "--json", "number,state,url"],
        worktree,
    )
    if code != 0:
        return PrFacts(None, None, None, (), "all", err.strip() or f"gh pr list exited {code}")
    prs = json.loads(out or "[]")
    if not prs:
        return PrFacts(None, None, None, (), "all", None)
    pr = max(prs, key=lambda p: p["number"])
    checks, scope, error = _checks(worktree, pr["number"])
    return PrFacts(
        number=pr["number"],
        state=pr["state"],
        url=pr["url"],
        checks=checks,
        checks_scope="required" if scope == "required" else "all",
        error=error,
    )


def banner_is_latest(pane_text: str) -> bool:
    banner_at = prompt_at = -1
    for i, line in enumerate(pane_text.splitlines()):
        if LIMIT_BANNER in line.lower():
            banner_at = i
        stripped = line.strip()
        if stripped.startswith(PROMPT_MARKER.strip()) and stripped[1:].strip():
            prompt_at = i
    return banner_at > prompt_at


def measure_pane(target: str) -> PaneFacts:
    code, out, err = _run(["herdr", "agent", "get", target], Path.cwd())
    if code != 0:
        return PaneFacts(None, None, _herdr_error(out, err, code))
    status = json.loads(out)["result"]["agent"]["agent_status"]
    code, text, err = _run(
        [
            "herdr",
            "agent",
            "read",
            target,
            "--source",
            "recent-unwrapped",
            "--lines",
            str(PANE_LINES),
        ],
        Path.cwd(),
    )
    if code != 0:
        return PaneFacts(status, None, _herdr_error(text, err, code))
    return PaneFacts(status, banner_is_latest(text), None)


def _herdr_error(out: str, err: str, code: int) -> str:
    try:
        return str(json.loads(out)["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return err.strip() or f"herdr exited {code}"


_URL = re.compile(r"\w+://\S+")
_PATH = re.compile(r"(?<![\w./-])((?:[\w.-]+/)+[\w.-]+\.[A-Za-z0-9]{1,6})(?::\d+)*(?![\w/])")


def claimed_paths(report_text: str) -> frozenset[str]:
    return frozenset(_PATH.findall(_URL.sub(" ", report_text)))


def measure_report(path: Path) -> ReportFacts:
    if not path.is_file():
        return ReportFacts(exists=False, claimed_paths=frozenset())
    return ReportFacts(exists=True, claimed_paths=claimed_paths(path.read_text(errors="replace")))
