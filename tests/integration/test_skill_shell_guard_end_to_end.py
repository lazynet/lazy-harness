"""The security guard on a skill's inline shell, driven through the shipped runner.

Claude Code 2.1.332+ runs a skill's or command's ``!`cmd` `` blocks without
firing `PreToolUse` (probe in `specs/designs/claude-code-evidence.md` § "Hook
events added in 2.1.328–2.1.335"), so the Bash denylist never saw them. The
payloads below are the shape 2.1.353 was measured sending to
`PreSkillShellCommand`.

A blocking hook fails closed, so "a dangerous command exits 2" passes even when
the runner cannot resolve the event at all. The benign case and the rule's own
message in the deny are what prove the guard actually judged the command.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lazy_harness.agents.base import Operation
from lazy_harness.deploy.defaults import DEFAULT_HOOKS
from lazy_harness.hooks.loader import resolve_builtin_spec
from lazy_harness.hooks.runner import run_hook

PROFILE = "cc"
HOOK = "pre-skill-shell-security"


@pytest.fixture
def claude_profile(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    config_dir = tmp_path / "lh"
    config_dir.mkdir()
    agent_dir = tmp_path / "cc"
    (config_dir / "config.toml").write_text(
        "[harness]\n"
        'version = "1"\n\n'
        "[agent]\n"
        'type = "claude-code"\n\n'
        "[profiles]\n"
        f'default = "{PROFILE}"\n\n'
        f"[profiles.{PROFILE}]\n"
        f'config_dir = "{agent_dir}"\n'
        "roots = []\n\n"
        "[profiles.other]\n"
        f'config_dir = "{tmp_path / "other"}"\n'
        "roots = []\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LH_CONFIG_DIR", str(config_dir))
    return agent_dir


def _payload(command: object, **overrides: object) -> dict:
    payload: dict = {
        "session_id": "077ef55b-7195-4c35-b7e7-353b1182c5db",
        "cwd": "/tmp",
        "prompt_id": "d79fab54",
        "permission_mode": "default",
        "hook_event_name": "PreSkillShellCommand",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_use_id": "3bd900b6:inner:preamble-0",
        "command_name": "probecmd",
        "command_source": "projectSettings",
        "invoked_by": "user",
    }
    payload.update(overrides)
    return payload


def _run(payload: object) -> tuple[int, str | None, str]:
    out = run_hook(HOOK, profile=PROFILE, stdin_text=json.dumps(payload))
    return out.exit_code, out.stdout, out.stderr


def test_the_guard_is_on_by_default_at_the_skill_shell_event() -> None:
    assert DEFAULT_HOOKS["pre_skill_shell_command"] == [HOOK]


def test_the_guard_blocks_and_fails_closed_like_the_bash_guard() -> None:
    spec = resolve_builtin_spec(HOOK)
    bash = resolve_builtin_spec("pre-tool-use-security")
    assert spec is not None and bash is not None
    assert spec.blocking is True
    assert spec.event == "pre_skill_shell_command"
    assert spec.operations == frozenset({Operation.RUN_COMMAND})
    assert bash.blocking is True


def test_the_guard_matcher_is_bash() -> None:
    """Every observed payload names `Bash`; a narrower matcher drops them all."""
    spec = resolve_builtin_spec(HOOK)
    assert spec is not None
    assert spec.matcher_for("pre_skill_shell_command") == "Bash"


def test_a_benign_inline_command_passes_silently(claude_profile: Path) -> None:
    assert _run(_payload("echo CMD_INLINE_OK")) == (0, None, "")


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf /",
        # `$ARGUMENTS` is substituted before the hook sees the command.
        "echo ARG=hello; rm -rf ~",
        # One multi-line `!` block arrives as one command.
        "echo L1\nrm -rf /",
        "git push --force origin main",
        "cat ~/.ssh/id_rsa",
        "sudo rm -rf /",
        "bash -c 'rm -rf /'",
        "  rm   -rf   /",
        "echo ok && rm -fr /",
    ],
)
def test_a_dangerous_inline_command_is_denied_by_the_rule(
    claude_profile: Path, command: str
) -> None:
    code, _stdout, stderr = _run(_payload(command))

    assert code == 2
    assert "Blocked by lazy-harness" in stderr
    assert not stderr.startswith(f"{HOOK}:")


def test_the_block_is_logged_under_the_profiles_agent_dir(claude_profile: Path) -> None:
    _run(_payload("rm -rf /"))

    log = claude_profile / "logs" / "hooks.log"
    assert "blocked filesystem" in log.read_text(encoding="utf-8")


@pytest.mark.parametrize("tool_input", [None, 5, ["rm -rf /"], "rm -rf /"])
def test_a_tool_input_of_the_wrong_type_abstains(claude_profile: Path, tool_input: object) -> None:
    assert _run(_payload("x", tool_input=tool_input)) == (0, None, "")


@pytest.mark.parametrize("command", [None, 5, ["rm", "-rf", "/"]])
def test_a_command_of_the_wrong_type_never_crashes(claude_profile: Path, command: object) -> None:
    code, _stdout, stderr = _run(_payload(command))

    assert code in (0, 2)
    assert not stderr.startswith(f"{HOOK}:")


def test_a_payload_without_a_tool_abstains(claude_profile: Path) -> None:
    payload = _payload("rm -rf /")
    del payload["tool_name"]
    assert _run(payload) == (0, None, "")


@pytest.mark.parametrize("stdin", ["null", "5", "[]", '"x"', "{not json", ""])
def test_a_payload_that_is_not_an_object_refuses(claude_profile: Path, stdin: str) -> None:
    out = run_hook(HOOK, profile=PROFILE, stdin_text=stdin)

    assert out.exit_code == 2
    assert out.stderr.startswith(f"{HOOK}:")


def test_a_raising_policy_refuses(claude_profile: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom() -> None:
        raise OSError("policy unreadable")

    monkeypatch.setattr("lazy_harness.hooks.builtins.pre_tool_use_security._load_policy", boom)

    code, _stdout, stderr = _run(_payload("echo ok"))

    assert code == 2
    assert "Invalid security policy" in stderr


def test_a_crashing_guard_refuses(claude_profile: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("guard crashed")

    monkeypatch.setattr("lazy_harness.hooks.builtins.pre_tool_use_security.should_block", boom)

    code, _stdout, stderr = _run(_payload("echo ok"))

    assert code == 2
    assert stderr.startswith(f"{HOOK}:")


def test_a_fresh_deploy_wires_the_guard_and_stays_loadable(tmp_path: Path) -> None:
    """The generated document carries the entry, with the Bash guard's fail-closed
    switch, and still passes the detector for what Claude Code discards whole."""
    from lazy_harness.agents._settings_shape import fatal_hook_shape
    from lazy_harness.core.config import Config, HarnessConfig, ProfileEntry, ProfilesConfig
    from lazy_harness.deploy.engine import deploy_hooks

    profile_dir = tmp_path / "profile"
    cfg = Config(
        harness=HarnessConfig(version="1"),
        profiles=ProfilesConfig(
            default="personal",
            items={"personal": ProfileEntry(config_dir=str(profile_dir), roots=["~"])},
        ),
        hooks={},
    )

    deploy_hooks(cfg)

    document = json.loads((profile_dir / "settings.json").read_text())
    assert fatal_hook_shape(document) is None
    [group] = document["hooks"]["PreSkillShellCommand"]
    [handler] = group["hooks"]
    assert group["matcher"] == "Bash"
    assert handler["onFailure"] == "block"
    assert f" hook {HOOK} " in handler["command"]
    [bash] = [
        h
        for g in document["hooks"]["PreToolUse"]
        for h in g["hooks"]
        if " hook pre-tool-use-security " in h["command"]
    ]
    assert bash["onFailure"] == handler["onFailure"]
