"""Hook events Claude Code added between 2.1.328 and 2.1.335.

Every expectation here comes from the probe recorded in
`specs/designs/claude-code-evidence.md` § "Hook events added in
2.1.328–2.1.335", not from the changelog: verdicts are declared only where a
refusal was observed being honoured.
"""

from __future__ import annotations

import json

import pytest

from lazy_harness.agents.base import HookDecision, HookEntry, Operation, Verdict
from lazy_harness.agents.claude_code import ClaudeCodeAdapter

# The PreSkillShellCommand payload captured from 2.1.353, paths shortened.
SKILL_SHELL_PAYLOAD = {
    "session_id": "077ef55b-7195-4c35-b7e7-353b1182c5db",
    "transcript_path": "/tmp/proj/077ef55b.jsonl",
    "cwd": "/tmp/proj",
    "prompt_id": "d79fab54-d524-4708-b60a-2df93f9818a5",
    "permission_mode": "default",
    "effort": {"level": "medium"},
    "model": "claude-haiku-5-5",
    "context_window": {"context_window_size": 1000000},
    "hook_event_name": "PreSkillShellCommand",
    "tool_name": "Bash",
    "tool_input": {"command": "echo CMD_INLINE_OK"},
    "tool_use_id": "3bd900b6-e090-422f-bda6-21b4a2fe17bf:inner:preamble-0",
    "command_name": "probecmd",
    "command_source": "projectSettings",
    "invoked_by": "user",
}


@pytest.mark.parametrize(
    ("canonical", "native"),
    [
        ("pre_skill_shell_command", "PreSkillShellCommand"),
        ("subagent_stop", "SubagentStop"),
        ("post_tool_batch", "PostToolBatch"),
        ("interrupt", "Interrupt"),
    ],
)
def test_each_observed_event_maps_to_its_native_name(canonical: str, native: str) -> None:
    assert ClaudeCodeAdapter().hook_events()[canonical].native_name == native


def test_permission_denied_is_absent_until_a_run_shows_it_firing() -> None:
    """Five probe conditions never fired it; an absent key says "not delivered"."""
    natives = {s.native_name for s in ClaudeCodeAdapter().hook_events().values()}
    assert "PermissionDenied" not in natives


@pytest.mark.parametrize(
    ("canonical", "verdicts"),
    [
        ("pre_skill_shell_command", frozenset({Verdict.DENY})),
        ("subagent_stop", frozenset({Verdict.BLOCK})),
        # `decision: block` halts the turn there — not what BLOCK means.
        ("post_tool_batch", frozenset()),
        ("interrupt", frozenset()),
    ],
)
def test_verdicts_are_the_observed_ones(canonical: str, verdicts: frozenset[Verdict]) -> None:
    assert ClaudeCodeAdapter().hook_events()[canonical].verdicts == verdicts


def test_skill_shell_payload_parses_to_a_command() -> None:
    event = ClaudeCodeAdapter().parse_hook_input(
        "pre_skill_shell_command", SKILL_SHELL_PAYLOAD, profile="p"
    )

    assert event.tool is not None
    assert event.tool.operation is Operation.RUN_COMMAND
    assert event.tool.command == "echo CMD_INLINE_OK"


def test_a_skill_shell_deny_is_stderr_and_exit_2() -> None:
    adapter = ClaudeCodeAdapter()
    event = adapter.parse_hook_input("pre_skill_shell_command", SKILL_SHELL_PAYLOAD, profile="p")

    out = adapter.format_hook_output(event, HookDecision(verdict=Verdict.DENY, reason="no\n"))

    assert (out.exit_code, out.stderr) == (2, "no\n")


def test_a_subagent_stop_block_is_the_decision_json() -> None:
    adapter = ClaudeCodeAdapter()
    event = adapter.parse_hook_input(
        "subagent_stop", {"hook_event_name": "SubagentStop"}, profile="p"
    )

    out = adapter.format_hook_output(event, HookDecision(verdict=Verdict.BLOCK, reason="go on"))

    assert out.exit_code == 0
    assert json.loads(out.stdout or "") == {"decision": "block", "reason": "go on"}


def test_a_post_tool_batch_block_is_refused() -> None:
    adapter = ClaudeCodeAdapter()
    event = adapter.parse_hook_input(
        "post_tool_batch", {"hook_event_name": "PostToolBatch"}, profile="p"
    )

    with pytest.raises(ValueError, match="'post_tool_batch'"):
        adapter.format_hook_output(event, HookDecision(verdict=Verdict.BLOCK, reason="x"))


def test_generated_skill_shell_entry_keeps_on_failure_block() -> None:
    result = ClaudeCodeAdapter()._generate_hook_config(
        {"pre_skill_shell_command": [HookEntry(command="guard", matcher="Bash", blocking=True)]}
    )

    assert result["PreSkillShellCommand"] == [
        {
            "matcher": "Bash",
            "hooks": [{"type": "command", "command": "guard", "onFailure": "block"}],
        }
    ]


def test_tool_gate_argv_carries_a_skill_shell_guard() -> None:
    """`lh exec` gates on DENY events; a skill's inline shell is one."""
    argv = ClaudeCodeAdapter().tool_gate_argv(
        {"pre_skill_shell_command": [HookEntry(command="guard", matcher="Bash", blocking=True)]}
    )

    assert argv[0] == "--settings"
    assert "PreSkillShellCommand" in json.loads(argv[1])["hooks"]
