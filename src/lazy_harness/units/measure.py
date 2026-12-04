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

# herdr 0.9.5 and Claude Code 2.1.336 / Codex, probed 2026-12-03
# (specs/designs/herdr-evidence.md §2-§3). Claude Code renders "You've hit your
# <limit name>" for every limit (session, 5-hour, weekly, Opus, fast, spend);
# Codex renders "hit your usage limit". A false `cut` is safe, a missed one is not.
LIMIT_BANNER = re.compile(r"you'?ve hit your|hit your usage limit", re.IGNORECASE)
PROMPT_MARKER = "❯ "
# The limit menu's cursor line ("❯ 1. Stop and wait…") is not a submitted prompt.
_MENU_ITEM = re.compile(r"❯ \d+\.")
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
    # Absolute, because `-C` and `cwd` would otherwise both apply a relative path.
    root = worktree.resolve()
    return _run(["git", "-C", str(root), *args], root)


def _is_pushed(worktree: Path, branch: str) -> bool:
    for ref in ("@{upstream}", f"refs/remotes/origin/{branch}"):
        code, out, _ = _git(worktree, "rev-list", "--count", f"{ref}..HEAD")
        if code == 0:
            return out.strip() == "0"
    return False


def _not_a_work_tree(error: str) -> GitFacts:
    return GitFacts("", 0, frozenset(), 0, False, error)


def measure_git(worktree: Path, base: str = "main") -> GitFacts:
    code, top, err = _git(worktree, "rev-parse", "--show-toplevel")
    if code != 0:
        return _not_a_work_tree(err.strip() or "git rev-parse failed")
    # A plain directory nested in some checkout would otherwise be measured as
    # that checkout: the receipt must describe the unit's own worktree.
    if Path(top.strip()).resolve() != worktree.resolve():
        return _not_a_work_tree(f"not the top of a git work tree (top is {top.strip()})")
    code, out, err = _git(worktree, "rev-parse", "--abbrev-ref", "HEAD")
    if code != 0:
        return _not_a_work_tree(err.strip() or "git rev-parse failed")
    branch = out.strip()

    code, count, err = _git(worktree, "rev-list", "--count", f"{base}..HEAD")
    if code != 0:
        return GitFacts(branch, 0, frozenset(), 0, False, err.strip())
    code, names, err = _git(worktree, "diff", "--name-only", f"{base}...HEAD")
    if code != 0:
        return GitFacts(branch, 0, frozenset(), 0, False, err.strip() or "git diff failed")
    code, status, err = _git(worktree, "status", "--porcelain")
    if code != 0:
        return GitFacts(branch, 0, frozenset(), 0, False, err.strip() or "git status failed")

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
        [
            "gh",
            "pr",
            "list",
            "--head",
            branch,
            "--state",
            "all",
            "--json",
            "number,state,url,isDraft",
        ],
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
        draft=bool(pr.get("isDraft", False)),
    )


def banner_is_latest(pane_text: str) -> bool:
    banner_at = prompt_at = -1
    for i, line in enumerate(pane_text.splitlines()):
        if LIMIT_BANNER.search(line):
            banner_at = i
        is_prompt = line.startswith(PROMPT_MARKER) and line[len(PROMPT_MARKER) :].strip()
        if is_prompt and not _MENU_ITEM.match(line):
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


def claimed_paths(report_text: str, root: Path | None = None) -> frozenset[str]:
    text = _URL.sub(" ", report_text)
    if root is not None:
        # Absolute paths under the worktree become repo-relative, so the rule
        # still applies to the report style agents use most.
        text = text.replace(f"{root.resolve()}/", " ").replace(f"{root}/", " ")
    return frozenset(_PATH.findall(text))


def measure_report(path: Path, root: Path | None = None) -> ReportFacts:
    if not path.is_file():
        return ReportFacts(exists=False, claimed_paths=frozenset())
    return ReportFacts(
        exists=True, claimed_paths=claimed_paths(path.read_text(errors="replace"), root)
    )
