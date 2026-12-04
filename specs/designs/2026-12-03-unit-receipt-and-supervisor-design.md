# Unit receipts and an unattended supervisor for orchestrated work

**Status:** proposed\
**Date:** 2026-12-03\
**Decision:** pending; stage 1 needs no ADR (a read-only CLI), stage 2 needs one
before implementation because it adds a scheduled job acting with the
operator's credentials.

## Intent

Raise the autonomy of orchestrated agent work: the operator leaves a goal, walks
away, and comes back to either merged work or a paused unit carrying a question
and a recommended answer, with evidence auditable in about two minutes — not a
transcript to re-read.

Autonomy is bounded by how far the operator can trust what a run hands back
without re-reading it. Two records say that trust is the bottleneck today:

- `failures.jsonl` for this repo (1458 records on 2026-12-03): about 200 match
  "work declared done without the invocation that proves it" (regex count,
  approximate). It is the largest failure class by an order of magnitude; gate
  tampering matches once, retry loops twice.
- On 2026-09-16 four of five Herdr workers read `done` after being cut by the
  session limit; two had zero commits, one had pushed without opening a PR.

## Current state

The measurement that decides whether a worker finished already exists — as
prose. The `orchestrate` skill
(`dotfiles: home/dot_config/lazy-harness/profiles/lazy/shared/skills/orchestrate/SKILL.md`,
§5 "Supervise and harvest") tells the orchestrator to run, per unit:
`git rev-list --count main..HEAD`, `git diff --stat main..HEAD`,
`git status --porcelain`, `gh pr list --head <branch> --state all`,
`gh pr checks <n> --required`, read the pane for the limit banner, and compare
the worker's report file against the diff.

Two consequences:

1. Harvest correctness depends on the orchestrator session remembering and
   executing that prose every time.
2. Supervision lives only as long as the orchestrator session. When it ends or
   is itself cut by a limit, nothing watches the units.

Related prior art in this repo: `stop-verify-guard` and `inject_goal_prompt`
(loop engineering phase 1) were killed on 2026-10-08 by kill criterion —
operators rarely declared a `/goal`. Lesson carried here: a mechanism that
depends on someone opting in each time does not get adopted; the receipt must
be computed, not declared.

## Goals

- **Stage 1:** one deterministic command that measures a unit and returns a
  machine-readable receipt and a verdict, so the orchestrator calls it instead
  of reproducing §5 by hand.
- **Stage 2:** a scheduled supervisor that runs without an orchestrator
  session, harvests receipts for open units, resumes units cut by a session
  limit, and pauses units that reach a human decision, leaving the question
  and a recommendation.

## Non-goals

- Interactive-session autonomy (fewer permission asks in a live session).
  Option B of the brainstorm; out of scope except for the human-decision list
  stage 2 needs to know when to pause.
- A worker-written receipt as the source of truth. Self-report is exactly the
  failing class; a worker's report is an input the receipt checks, never the
  receipt.
- Merging, releasing, or touching real hosts from the supervisor. Those are
  human decisions and always pause.
- Replacing Herdr or the `orchestrate` skill's planning, briefing and routing.

## Anti-goals

It counts as a failure even if it technically works when:

- A unit reports `finished` while it has uncommitted edits, no PR, a pending
  required check, or the limit banner — the 2026-09-16 shape.
- The supervisor resends a brief to a unit that already finished, or resumes a
  unit twice.
- The supervisor acts on anything outside the units it was handed.
- The operator has to read the pane anyway to trust the verdict.

## Constraints

- Strict TDD, the four-check gate, worktree flow (`AGENTS.md`).
- Behavioural automation ships with kill criteria declared before deployment
  (verification gates). Stage 2 is behavioural automation; stage 1's skill
  change is too, in a weaker sense.
- A scheduled job is verified through its scheduler with credentials resolved
  there (`launchctl kickstart`); credentials live under `<lh config dir>/secrets/`.
- A claim about an external binary's behaviour is probed first into
  `<binary>-evidence.md` (here: `herdr` 0.9.5 output shapes, the limit banner
  text, `gh pr checks --required` exit codes and JSON).
- Deploying a hook or job is binary-first, never from a worktree.
- Two repos: `lh` lives here; `orchestrate` lives in dotfiles. Stage 1 touches
  both, in that order.
- Two Herdr backends exist in `orchestrate` (TUI `herdr`, desktop `hc`).

## Approaches

Considered:

1. **Harvest as code — `lh unit status`.** A deterministic measurement emitting
   a JSON receipt and verdict. Cheap, testable, removes harvest from the
   orchestrator's memory. Still needs a live orchestrator.
2. **Unattended supervisor** (overseer/daemon shape, after Grunewald's
   factory). A scheduled job harvests, resumes, and pauses. Real autonomy;
   largest and riskiest piece.
3. **Worker-written receipt enforced by a `Stop` hook.** Simplest; rejected
   because the receipt would be self-declared, the failure class being fixed.

**Chosen: 1 then 2, staged.** The operator picked it on 2026-12-03. The
supervisor's decisions need exactly the measurement of stage 1; without it the
supervisor would read Herdr's `done` badge, which is the recorded trap.

## Design — stage 1: `lh unit status`

### Interface

```
lh unit status --worktree <path> --expect report|commit|pr
               --report <file> [--base main] [--pane <id>] [--json]
```

Stateless: everything comes from arguments and from measuring. No ledger in
stage 1. `--expect` is the deliverable the brief asked for — the orchestrator
already knows it at dispatch (`orchestrate` §3/§4: report-only units, commit
on the unit branch, push + PR only when authorized). It is an argument, not
stored state. `--report` is required: every `orchestrate` brief asks for a
report file.

