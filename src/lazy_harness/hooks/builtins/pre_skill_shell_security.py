"""PreSkillShellCommand security hook: the Bash denylist on a skill's inline shell.

Claude Code 2.1.332+ runs a skill's or command's inline shell blocks without
firing `PreToolUse`, so `pre-tool-use-security` never saw them. The payload
names `Bash` and carries `tool_input.command` (probe recorded in
`specs/designs/claude-code-evidence.md`), which the adapter already parses into
`Operation.RUN_COMMAND`; the judgement is the Bash guard's own `main`.

A module of its own rather than a second registry name for
`pre_tool_use_security`: `loader.builtin_name_from_command` recognises a legacy
`python <path>/<module>.py` command by its file name, and two names sharing one
file would make that lookup ambiguous and the legacy entry unowned.
"""

from __future__ import annotations

from lazy_harness.hooks.builtins.pre_tool_use_security import main

# Narrower than the Bash guard's own set: every observed payload names `Bash`.
INSPECTED_TOOLS: frozenset[str] = frozenset({"Bash"})

__all__ = ["INSPECTED_TOOLS", "main"]
