"""Unit tests for the `herdr-context-gauge` hook."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from lazy_harness.agents.claude_code import ClaudeCodeAdapter
from lazy_harness.hooks.builtins import herdr_context_gauge as gauge


@pytest.fixture(autouse=True)
def _isolated_stamp_dir(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep throttle stamps out of the real temp dir and out of each other's way."""
    stamps = tmp_path_factory.mktemp("gauge-stamps")
    monkeypatch.setattr(gauge.tempfile, "gettempdir", lambda: str(stamps))


@pytest.fixture(autouse=True)
def _no_real_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Resolve the reader from defaults, never from the operator's config.toml."""
    monkeypatch.setattr("lazy_harness.core.paths.config_file", lambda: tmp_path / "absent.toml")


def _assistant(
    *, input_tokens: int = 0, cache_read: int = 0, cache_creation: int = 0
) -> dict[str, object]:
    return {
        "type": "assistant",
        "message": {
            "usage": {
                "input_tokens": input_tokens,
                "cache_read_input_tokens": cache_read,
                "cache_creation_input_tokens": cache_creation,
                "output_tokens": 500,
            }
        },
    }


def _write_transcript(path: Path, entries: list[object]) -> Path:
    lines = [e if isinstance(e, str) else json.dumps(e) for e in entries]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_gauge_label_is_green_below_the_warn_threshold() -> None:
    assert gauge.gauge_label(94_000) == "🟢 94k"


def test_gauge_label_turns_amber_exactly_at_the_warn_threshold() -> None:
    assert gauge.gauge_label(gauge.WARN_TOKENS) == "🟡 200k"


def test_gauge_label_turns_red_exactly_at_the_rotate_threshold() -> None:
    assert gauge.gauge_label(gauge.ROTATE_TOKENS) == "🔴 400k rotar"


def test_gauge_label_carries_the_rotate_verb_only_when_red() -> None:
    """The verb rides inline on the datum the orchestrator already reads in
    `herdr agent list`, so the action needs no separate rule to be adopted."""
    assert "rotar" not in gauge.gauge_label(gauge.WARN_TOKENS)
    assert "rotar" in gauge.gauge_label(673_400)


def test_gauge_label_floors_sub_thousand_counts() -> None:
    assert gauge.gauge_label(940) == "🟢 <1k"


def test_gauge_label_switches_to_megatokens_past_a_million() -> None:
    assert gauge.gauge_label(1_240_000) == "🔴 1.2M rotar"


def test_context_tokens_sums_the_three_input_channels(tmp_path: Path) -> None:
    transcript = _write_transcript(
        tmp_path / "s.jsonl",
        [_assistant(input_tokens=4, cache_read=660_000, cache_creation=13_400)],
    )

    assert gauge.context_tokens(transcript, ClaudeCodeAdapter()) == 673_404


def test_context_tokens_reports_the_live_window_not_the_cumulative_spend(
    tmp_path: Path,
) -> None:
    """Every turn re-reads the whole window, so summing turns would report
    hundreds of millions. The gauge wants the last turn's window."""
    transcript = _write_transcript(
        tmp_path / "s.jsonl",
        [_assistant(cache_read=100_000), _assistant(cache_read=250_000)],
    )

    assert gauge.context_tokens(transcript, ClaudeCodeAdapter()) == 250_000


def test_context_tokens_skips_entries_that_carry_no_usage(tmp_path: Path) -> None:
    transcript = _write_transcript(
        tmp_path / "s.jsonl",
        [
            _assistant(cache_read=250_000),
            {"type": "user", "message": {"content": "hola"}},
            {"type": "assistant", "message": {"model": "claude-opus-5"}},
        ],
    )

    assert gauge.context_tokens(transcript, ClaudeCodeAdapter()) == 250_000


def test_context_tokens_survives_a_corrupt_line(tmp_path: Path) -> None:
    transcript = _write_transcript(
        tmp_path / "s.jsonl",
        [_assistant(cache_read=250_000), "{not json", _assistant(cache_read=310_000)],
    )

    assert gauge.context_tokens(transcript, ClaudeCodeAdapter()) == 310_000


def test_context_tokens_is_none_for_a_missing_transcript(tmp_path: Path) -> None:
    assert gauge.context_tokens(tmp_path / "absent.jsonl", ClaudeCodeAdapter()) is None


def test_context_tokens_is_none_when_no_usage_was_ever_recorded(tmp_path: Path) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [{"type": "user"}])

    assert gauge.context_tokens(transcript, ClaudeCodeAdapter()) is None


