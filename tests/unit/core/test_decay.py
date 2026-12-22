"""Tests for `lh memory decay` — ADR-040.

Decay never deletes: it marks `status: superseded` on learnings whose
`origin_session` is older than a configurable horizon and whose `status` is
still `active`. Every fixture writes the exact frontmatter shape
`compound_loop.py` writes, so a parser tuned to a hand-simplified fixture
cannot pass here while failing on the real store.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

TODAY = date(2026, 9, 10)


def _write_learning(
    path: Path,
    *,
    title: str = "Some learning",
    origin_session: str = "2026-09-01",
    status: str = "active",
    tags: str = '["a", "b"]',
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""---
title: "{title}"
origin: some-repo
origin_session: {origin_session}
tags: {tags}
scope: universal
status: {status}
deprecated_by: null
deprecated_on: null
deprecated_reason: null
---

## Learning

The body of the learning.

## Context

Some context.
"""
    )
    return path


def test_find_decay_candidates_skips_recent_learnings(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(learnings / "2026-09" / "recent.md", origin_session="2026-09-01")

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidates == []


def test_find_decay_candidates_includes_old_active_learnings(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(
        learnings / "2026-03" / "old.md",
        title="An old learning",
        origin_session="2026-03-01",
    )

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert len(candidates) == 1
    c = candidates[0]
    assert c.path == learnings / "2026-03" / "old.md"
    assert c.title == "An old learning"
    assert c.origin_session == "2026-03-01"
    assert c.age_days == (TODAY - date(2026, 3, 1)).days


def test_find_decay_candidates_boundary_is_inclusive(tmp_path: Path) -> None:
    """Exactly `horizon_days` old counts as a candidate — 'no reference within
    the horizon' includes the horizon's own edge."""
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    cutoff = date(2026, 9, 10).fromordinal(TODAY.toordinal() - 90)
    _write_learning(learnings / "2026-06" / "edge.md", origin_session=cutoff.isoformat())

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert len(candidates) == 1
    assert candidates[0].age_days == 90


def test_find_decay_candidates_skips_already_superseded(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(
        learnings / "2026-03" / "old.md",
        origin_session="2026-03-01",
        status="superseded",
    )

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidates == []


def test_find_decay_candidates_skips_malformed_frontmatter(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    learnings.mkdir(parents=True)
    (learnings / "broken.md").write_text("not frontmatter at all\njust text\n")

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidates == []


def test_find_decay_candidates_skips_missing_origin_session(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    path = learnings / "no-origin.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        """---
title: "No origin session"
origin: some-repo
tags: []
scope: universal
status: active
deprecated_by: null
deprecated_on: null
deprecated_reason: null
---

## Learning

Body.
"""
    )

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidates == []


def test_find_decay_candidates_missing_dir_returns_empty(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    candidates = find_decay_candidates(tmp_path / "nope", horizon_days=90, today=TODAY)

    assert candidates == []


def test_apply_decay_marks_status_and_deprecated_fields(tmp_path: Path) -> None:
    from lazy_harness.core.decay import apply_decay, find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(learnings / "2026-03" / "old.md", origin_session="2026-03-01")

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)
    written = apply_decay(candidates, reason="no reference within 90 days", today=TODAY)

    assert written == [learnings / "2026-03" / "old.md"]
    text = (learnings / "2026-03" / "old.md").read_text()
    assert "status: superseded" in text
    assert "deprecated_by: lh memory decay" in text
    assert f"deprecated_on: {TODAY.isoformat()}" in text
    assert 'deprecated_reason: "no reference within 90 days"' in text
    # The body and every other frontmatter field are untouched.
    assert 'title: "Some learning"' in text
    assert "origin: some-repo" in text
    assert "## Learning" in text
    assert "The body of the learning." in text


def test_apply_decay_never_deletes_the_file(tmp_path: Path) -> None:
    """Docstring promise: decay marks, it never deletes."""
    from lazy_harness.core.decay import apply_decay, find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(learnings / "2026-03" / "old.md", origin_session="2026-03-01")

    before = sorted(learnings.rglob("*.md"))
    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)
    apply_decay(candidates, reason="x", today=TODAY)
    after = sorted(learnings.rglob("*.md"))

    assert before == after


def test_apply_decay_is_idempotent_on_second_run(tmp_path: Path) -> None:
    """Running decay twice does not re-mark an already-superseded learning —
    the second scan finds zero active candidates for it."""
    from lazy_harness.core.decay import apply_decay, find_decay_candidates

    learnings = tmp_path / "learnings"
    _write_learning(learnings / "2026-03" / "old.md", origin_session="2026-03-01")

    first = find_decay_candidates(learnings, horizon_days=90, today=TODAY)
    apply_decay(first, reason="x", today=TODAY)

    second = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert second == []


def test_decay_round_trips_a_note_with_agent_and_host(tmp_path: Path) -> None:
    from lazy_harness.core.decay import apply_decay, find_decay_candidates
    from lazy_harness.knowledge.compound_loop import persist_results

    learnings = tmp_path / "learnings"
    persist_results(
        {
            "decisions": [],
            "failures": [],
            "handoff": [],
            "learnings": [
                {"title": "Old one", "learning": "b", "context": "c", "scope": "universal"}
            ],
        },
        tmp_path / "memory",
        learnings,
        "proj",
        "2026-03-01T10:00:00-03:00",
        agent="codex",
    )
    (note,) = learnings.rglob("*.md")
    before = {ln for ln in note.read_text().splitlines() if ln.startswith(("agent:", "host:"))}
    assert len(before) == 2

    candidates = find_decay_candidates(learnings, horizon_days=90, today=TODAY)
    assert apply_decay(candidates, reason="old", today=TODAY) == [note]

    text = note.read_text()
    assert "status: superseded" in text
    assert before <= set(text.splitlines())


_LEARNING = {
    "decisions": [],
    "failures": [],
    "handoff": [],
    "learnings": [{"title": "Cycle note", "learning": "b", "context": "c", "scope": "universal"}],
}


def test_a_second_write_cycle_does_not_resurrect_a_decayed_note(tmp_path: Path) -> None:
    """persist -> decay -> persist the same slug -> load: the second write must
    leave the superseded note, with its agent and host, exactly as decay left it."""
    from lazy_harness.core.decay import apply_decay, find_decay_candidates
    from lazy_harness.knowledge.compound_loop import collect_existing_learnings, persist_results

    learnings = tmp_path / "learnings"
    memory = tmp_path / "memory"
    persist_results(
        _LEARNING, memory, learnings, "proj", "2026-03-01T10:00:00-03:00", agent="codex"
    )
    (note,) = learnings.rglob("*.md")
    apply_decay(
        find_decay_candidates(learnings, horizon_days=90, today=TODAY), reason="old", today=TODAY
    )
    after_decay = note.read_text()

    wrote = persist_results(
        _LEARNING, memory, learnings, "proj", "2026-03-01T11:00:00-03:00", agent="claude-code"
    )

    assert wrote == []
    assert note.read_text() == after_decay
    assert "status: superseded" in after_decay and "agent: codex" in after_decay
    assert collect_existing_learnings(learnings) == ""
    assert find_decay_candidates(learnings, horizon_days=90, today=TODAY) == []


def test_persist_merges_into_a_store_that_already_has_agent_and_host_notes(
    tmp_path: Path,
) -> None:
    """Merge-on-existing, separate from the new-document path: the store holds a
    note written before the fields existed and one written with them."""
    from lazy_harness.core.decay import find_decay_candidates
    from lazy_harness.knowledge.compound_loop import collect_existing_learnings, persist_results

    learnings = tmp_path / "learnings"
    legacy = _write_learning(
        learnings / "2026-03" / "legacy.md", title="Legacy note", origin_session="2026-03-01"
    )
    stamped = _write_learning(
        learnings / "2026-03" / "stamped.md", title="Stamped note", origin_session="2026-03-02"
    )
    stamped.write_text(
        stamped.read_text().replace(
            "scope: universal\n", "scope: universal\nagent: codex\nhost: lazymbp\n"
        )
    )
    before = {p: p.read_text() for p in (legacy, stamped)}

    persist_results(
        _LEARNING,
        tmp_path / "memory",
        learnings,
        "proj",
        "2026-03-03T10:00:00-03:00",
        agent="claude-code",
    )

    assert {p: p.read_text() for p in before} == before
    titles = collect_existing_learnings(learnings).splitlines()
    assert sorted(titles) == ["- Cycle note", "- Legacy note", "- Stamped note"]
    assert len(find_decay_candidates(learnings, horizon_days=90, today=TODAY)) == 3


def _restate(path: Path, *bullets: str) -> Path:
    """Append restatements through the real writer, so its line shape is the contract."""
    from lazy_harness.knowledge.compound_loop import _append_also_seen

    for bullet in bullets:
        _append_also_seen(path, bullet)
    return path


def test_a_restatement_inside_the_horizon_is_not_a_candidate(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _restate(
        _write_learning(learnings / "restated.md", origin_session="2026-03-01"),
        "- Same thing again (2026-09-09, codex, some-host)",
    )

    assert find_decay_candidates(learnings, horizon_days=90, today=TODAY) == []


def test_age_counts_from_the_newest_restatement(tmp_path: Path) -> None:
    """Newest by date, not last by position: two hosts' folds merge in any order."""
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _restate(
        _write_learning(learnings / "restated.md", origin_session="2026-01-01"),
        "- Newer (2026-05-01, codex, host-a)",
        "- Older (2026-02-01, claude-code, host-b)",
    )

    [candidate] = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidate.origin_session == "2026-01-01"
    assert candidate.last_seen == "2026-05-01"
    assert candidate.age_days == (TODAY - date(2026, 5, 1)).days


def test_only_the_trailing_date_of_a_restatement_counts(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _restate(
        _write_learning(learnings / "restated.md", origin_session="2026-01-01"),
        "- Outage (2026-09-01, api, eu) explained (2026-02-01, codex, host-a)",
    )

    [candidate] = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidate.last_seen == "2026-02-01"


def test_an_unusable_restatement_date_falls_back_to_origin_session(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    _restate(
        _write_learning(learnings / "restated.md", origin_session="2026-03-01"),
        "- Impossible day (2026-09-31, codex, host-a)",
        "- No date at all",
    )

    [candidate] = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidate.last_seen == "2026-03-01"


def test_a_dated_bullet_outside_also_seen_is_not_a_restatement(tmp_path: Path) -> None:
    from lazy_harness.core.decay import find_decay_candidates

    learnings = tmp_path / "learnings"
    path = _restate(
        _write_learning(learnings / "restated.md", origin_session="2026-01-01"),
        "- Same thing (2026-02-01, codex, host-a)",
    )
    bullet = "- Unrelated (2026-09-09, codex, host-a)"
    text = path.read_text().replace("Some context.", bullet)
    path.write_text(f"{text}\n## Notes\n\n{bullet}\n")

    [candidate] = find_decay_candidates(learnings, horizon_days=90, today=TODAY)

    assert candidate.last_seen == "2026-02-01"
