# ADR-073: An unattended launch is a declared intent, not a forwarded setting

**Status:** accepted
**Date:** 2026-12-20
**Supersedes:** —
**Superseded by:** —
**Related:** ADR-049 (permission bypass as a declared intent), ADR-004 (agent adapter pattern)

## Context

Delegated workers run as `lh run --agent claude --bypass=enable -- [--model m]
"<task>"` in terminal panes that nobody watches continuously. A tool call that
needs a permission prompt parks such a pane until someone notices it; the unit
makes no progress and reports nothing.

Claude Code 2.1.319 added `permissions.denyInsteadOfPrompting`: a tool call
that would wait on a permission prompt is denied, and the turn continues. The
probe in `specs/designs/claude-code-deny-instead-of-prompting-evidence.md`
measured it on 2.1.353:

- Interactively the prompt that parks the pane without the setting (i1) is
  replaced by a denial, and the turn completes (i2), also on the exact
  `--allow-dangerously-skip-permissions` launch line (i3). `AskUserQuestion`
  is not offered to the model at all with it on (i4, i5).
- Passed as inline JSON through `--settings`, it **merges** with the profile's
  and the project's settings: allow and ask rules and `defaultMode` all still
  apply (p9, p10, p17, p18).
- It does not narrow auto mode: a call the classifier approves still runs
  (p11, p13). It only replaces the prompts auto mode would still show.
- Repeated `--settings` flags do **not** merge. The last one wins and the
  earlier one is dropped without a warning, in either order (p14, p15).

ADR-049 §3 called `--bypass` "deliberately one axis and not a general argv
translation layer". This is a second axis, and it is added on the same terms
rather than by widening the first.

## Decision

### 1. A flag, expanded by the adapter

`lh run --unattended` asks the resolved profile's adapter for
`unattended_argv() -> list[str] | None` and inserts the result after the
`--bypass` expansion and before the user's own arguments. Without the flag the
argv is byte-identical to before.

It is not a `Bypass` level. Bypass is ordered by how much it **grants**;
unattended grants nothing — it turns a wait into a denial and leaves every
permission rule and mode as it was. Folding it into the bypass enum would put a
narrowing request on an axis whose every step is a widening one.

### 2. Claude Code — evidence `[run]`

| Agent | `unattended_argv()` |
|---|---|
| Claude Code | `["--settings", '{"permissions": {"denyInsteadOfPrompting": true}}']` |
| Codex | `None` |
| Copilot | `None` |

Inline JSON rather than a file, so nothing has to exist on disk for the launch
to mean what it says. Codex's `-a never` / `approval_policy="never"` reads like
an equivalent and was never probed for this meaning — the `codex exec` probes
behind ADR-049 §5 cannot pass `-a`, and on them `approval_policy="never"` ran no
command at all — so it is `None` until an interactive probe backs a row.
Copilot has no measured permission flag of any kind.

### 3. `None` is an error, and so is a collision

`unattended_argv_or_raise` turns `None` into `UnattendedUnsupportedError`
(attribute `agent`); `lh run` exits 1 and forwards nothing. Launching anyway
would start exactly the session that can park on a prompt.

Every long flag the expansion emits is claimed exclusively. A forwarded copy —
its own token, or `--flag=value` — raises `UnattendedConflictError` (attributes
`agent`, `flag`), and the message gives the user the value to add to their own
`--settings`. Merging the two JSON documents was rejected: a forwarded
`--settings` may be a path or a JSON string, and deep-merging the user's
permissions with ours is a second settings loader in front of the agent's own.
The check is derived from the expansion itself, so `lh run` never learns that
the Claude flag is spelled `--settings`. Neighbouring flags (`--setting-sources`)
and prompt text containing the word are not the flag and pass.

## Consequences

- The orchestrator's launch line becomes `lh run --agent claude --bypass=enable
  --unattended -- [--model m] "<task>"`. A denied call surfaces in the pane and
  in the transcript as a denial the model reports, instead of an open prompt.
- On a Codex or Copilot profile `--unattended` fails loudly rather than
  starting a session that would still prompt.
- A worker that forwards its own `--settings` cannot also use `--unattended`;
  it adds `"denyInsteadOfPrompting": true` to its own settings instead.
- Requires Claude Code 2.1.319 or later. What an older binary does with the
  unknown key was not probed.
- Not measured, and so not promised: the workspace-trust dialog, plan-mode exit
  approval, and whether auto mode falls back to a prompt after repeated
  classifier blocks.

## Alternatives considered

**`--permission-prompts none`.** Its help text scopes it to `--print`, and
`lh run` performs an interactive launch.

**`--permission-mode dontAsk`.** It replaces the session's permission mode, so
it would switch a profile running in auto mode out of it instead of only
removing the prompts.

**A fourth `Bypass` level.** Rejected in §1: the bypass levels are ordered by
how much they give away, and this gives nothing away.