def _codex_usage(*, input_tokens: int, cached: int) -> dict[str, object]:
    """One Codex `token_usage_record`: its `input_tokens` already include the cache."""
    return {
        "timestamp": "2026-09-25T12:16:47.767Z",
        "type": "token_usage_record",
        "payload": {
            "response_id": f"resp_{input_tokens}",
            "usage": {
                "input_tokens": input_tokens,
                "cached_input_tokens": cached,
                "cache_write_input_tokens": 0,
                "output_tokens": 298,
            },
        },
    }


def test_context_tokens_reads_the_live_window_of_a_codex_rollout(tmp_path: Path) -> None:
    from lazy_harness.agents.codex import CodexAdapter

    transcript = _write_transcript(
        tmp_path / "rollout.jsonl",
        [
            _codex_usage(input_tokens=90_000, cached=88_000),
            _codex_usage(input_tokens=130_184, cached=128_128),
        ],
    )

    assert gauge.context_tokens(transcript, CodexAdapter()) == 130_184


def test_publish_command_targets_the_pane_under_a_dedicated_source() -> None:
    """A distinct --source keeps this metadata from colliding with the
    `herdr:claude` integration that owns lifecycle reporting."""
    cmd = gauge.publish_command("wS:p16", "🔴 673k rotar")

    assert cmd == [
        "herdr",
        "pane",
        "report-metadata",
        "wS:p16",
        "--source",
        "lh:ctx",
        "--display-agent",
        "🔴 673k rotar",
    ]


def test_clear_command_wipes_the_display_agent_under_the_same_source() -> None:
    """Clearing has to name the same --source that published, or Herdr keeps
    the stale label under the original owner."""
    cmd = gauge.clear_command("wS:p16")

    assert cmd == [
        "herdr",
        "pane",
        "report-metadata",
        "wS:p16",
        "--source",
        "lh:ctx",
        "--clear-display-agent",
    ]


def test_stamp_path_is_scoped_to_the_pane() -> None:
    """Two panes throttle independently, so the stamp cannot be shared."""
    assert gauge.stamp_path("wN:p1") != gauge.stamp_path("wP:p1")


def test_stamp_path_sanitises_the_pane_id_into_a_filename() -> None:
    """Herdr pane ids carry a colon, which has no business in a path segment."""
    stamp = gauge.stamp_path("wN:p1")

    assert ":" not in stamp.name
    assert "wN" in stamp.name and "p1" in stamp.name


def test_throttled_is_false_when_nothing_was_ever_published(tmp_path: Path) -> None:
    assert gauge.throttled(tmp_path / "absent.stamp", now=1_000.0) is False


def test_throttled_is_true_inside_the_window(tmp_path: Path) -> None:
    stamp = tmp_path / "s.stamp"
    stamp.write_text("1000.0", encoding="utf-8")

    assert gauge.throttled(stamp, now=1_000.0 + gauge.THROTTLE_SECS - 1) is True


def test_throttled_is_false_once_the_window_elapses(tmp_path: Path) -> None:
    stamp = tmp_path / "s.stamp"
    stamp.write_text("1000.0", encoding="utf-8")

    assert gauge.throttled(stamp, now=1_000.0 + gauge.THROTTLE_SECS) is False


def test_throttled_is_false_when_the_stamp_is_unreadable(tmp_path: Path) -> None:
    """A corrupt stamp must fail open — publishing once too often beats a pane
    that silently stops updating for the rest of the session."""
    stamp = tmp_path / "s.stamp"
    stamp.write_text("not a float", encoding="utf-8")

    assert gauge.throttled(stamp, now=1_000.0) is False


def test_throttled_ignores_a_stamp_dated_in_the_future(tmp_path: Path) -> None:
    """A clock change must not wedge the gauge shut until the future catches up."""
    stamp = tmp_path / "s.stamp"
    stamp.write_text("9000.0", encoding="utf-8")

    assert gauge.throttled(stamp, now=1_000.0) is False


def _run_main(
    monkeypatch: pytest.MonkeyPatch,
    payload: dict[str, object],
    *,
    env: dict[str, str],
    runner: object,
    now: float = 1_000.0,
) -> None:
    """Drive `main()` the way the runner does, from a Claude Code payload.

    The payload is translated through `ClaudeCodeAdapter.parse_hook_input` and
    `runner._canonical_event` rather than by building a `HookEvent` here, so the
    wire-name-to-canonical translation this hook branches on is exercised rather
    than assumed. A test that constructed `HookEvent(event="SessionEnd", ...)`
    by hand would keep passing against a hook comparing against wire names —
    which is the one regression the migration of this hook had to rule out.
    """
    from lazy_harness.agents.base import HookDecision
    from lazy_harness.agents.claude_code import ClaudeCodeAdapter
    from lazy_harness.hooks.runner import _canonical_event

    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(gauge.subprocess, "run", runner)
    monkeypatch.setattr(gauge.time, "time", lambda: now)

    adapter = ClaudeCodeAdapter()
    # `spec.event` is `None` for this hook, so a payload naming no event has
    # nothing to resolve to. `Stop` is what the pre-migration tests that omit
    # `hook_event_name` were exercising: neither special-cased branch.
    canonical = _canonical_event(adapter, payload, "session_stop")
    event = adapter.parse_hook_input(canonical, payload, profile="")

    assert gauge.main(event) == HookDecision()


