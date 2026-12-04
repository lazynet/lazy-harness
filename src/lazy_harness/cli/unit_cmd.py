"""lh unit — measure an orchestrated unit of work.

Design: specs/designs/2026-12-03-unit-receipt-and-supervisor-design.md.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import click

from lazy_harness.units.measure import measure_git, measure_pane, measure_pr, measure_report
from lazy_harness.units.receipt import Expect, PaneFacts, Verdict, decide


@click.group()
def unit() -> None:
    """Measure orchestrated units of work."""


def _jsonable(value: Any) -> Any:
    if isinstance(value, frozenset):
        return sorted(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


@unit.command("status")
@click.option(
    "--worktree", type=click.Path(file_okay=False, path_type=Path), help="The unit's worktree."
)
@click.option(
    "--expect",
    type=click.Choice([e.value for e in Expect]),
    help="Deliverable the brief asked for.",
)
@click.option(
    "--report", type=click.Path(dir_okay=False, path_type=Path), help="The worker's report file."
)
@click.option("--base", default="main", show_default=True, help="Branch the unit was cut from.")
@click.option(
    "--pane", help="Herdr agent target (pane id or name); without it the verdict is never finished."
)
@click.option("--json", "as_json", is_flag=True, help="Print the receipt as JSON.")
def status(
    worktree: Path | None,
    expect: str | None,
    report: Path | None,
    base: str,
    pane: str | None,
    as_json: bool,
) -> None:
    """Measure a unit and judge whether it finished. Exits 0 only when finished."""
    missing = [
        name
        for name, value in (("--worktree", worktree), ("--expect", expect), ("--report", report))
        if value is None
    ]
    if missing:
        raise click.UsageError(f"missing required options: {', '.join(missing)}")
    assert worktree is not None and expect is not None and report is not None

    git = measure_git(worktree, base)
    if git.error is not None and not git.branch:
        click.echo(f"error: {worktree} is not a git work tree: {git.error}")
        raise SystemExit(1)

    expected = Expect(expect)
    pr = measure_pr(worktree, git.branch) if expected is Expect.PR else None
    pane_facts = measure_pane(pane) if pane else PaneFacts.not_checked()
    report_facts = measure_report(report, worktree)
    verdict, reasons = decide(expected, git, pr, pane_facts, report_facts)

    if as_json:
        receipt = {
            "verdict": verdict.value,
            "reasons": list(reasons),
            "expect": expected.value,
            "git": _jsonable(asdict(git)),
            "pr": _jsonable(asdict(pr)) if pr is not None else None,
            "pane": _jsonable(asdict(pane_facts)) if pane else {"checked": False},
            "report": {"path": str(report), **_jsonable(asdict(report_facts))},
        }
        click.echo(json.dumps(receipt, indent=2))
    else:
        click.echo(f"verdict: {verdict.value}")
        for reason in reasons:
            click.echo(f"- {reason}")

    raise SystemExit(0 if verdict is Verdict.FINISHED else 1)
