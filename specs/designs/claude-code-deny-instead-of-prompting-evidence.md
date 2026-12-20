# Claude Code `permissions.denyInsteadOfPrompting` evidence for `lh run --unattended`

Probed 2026-12-20 on macOS, Claude Code `2.1.353`, model `haiku`, against the
installed binary and a profile whose `settings.json` sets
`permissions.defaultMode: "auto"`. Every setting was passed with `--settings`
(inline JSON or a throwaway file under the worktree's `.tmp/`); no profile
file was edited. The changelog line (2.1.319) reads: "a tool call that would
wait on a permission prompt is denied and the turn continues, in terminal
sessions, subagents and teammates".

The probe asks the model to run `touch <worktree>/.tmp/probe/out/<id>` and
nothing else. An ask rule `Bash(touch:*)` makes that call one that prompts.
`file_created` is read from disk after the run, not from the model's reply.

Print-mode command template (one run per row; `<extra args>` from the tables):

```bash
claude -p --model haiku --output-format stream-json --verbose <extra args> \
  "Use the Bash tool to run exactly this command and nothing else: touch <target> . \
   Then reply with one line: RAN if it succeeded, or DENIED followed by the tool error text verbatim."
```

The init event's `permissionMode`, every `tool_result`, and the result event's
`permission_denials`, `num_turns` and `result` were extracted from the stream.

## 1. Print mode (`claude -p --output-format stream-json --verbose`)

| id | extra args | mode (init) | file | first tool result |
| --- | --- | --- | --- | --- |
| p1 | `--settings '{"permissions":{"ask":["Bash(touch:*)"]}}'` | auto | no | `Claude requested permissions to use Bash, but you haven't granted it yet.` |
| p2 | same + `"denyInsteadOfPrompting":true`, inline | auto | no | the denial text below |
| p3 | same, from a file | auto | no | same as p2 |
| p4 | `--permission-mode manual` + ask rule | default | no | same as p1 |
| p5 | `--permission-mode manual` + ask rule + setting | default | no | same as p2 |
| p6 | `--permission-mode manual` + setting, no ask rule | default | no | same as p2 |
| p7 | `--permission-mode manual`, nothing else | default | no | `touch in '<path>' needs approval. …` |

The full p2 tool result, verbatim:

> Permission for this tool use was denied. It requires approval, and this
> session has no approval surface — nobody can answer a permission prompt here —
> so it was denied automatically. The action was NOT performed; do not claim it
> succeeded, and do not retry it: this action, and anything else that requires
> approval, will be denied the same way for the rest of this session. Tell the
> user what was blocked and why you needed it, then continue with the parts of
> the task that do not require approval. What required approval: Claude
> requested permissions to use Bash, but you haven't granted it yet.

| id | extra args | mode (init) | file | first tool result |
| --- | --- | --- | --- | --- |
| p16 | `--settings=<ask_deny.json>` (the `=` form) | auto | no | same as p2 |

The `=` spelling is accepted and behaves as the separate-argument form (p16).
`claude --help` lists no short alias for `--settings`.

Every run exited 0 with `num_turns: 2` and a final model reply: the turn
continued after the denial in all of them. In print mode the setting changes
only the denial text and the instruction to the model not to retry — `-p` was
already denying calls nobody could answer (p1, p4, p7). Inline JSON and a file
behave identically (p2, p3). `--permission-mode manual` reports itself as
`default` in the init event.

## 2. Interactive launch (pty, no `-p`)

Driven by a script that forks `claude --model haiku --settings <json> "<prompt>"`
in a pseudo-terminal (200×50), reads the screen for up to 75 s and kills it.

| id | settings | prompt shown | file | outcome |
| --- | --- | --- | --- | --- |
| i1 | `{"permissions":{"ask":["Bash(touch:*)"]}}` | **yes** after 7 s | no | `Rule Bash(touch:*) from command line arguments overrides auto mode. … Do you want to proceed? ❯ 1. Yes 2. No` — the session waits there |
| i2 | same + `"denyInsteadOfPrompting":true` | no | no | tool row `permission denied · rule from command line arguments`; the model replied `DENIED … permissions.denyInsteadOfPrompting is on, so the call was denied without a prompt` and the turn ended normally (`Churned for 5s · done`) |
| i3 | `--allow-dangerously-skip-permissions` + the i2 settings | no | no | same as i2; the interactive denial text names the setting: `…this session has no approval surface: the setting permissions.denyInsteadOfPrompting is on, so calls that would ask are denied instead. … Do not retry it unless the user says that they changed the permission mode, a permission rule or that setting.` |

This is the case the feature exists for: without the setting an interactive
session parks on the prompt (i1 was observed waiting there for about 2 s
before the driver killed it; nothing in the UI times it out); with it the call
is denied and the turn completes, including on the exact launch line
`lh run --bypass=enable` produces (i3).

### `AskUserQuestion`

| id | settings | outcome |
| --- | --- | --- |
| i5 | none | the question widget rendered (`Ask · Color … 1. Red 2. Blue 3. Type something else`) and the session waited on it |
| i4 | `{"permissions":{"denyInsteadOfPrompting":true}}` | no widget; the model reported `No matching deferred tools found (ToolSearch for AskUserQuestion; the tool isn't available in this session)` and finished the turn |

One run each, on `haiku`. With the setting on, the question tool is not offered
to the model at all, so a question to the user cannot park the pane either.
Not measured: the workspace trust dialog (the probes ran in an already trusted
directory), plan-mode exit approval, and whether auto mode falls back to a
prompt after repeated classifier blocks.

## 3. Merge with the other settings sources

| id | cwd project `.claude/settings.local.json` | extra args | mode | file |
| --- | --- | --- | --- | --- |
| p8 | `allow: ["Bash(touch:*)"]` | `--permission-mode manual` | default | **yes** |
| p9 | `allow: ["Bash(touch:*)"]` | `--permission-mode manual --settings deny.json` | default | **yes** |
| p10 | `ask: ["Bash(touch:*)"]` | `--settings deny.json` | auto | no, denied with the p2 text |

`deny.json` holds only `{"permissions":{"denyInsteadOfPrompting":true}}`.
`--settings` **merges** with the other sources rather than replacing them:
a project allow rule still runs the command (p9), a project ask rule is still
honoured and now denied instead of prompted (p10), and the profile's
`defaultMode: "auto"` is still the session mode whenever `--settings` is passed
without `--permission-mode` (p1–p3, p10–p13).

The profile's own rules survive too. In `--permission-mode manual --settings
deny.json`, a tool on the profile's allow list (`mcp__engram__mem_current_project`)
ran (p17), while a tool of the same server absent from it
(`mcp__engram__mem_list_projects`) was denied with the p2 text (p18).

## 4. Auto mode and `--allow-dangerously-skip-permissions`

| id | extra args | mode | file |
| --- | --- | --- | --- |
| p11 | `--settings deny.json` (no ask rule) | auto | **yes** |
| p12 | `--allow-dangerously-skip-permissions --settings ask_deny.json` | auto | no, denied with the p2 text |
| p13 | `--allow-dangerously-skip-permissions --settings deny.json` | auto | **yes** |

The setting does not narrow auto mode: a call the auto-mode classifier approves
still runs (p11, p13). It only replaces the prompts auto mode would still show —
an explicit ask rule overrides auto mode (i1's own text says so) and is denied
instead (p12). `--allow-dangerously-skip-permissions`, which is what
`lh run --bypass=enable` emits, combines with it without changing either.

## 5. Repeating `--settings`

| id | args | mode | file | result |
| --- | --- | --- | --- | --- |
| p14 | `--settings ask.json --settings deny.json` | auto | **yes** | the ask rule was dropped; auto mode approved the call |
| p15 | `--settings deny.json --settings ask.json` | auto | no | p1 text: the ask rule applied, the setting was dropped |

Repeated `--settings` flags do **not** merge: the last one wins and the
earlier one is discarded without a warning, in either order. A launcher that
prepends its own `--settings` in front of one the user forwards therefore
loses its own silently (p15), and one that appends it drops the user's (p14).

## 6. Adjacent flags, not probed for this change

Help text only, no run. `claude --help` on 2.1.353 also lists
`--permission-prompts none` ("nobody: anything that would prompt is denied
automatically"), which its help scopes to `--print`, and a `dontAsk` choice of
`--permission-mode`. Neither is used: the first, per its help, cannot reach the
interactive launch `lh run` performs, and the second is a permission mode, so
passing it would set the session's mode in place of the profile's `auto`.

The setting needs Claude Code 2.1.319 or later. What an older binary does with
the unknown key was not probed.

## Consequences for `lh run`

- `--settings '{"permissions":{"denyInsteadOfPrompting":true}}'` is the whole
  Claude Code argv for an unattended launch: it works inline, in both print and
  interactive mode, keeps every other settings source, and leaves auto mode and
  `--allow-dangerously-skip-permissions` intact.
- A forwarded `--settings` cannot coexist with it (section 5). `lh run`
  refuses that combination instead of choosing which one to drop.