def _recorder() -> tuple[list[list[str]], object]:
    calls: list[list[str]] = []

    def run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    return calls, run


def test_main_publishes_the_gauge_for_a_pane_inside_herdr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p16", "🔴 673k rotar")]


def test_main_is_a_no_op_outside_herdr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == []


def test_main_is_a_no_op_without_a_pane_to_publish_onto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_ENV": "1"},
        runner=runner,
    )

    assert calls == []


def test_main_clears_the_gauge_when_the_transcript_records_no_usage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No datum means no gauge. Leaving the previous label up would attribute
    another session's window to this one."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [{"type": "user"}])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.clear_command("wS:p16")]


def test_main_clears_the_gauge_when_the_payload_carries_no_transcript(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.clear_command("wS:p16")]


def test_main_clears_the_gauge_when_a_fresh_session_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Panes outlive the sessions inside them. A startup whose transcript does
    not exist yet must wipe the label the previous session left behind, rather
    than let it stand until the first Stop."""
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {
            "hook_event_name": "SessionStart",
            "source": "startup",
            "transcript_path": str(tmp_path / "not-written-yet.jsonl"),
        },
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.clear_command("wS:p16")]


def test_main_republishes_the_window_when_a_session_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A resume inherits a real window, so the gauge is known before the first
    Stop and there is no reason to blank it."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=229_000)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {
            "hook_event_name": "SessionStart",
            "source": "resume",
            "transcript_path": str(transcript),
        },
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p16", "🟡 229k")]


def test_main_clears_the_gauge_when_the_session_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The window dies with the session; the pane does not. Without this the
    label survives into whatever runs in the pane next."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"hook_event_name": "SessionEnd", "transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.clear_command("wS:p16")]


def test_main_publishes_on_post_tool_use_when_nothing_was_published_yet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Context grows inside a turn, and Stop only fires between turns. Without a
    mid-turn source a long turn publishes nothing at all."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p16", "🟡 340k")]


def test_main_skips_post_tool_use_inside_the_throttle_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    payload = {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)}
    env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"}

    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0)
    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0 + 1)

    assert calls == [gauge.publish_command("wS:p16", "🟡 340k")]


def test_main_publishes_again_on_post_tool_use_once_the_window_elapses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    payload = {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)}
    env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"}

    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0)
    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0 + gauge.THROTTLE_SECS)

    assert len(calls) == 2


def test_main_does_not_read_the_transcript_when_throttled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The throttle has to precede the transcript read, not follow it. This hook
    runs on every tool call, so the skipped path must do no work at all."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    payload = {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)}
    env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"}

    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0)

    def explode(path: Path) -> None:
        raise AssertionError("transcript read on the throttled path")

    monkeypatch.setattr(gauge, "context_tokens", explode)
    _run_main(monkeypatch, payload, env=env, runner=runner, now=1_000.0 + 1)

    assert len(calls) == 1


def test_main_publishes_on_stop_even_inside_the_throttle_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """End of turn is the authoritative reading; a mid-turn sample must never
    suppress it, or the pane keeps a stale number until the next turn."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"}

    _run_main(
        monkeypatch,
        {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)},
        env=env,
        runner=runner,
        now=1_000.0,
    )
    _run_main(
        monkeypatch,
        {"hook_event_name": "Stop", "transcript_path": str(transcript)},
        env=env,
        runner=runner,
        now=1_000.0 + 1,
    )

    assert len(calls) == 2


def test_main_clears_on_session_end_even_inside_the_throttle_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"}

    _run_main(
        monkeypatch,
        {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)},
        env=env,
        runner=runner,
        now=1_000.0,
    )
    _run_main(
        monkeypatch,
        {"hook_event_name": "SessionEnd", "transcript_path": str(transcript)},
        env=env,
        runner=runner,
        now=1_000.0 + 1,
    )

    assert calls[-1] == gauge.clear_command("wS:p16")


def test_main_throttles_each_pane_independently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=340_000)])
    calls, runner = _recorder()
    payload = {"hook_event_name": "PostToolUse", "transcript_path": str(transcript)}

    _run_main(
        monkeypatch,
        payload,
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=runner,
        now=1_000.0,
    )
    _run_main(
        monkeypatch,
        payload,
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p17"},
        runner=runner,
        now=1_000.0 + 1,
    )

    assert len(calls) == 2


