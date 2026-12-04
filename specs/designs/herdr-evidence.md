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

## 3. Session-limit banner

**No live sample was available.** All transcripts under `~/.claude-lazy` and
`~/.claude-flex` were searched for API error messages containing "limit": the
only one is `Login reached its time limit · Please run /login` (×3), a
different condition. The 2026-09-16 transcripts that held real cuts are not
on disk any more.

The one verbatim record is the memory note written from a real pane read on
2026-09-16: the cut workers showed `You've hit your session limit`. The
implementation matches the substring `hit your session limit` (case-
insensitive), and records the source as this note. If a real banner differs,
`cut` is not detected, and a cut unit whose git and PR evidence happen to be
complete would read `finished` — the residual risk of shipping without a live
sample. The shadow period (design §Rollout) compares every receipt against a
manual read of the pane, which is where a mismatch would surface. Update this
section with the first real sample.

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
