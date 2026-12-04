# Herdr and `gh` evidence for `lh unit status`

Probed 2026-12-03 on macOS, `herdr 0.9.5`, `gh` against `lazynet/lazy-harness`.
Read-only: no pane, PR or branch was written. Feeds
[`2026-12-03-unit-receipt-and-supervisor-design.md`](2026-12-03-unit-receipt-and-supervisor-design.md).

## 1. `herdr agent get <target>`

Exit 0, JSON on stdout:

```json
{"id": "cli:agent:get",
 "result": {"type": "...", "agent": {"agent_status": "done", "pane_id": "wFW:p4", "...": "..."}}}
```

- Status path: `result.agent.agent_status`.
- Values observed live: `done`, `idle`. `working`, `blocked`, `unknown` are the
  ones `herdr agent wait` documents (orchestrate skill §5); not all were
  observable at probe time.
- `<target>` accepts a pane id (`wFW:p4`) or an agent name.
- Unknown target: exit 1, JSON on stdout
  `{"error":{"code":"agent_not_found","message":"agent target nonexistent-xyz not found"},"id":"cli:agent:get"}`.

## 2. `herdr agent read <target> --source recent --lines N`

- Exit 0, **plain text** on stdout (not JSON), oldest line first, newest last.
- `--source recent-unwrapped` gives the same content without soft wraps; it
  is what `orchestrate` §5 uses and what the banner rule reads.
- Unknown target: exit 1, the same `agent_not_found` JSON shape as `get`
  (`"id":"cli:agent:read"`).

### Pane text markers (Claude Code TUI, read through herdr)

| Line prefix | Meaning |
|---|---|
| `❯ <text>` | a prompt submitted to the agent |
| `❯` (empty, last block) | the idle input box |
| `⏺ ` | assistant message |
| `✻ <verb> for Ns · done <time>` | turn finished |
| `  ⎿ ` | tool/attachment output |

A non-empty `❯ ` line is the marker that a newer prompt was submitted.

## 3. Limit banners

**No live pane sample was available.** All transcripts under `~/.claude-lazy`
and `~/.claude-flex` were searched for API error messages containing "limit":
the only one is `Login reached its time limit · Please run /login` (×3), a
different condition.

The strings come from the installed binaries instead (`strings`, 2026-12-03):

- Claude Code 2.1.336: `You've hit your ${name}` and `You've hit your ${name}.
  It resets ${time}.`, with limit names including `5-hour limit`, `session`,
  `weekly limit`, `weekly`; also `You've hit your fast limit` and
  `You've hit your channel's monthly spend limit.` A memory note from a real
  2026-09-16 pane read recorded `You've hit your session limit`.
- Codex: `hit your usage limit.` and `hit your usage limit for …`.

The implementation matches `you'?ve hit your|hit your usage limit`,
case-insensitive, on any line. A false `cut` is safe; a missed banner reads
`finished`.

The binary also carries a limit menu (`Stop and wait for limit to reset`,
`Upgrade your plan`) rendered as a select list whose cursor line starts with
`❯ 1.`. A numbered `❯ N.` line is not a submitted prompt. **Open:** whether
herdr reports that menu as `blocked` or `idle` is unverified without a live
sample. Replace this section with the first real pane capture.

## 4. `gh pr checks <n> --json bucket,name,state`

```json
[{"bucket":"pass","name":"docs","state":"SUCCESS"}, ...]
```

- `bucket` ∈ `pass`, `fail`, `pending`, `skipping`, `cancel`.
- Exit 8: checks pending (documented in `gh pr checks --help`); stdout still
  carries the JSON.
- `--required` when the branch declares no required checks (lazy-harness
  `main` declares none): **exit 1, stdout empty, stderr**
  `no required checks reported on the '<branch>' branch`. This is the
  fall-back-to-all case, not an error; distinguish it by that stderr text.

## 5. `gh pr list --head <branch> --state all --json number,state,url`

- Exit 0; `[]` when the branch has no PR.
- `state` ∈ `OPEN`, `MERGED`, `CLOSED`.
- Several PRs for one branch come newest first; pick the highest `number`.