def test_main_is_a_no_op_on_session_end_outside_herdr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The environment guards precede the event dispatch, so a teardown outside
    Herdr still shells out to nothing."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        {"hook_event_name": "SessionEnd", "transcript_path": str(transcript)},
        env={"HERDR_PANE_ID": "wS:p16"},
        runner=runner,
    )

    assert calls == []


def test_main_exits_zero_when_the_herdr_binary_is_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unhandled OSError here would escape into the Stop chain and take the
    agent's turn down with it."""
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])

    def explode(cmd: list[str], **kwargs: object) -> None:
        raise OSError("herdr: command not found")

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=explode,
    )


def test_main_exits_zero_when_herdr_hangs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=673_400)])

    def stall(cmd: list[str], **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd, 5)

    _run_main(
        monkeypatch,
        {"transcript_path": str(transcript)},
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p16"},
        runner=stall,
    )


def test_main_publishes_the_gauge_for_a_codex_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A Codex rollout is not a Claude transcript: read through the Claude shape it
    reports no usage at all, and the gauge retracts on every turn instead of
    publishing. The reader has to be the one the profile's own agent declares.
    """
    from lazy_harness.agents.codex import CodexAdapter

    codex_dir = tmp_path / "codex-work"
    codex_dir.mkdir()
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        '[harness]\nversion = "1"\n\n[agent]\ntype = "claude-code"\n\n'
        '[profiles]\ndefault = "work"\n\n'
        f'[profiles.work]\nconfig_dir = "{codex_dir}"\nroots = ["~"]\nagent = "codex"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr("lazy_harness.core.paths.config_file", lambda: cfg)
    monkeypatch.setenv("HERDR_ENV", "1")
    monkeypatch.setenv("HERDR_PANE_ID", "wS:p7")
    monkeypatch.setattr(gauge.time, "time", lambda: 1_000.0)
    calls, runner = _recorder()
    monkeypatch.setattr(gauge.subprocess, "run", runner)
    transcript = _write_transcript(
        tmp_path / "rollout.jsonl", [_codex_usage(input_tokens=130_184, cached=128_128)]
    )

    event = CodexAdapter().parse_hook_input(
        "session_stop",
        {"hook_event_name": "Stop", "transcript_path": str(transcript)},
        profile="work",
    )
    gauge.main(event)

    assert calls == [gauge.publish_command("wS:p7", "🟢 130k")]


# --- window-aware thresholds ------------------------------------------------


def _payload_with_window(transcript: Path, window: object) -> dict[str, object]:
    return {
        "hook_event_name": "Stop",
        "transcript_path": str(transcript),
        "context_window": {"context_window_size": window},
    }


def test_thresholds_without_a_window_are_the_absolute_defaults() -> None:
    assert gauge.thresholds(None) == (gauge.WARN_TOKENS, gauge.ROTATE_TOKENS)


def test_thresholds_for_a_one_million_window_keep_the_rotate_line_and_move_warn_up() -> None:
    warn, rotate = gauge.thresholds(1_000_000)

    assert rotate == gauge.ROTATE_TOKENS
    assert warn > gauge.WARN_TOKENS


def test_thresholds_scale_down_for_a_two_hundred_k_window() -> None:
    warn, rotate = gauge.thresholds(200_000)

    assert (warn, rotate) == (60_000, 80_000)


def test_gauge_label_is_green_at_two_hundred_k_inside_a_one_million_window() -> None:
    assert gauge.gauge_label(200_000, 1_000_000) == "🟢 200k"


def test_gauge_label_is_red_at_eighty_k_inside_a_two_hundred_k_window() -> None:
    assert gauge.gauge_label(80_000, 200_000) == "🔴 80k rotar"


def test_gauge_label_without_a_window_keeps_the_absolute_behaviour() -> None:
    assert gauge.gauge_label(200_000) == "🟡 200k"
    assert gauge.gauge_label(200_000, None) == "🟡 200k"


def test_main_does_not_warn_at_two_hundred_k_when_the_payload_says_one_million(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=250_000)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        _payload_with_window(transcript, 1_000_000),
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p1"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p1", "🟢 250k")]


def test_main_turns_red_early_for_a_two_hundred_k_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=90_000)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        _payload_with_window(transcript, 200_000),
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p2"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p2", "🔴 90k rotar")]


@pytest.mark.parametrize("bad", [None, "1000000", [1], -1, 0])
def test_main_falls_back_to_absolute_thresholds_on_a_malformed_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad: object
) -> None:
    transcript = _write_transcript(tmp_path / "s.jsonl", [_assistant(cache_read=250_000)])
    calls, runner = _recorder()

    _run_main(
        monkeypatch,
        _payload_with_window(transcript, bad),
        env={"HERDR_ENV": "1", "HERDR_PANE_ID": "wS:p3"},
        runner=runner,
    )

    assert calls == [gauge.publish_command("wS:p3", "🟡 250k")]
