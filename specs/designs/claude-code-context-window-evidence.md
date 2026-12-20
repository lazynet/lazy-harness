# Claude Code hook payload: `model` and `context_window` — evidence

Probed against the installed binary (`claude --version` 2.1.353) with a throwaway
settings file (`--settings`, `--setting-sources project`), one command hook per
event that dumps stdin verbatim, prompt `run: echo hi` with `--allowedTools Bash`.
Changelog entry: 2.1.345, "Added `model` and `context_window.context_window_size`
to what tool, permission and Stop hooks receive".

## Raw payload excerpts (key path and type)

| model flag | event | `model` | `context_window` |
| --- | --- | --- | --- |
| `sonnet` | PostToolUse | `claude-sonnet-5-5` | `{"context_window_size": 1000000}` |
| `sonnet` | Stop | `claude-sonnet-5-5` | `{"context_window_size": 1000000}` |
| `sonnet[1m]` | PostToolUse, Stop | `claude-sonnet-5-5` | `{"context_window_size": 1000000}` |
| `haiku` | PostToolUse, Stop | `claude-haiku-5-5` | `{"context_window_size": 1000000}` |
| `claude-haiku-4-5` | PostToolUse | `claude-haiku-4-5` | `{"context_window_size": 200000}` |
| `claude-haiku-4-5` | Stop | `claude-haiku-4-5` | `{"context_window_size": 200000}` |

- `context_window.context_window_size` is a JSON **integer**, top-level object `context_window`.
- Top-level keys of PostToolUse: `context_window, cwd, duration_ms, effort, hook_event_name, model, permission_mode, prompt_id, session_id, tool_input, tool_name, tool_response, tool_use_id, transcript_path`.
- Top-level keys of Stop: `background_tasks, context_window, cwd, effort, hook_event_name, last_assistant_message, model, permission_mode, prompt_id, session_crons, session_id, stop_hook_active, transcript_path`.
- **SessionStart carries neither**: `cwd, hook_event_name, session_id, source, transcript_path`. SessionEnd was not probed; the changelog does not list it either, so the gauge treats it as absent.
- Both 200k and 1M windows were observed; the `[1m]` suffix on the flag made no difference for the current model, which is already 1M.
