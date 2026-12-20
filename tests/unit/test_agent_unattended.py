"""The unattended axis — what each adapter answers, and the two refusals.

`lh run --unattended` asks the agent to deny a tool call that would wait on a
permission prompt instead of waiting, so a pane nobody watches cannot park on
one. Evidence: `specs/designs/claude-code-deny-instead-of-prompting-evidence.md`.

Same rule as `Bypass`: `None` is an answer, never a fallback. An agent with no
measured equivalent says so, and the launch is refused rather than started in a
mode that would still block on a prompt.
"""

from __future__ import annotations

import json

import pytest

from lazy_harness.agents.base import (
    UnattendedConflictError,
    UnattendedUnsupportedError,
    unattended_argv_or_raise,
)
from lazy_harness.agents.registry import get_agent


def test_claude_unattended_is_the_deny_instead_of_prompting_setting() -> None:
    """Probed on 2.1.353: inline JSON through `--settings` denies the would-be
    prompt and the turn continues, interactive and `-p`, merged with every
    other settings source (evidence §1–§3)."""
    argv = get_agent("claude-code").unattended_argv()

    assert argv is not None
    assert argv[0] == "--settings"
    assert json.loads(argv[1]) == {"permissions": {"denyInsteadOfPrompting": True}}
    assert len(argv) == 2


@pytest.mark.parametrize("agent_type", ["codex", "copilot", "null"])
def test_agents_without_a_measured_equivalent_declare_none(agent_type: str) -> None:
    """Codex's `approval_policy="never"` reads like an equivalent and was never
    probed for this meaning; reading one off a help page is the guess the
    evidence discipline exists to stop."""
    assert get_agent(agent_type).unattended_argv() is None


def test_the_refusal_names_the_agent() -> None:
    """Exercised through the shipped sentinel, asserted on the attribute."""
    with pytest.raises(UnattendedUnsupportedError) as caught:
        unattended_argv_or_raise(get_agent("null"), [])

    assert caught.value.agent == "null"
    assert "null" in str(caught.value)


def test_the_helper_returns_the_flags_when_supported() -> None:
    adapter = get_agent("claude-code")
    assert unattended_argv_or_raise(adapter, []) == adapter.unattended_argv()


@pytest.mark.parametrize(
    "forwarded",
    [
        ["--settings", "/tmp/mine.json"],
        ["--model", "opus", "--settings={}"],
    ],
)
def test_a_forwarded_settings_flag_is_refused(forwarded: list[str]) -> None:
    """Repeated `--settings` do not merge: the last wins and the other is
    dropped without a warning (evidence §5). Either order loses one of them
    silently, so the combination is an error naming the flag."""
    with pytest.raises(UnattendedConflictError) as caught:
        unattended_argv_or_raise(get_agent("claude-code"), forwarded)

    assert caught.value.agent == "claude-code"
    assert caught.value.flag == "--settings"
    assert "denyInsteadOfPrompting" in str(caught.value)


@pytest.mark.parametrize(
    "forwarded",
    [
        ["--setting-sources", "user"],
        ["please read --settings in the docs"],
        ["--settingsx"],
    ],
)
def test_only_the_exact_flag_conflicts(forwarded: list[str]) -> None:
    """A neighbouring flag, a prompt that mentions the word, or a longer token
    is not the flag; refusing them would make the axis unusable for nothing."""
    adapter = get_agent("claude-code")
    assert unattended_argv_or_raise(adapter, forwarded) == adapter.unattended_argv()


@pytest.mark.parametrize("agent_type", ["claude-code", "codex", "copilot", "null"])
def test_every_adapter_answers_without_raising(agent_type: str) -> None:
    result = get_agent(agent_type).unattended_argv()
    assert result is None or (isinstance(result, list) and all(isinstance(f, str) for f in result))