### Receipt (JSON)

As shipped, `--json` nests the facts under `git`, `pr`, `pane` and `report`,
next to `verdict`, `reasons` and `expect`.

| Field | Source |
|---|---|
| `branch` | `git -C <wt> rev-parse --abbrev-ref HEAD`; `--base` is an input, not echoed |
| `commits` | `git rev-list --count <base>..HEAD` |
| `changed_paths` | `git diff --name-only <base>..HEAD` |
| `uncommitted` | `git status --porcelain` line count |
| `pushed` | upstream exists and has no local-only commits |
| `pr` | `gh pr list --head <branch> --state all --json number,state,url` |
| `checks` | required checks if branch protection declares any, else all PR checks; each with its conclusion; pending ≠ pass |
| `agent_status` | `herdr agent get` (only with `--pane`) |
| `limit_banner` | banner is the pane's latest state (only with `--pane`) |
| `report` | report file exists; paths it names that are absent from `changed_paths` |
| `verdict` | derived, below |
| `reasons` | every rule that kept the verdict from `finished` |

### Verdict

Evaluated in this order; the first rule that matches wins:

1. `blocked` — `herdr agent get` reports `blocked`.
2. `running` — `herdr agent get` reports `working`. Nothing else is judged
   while the agent works.
3. `cut` — the limit banner is the pane's **latest** state: it appears after
   the last prompt submitted to the agent, not anywhere in scrollback. A unit
   resumed after a cut is not `cut` again for the old banner. The read window
   (`--source`, line count) comes from the evidence probe.
4. `finished` — every rule for the expected deliverable holds:
   - all: report file exists and names no path absent from `changed_paths`;
     uncommitted = 0; pane checked and not `cut`.
   - `commit` and `pr`: commits > 0.
   - `pr`: pushed; PR open or merged; checks concluded successfully. "Checks"
     are the required checks when branch protection declares any, otherwise
     every check reported on the PR (`lazy-harness` declares none on `main`
     — measured 2026-12-03 — and its PRs carry four CI checks). A PR with zero
     checks is not `finished`: no evidence is never read as green.
5. `incomplete` — anything else; `reasons` names each failed rule.

Without `--pane`, rules 1–3 cannot be evaluated: the receipt records
`"pane": {"checked": false}` and the verdict is at best `incomplete` with that reason.
An unchecked signal is never read as clean, which is exactly the 2026-09-16
case (a limit-cut unit can still have commits and a PR). Until the `hc`
backend exists, units on the desktop app cannot reach `finished`; that is the
intended cost.

### Integration

`orchestrate` §5 replaces its measurement block with one call per unit and
branches on `verdict`. The prose keeps only what code cannot judge (spec
review, re-running the unit's own verification).

### Rollout: shadow, then switch

1. **Shadow.** The skill keeps its §5 prose and adds one line: also run
   `lh unit status` and record both results in the close report (a
   `manual | receipt` pair per unit). One dotfiles PR.
2. **Switch.** After 10 shadowed units with full agreement, a second dotfiles
   PR replaces the §5 measurement block with the call. Same shape as the
   repo's observe → enforce gates.

### Kill criteria (stage 1)

`failures.jsonl` cannot tie a failure to a delegated unit (its fields are
`ts, type, session_id, summary, root_cause, resolution, prevention, project,
tags`), so the baseline is measured directly instead of mined:

- **Baseline and validity (shadow period):** over the first 10 units, count
  (a) units where receipt and manual disagree, and (b) units where the manual
  harvest missed something the receipt caught. Any disagreement on `finished`
  — the receipt says finished and the manual check does not — stops the
  switch and goes to a fix.
- **Adoption at 4 weeks after switch:** denominator = workers that reached
  `idle`/`done` in orchestrator sessions (each `herdr agent wait` returning
  one of those states); numerator = `lh unit status` calls for that unit
  before its close report. Both counted from the orchestrator transcripts in
  the session export. Below 80%, revert the switch PR and keep the CLI only if
  something else calls it.

## Design — stage 2: supervisor

Sketch only; its own design pass and ADR come after stage 1 has a baseline.

- **Unit ledger.** Dispatch registers each unit (slug, worktree, branch,
  report path, pane, backend, brief path, authorizations granted this run).
  The supervisor only touches registered units.
- **Loop.** A launchd/systemd job (existing `scheduler/` backends) runs
  `lh unit status` per open unit and acts on the verdict:
  - `finished` → mark done, notify.
  - `cut` → resume once in the same worktree with a continuation brief; a
    second `cut` on the same unit pauses it.
  - `blocked` or a human decision reached → pause with question and
    recommendation, notify.
  - `incomplete` with no progress across N runs → pause.
- **Human decisions** (always pause): merge, release, credentials, real-host
  changes, spend over a threshold, irreversible operations, anything outside
  the unit's granted authorizations. Encoded as data, not prose.
- **Kill criteria** declared in its ADR before deployment: baseline from
  stage 1's period, false-`finished` rate, duplicate-resume count = 0.

## Left to the builder

- `pushed` without an upstream: compare against `origin/<branch>`.
- `changed_paths` uses the three-dot diff against the merge base.
- Several PRs for one branch: the most recent.
- Any `git`/`gh` error becomes a reason and never yields `finished`; exit codes
  per verdict are the builder's call.
- Module placement (`layout.md` decides); the CLI group name if `unit`
  collides with something.
- The exact limit-banner match, from the evidence probe, not from memory.
- How the report's "claimed paths" are extracted (a conservative regex over
  path-like tokens is enough; false negatives are acceptable, false positives
  are not).
- The `hc` backend for `--pane`; the TUI backend first.
