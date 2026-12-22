# How the memory compound loop works

The memory model describes the [what](../why/memory-model.md) — three scales (short-term, medium-term, long-term), structured stores, self-maintained project memory. This page is the **how**: how the compound loop physically turns a just-finished session into persisted, queryable memory, file by file, step by step.

If you want the design rationale, read [ADR-008 — Compound loop async worker](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/008-compound-loop-async-worker.md). This page is the mechanics.

## The loop, one step at a time

Every `~/.claude/...` path on this page is an **example**, not a fixed location: it is what a
single-profile Claude Code install with no environment override resolves to. Both the producer and
the worker resolve the agent and its runtime directory from the profile the hook was invoked with
(`agent_dir_for`): the producer loads the config first, so its `fired` line, the queue, the task
files and the worker's own log all land under that profile's agent directory. The worker receives
the profile as `--profile` from the producer. The global `[agent].type` applies only when no profile
is named, and a machine with no config falls back to the Claude Code adapter. Substitute
accordingly; `agent_runtime_dir` in `core/paths.py` is the source of truth, and `docs/how/hooks.md`
has the full resolution order.

```
  session ends
       │
       ▼
┌────────────────────────┐
│ Stop hook              │     producer — runs in Claude Code's process
│ compound_loop.py       │     budget: milliseconds
│ (hooks/builtins/)      │
└────────────────────────┘
       │ drops task file
       ▼
~/.claude/queue/
  1737583912-a1b2c3d4.task
       │ spawns worker (detached)
       ▼
┌────────────────────────┐
│ compound_loop_worker   │     consumer — detached background process
│ .py                    │     budget: up to timeout_seconds (default 120)
│ (knowledge/)           │
└────────────────────────┘
       │ invokes claude -p
       │ parses JSON response
       │ atomic writes
       ▼
┌────────────────────────────────────────────────┐
│ memory/decisions.jsonl          (append)       │
│ memory/failures.jsonl           (append)       │
│ memory/grades.jsonl             (append)       │
│ memory/handoff.md               (overwrite)    │
│ memory/claude-md.proposal.md    (append)       │
│ memory/insights/YYYY-MM/*.md    (atomic)       │
│ memory/insights/.cursor.json    (overwrite)    │
│ learnings/YYYY-MM/<slug>.md     (atomic)       │
└────────────────────────────────────────────────┘
       │ moves task file
       ▼
~/.claude/queue/done/
  1737583912-a1b2c3d4.task
```

Every piece is on disk and inspectable. No daemons, no shared memory, no IPC beyond the filesystem.

## Phase 1 — The Stop hook (producer)

File: `src/lazy_harness/hooks/builtins/compound_loop.py`.

When Claude Code fires the `Stop` event, the producer runs in-process with a tight budget. Its job is not to think about the session — its job is to decide "should this session be processed later, and if so, queue it".

Steps, in order:

1. **Receive the event.** The hook does not touch stdin: the runner parses Claude Code's payload and hands it a `HookEvent`, and what the producer reads off it is the transcript path and the cwd.
2. **Load config.** `load_config(config_file())` — if it fails or `compound_loop.enabled == False`, log and exit. The loop is opt-in.
3. **Find the session JSONL.** The transcript the event names wins when it is on disk, because the agent's project-dir encoding has changed across releases. Only when the event names none is the path derived: encode the cwd into Claude Code's project-dir convention (`/Users/x/repo` → `-Users-x-repo`), look under `<agent runtime dir>/projects/<encoded>/`, pick the most recent `*.jsonl` by mtime.
4. **Debounce.** `is_debounced(queue_dir, session_id, debounce_seconds)` — if a task for the same session was queued within the window (default 60s), skip. This is what prevents a flapping session close from queuing the same work repeatedly.
5. **Growth gate.** `should_reprocess` — re-queue only if the session JSONL has grown past `reprocess_min_growth_seconds` (default 1800) since the last `done/` task for this session. Bounds the worker cost on long active sessions where `Stop` fires after every LLM turn.
6. **Drop the task file.** `create_task(queue_dir, cwd, session_jsonl, session_id, memory_dir)` writes a file named `<unix_ts>-<short_id>.task` with lines:
   ```
   cwd=/Users/x/repo
   session_jsonl=/Users/x/.claude/projects/.../<id>.jsonl
   session_id=<full-id>
   memory_dir=/Users/x/repos/lazy/lazy-knowledge/memory/github.com/lazynet/lazy-harness
   timestamp=2026-04-13T18:32:45-03:00
   ```
   `session_jsonl` points at the checkout the session actually ran in; `memory_dir` is resolved by `core/memory_store.py` against the project's **identity** — its normalised git remote — not against the path of the checkout. Distilled memory outlives any one branch and any one machine, so a session run inside `repo/.worktrees/feat` appends to the same `decisions.jsonl` as one run from the main checkout, and so does the same repository cloned elsewhere. See [where memory lives](../why/memory-model.md#where-memory-lives).
7. **Spawn the worker.** `subprocess.Popen` with `start_new_session=True`, stdin `/dev/null`, stdout/stderr redirected to `~/.claude/logs/compound-loop.log`. The producer does not wait for it.
8. **Abstain.** The producer returns an empty decision — it has nothing to say on any channel — and the whole phase is tens of milliseconds. Claude Code sees a clean session close.

### Why there is a second producer on `SessionEnd`

`Stop` fires after every LLM turn, so the debounce and growth gates in steps 4 and 5 exist to keep the worker cheap. They are correct for mid-session activity and wrong for the *last* few minutes of a session: if the user resolves the last pending item shortly before typing `/exit`, the final `Stop` is within the growth window and skipped, and `handoff.md` stays frozen on the earlier snapshot.

The `session-end` hook (see [`docs/how/hooks.md`](hooks.md#session-end-runs-on-sessionend)) is a second producer wired to Claude Code's `SessionEnd` event. It does everything the `compound-loop` producer does **except** apply the debounce and growth gates — it calls `should_queue_task(..., force=True)`. `SessionEnd` fires exactly once, at real session termination, so it does not need gates to be cheap.

`lh knowledge handoff-now` (below) is the same flow, invoked by hand. See [ADR-019](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/019-handoff-session-end-freshness.md) for the full decision record.

## Phase 2 — The background worker (consumer)

File: `src/lazy_harness/knowledge/compound_loop_worker.py`. Runs via `python -m lazy_harness.knowledge.compound_loop_worker`. The pure functions it calls live in `src/lazy_harness/knowledge/compound_loop.py` and are individually testable.

Steps:

1. **Single-instance lock.** `fcntl.flock` on `~/.claude/queue/.worker.lock` with `LOCK_EX | LOCK_NB`. If another worker holds it (e.g. a quick back-to-back session close), exit 0 — the in-flight worker will drain the new task.
2. **Load config, resolve learnings dir.** `_resolve_learnings_dir` resolves the knowledge store root (`$LAZY_KNOWLEDGE_ROOT`, then `[knowledge].root`, then the default) and reads the learnings subdirectory name from the store's `knowledge.toml` marker. A missing or unreadable marker is logged and the worker exits non-zero without writing — it never guesses a path.
3. **Drain loop.** `_drain_queue` scans `*.task` in the queue, processes each, moves it to `done/`. Continues until the queue is empty — tasks that arrived mid-drain are picked up on the next iteration before exit.
4. For each task, `process_task`:
    - **Parse metadata.**
    - **Session JSONL exists?** If not, mark skipped ("session JSONL not found").
    - **Evaluator-session skip.** `is_evaluator_session` checks whether the transcript's first user message is the evaluator prompt; if so, skip. It runs before every gate that can write a slim handoff, because an evaluator `claude -p` transcript carries a `last-prompt` record and would pass the interactive check. The `claude` backend no longer writes one; the skip stays as defense in depth for evaluator transcripts written before that change.
    - **Interactive check.** `is_interactive_session` scans the leading records of the JSONL (skipping `attachment` hook records, capped at 200 lines) for a `permission-mode` or `last-prompt` record; sessions without one are excluded from the loop. The marker is not exclusive to interactive runs (headless `claude -p` writes `last-prompt` too), which is why the evaluator skip above runs first.
    - **User-char gate.** `count_user_chars` sums the chars across all `user` messages. If under `min_user_chars` (default 200), skip — the session is too thin to distill — and write the slim handoff when `slim_handoff_enabled`.
    - **Message-count gate.** `extract_messages` returns (formatted_text, total_count). Skip if under `min_messages` (default 4), writing the slim handoff when `slim_handoff_enabled`.
    - **Collect existing memory** for de-dup prompts:
      - `collect_existing_decisions` — tail of `decisions.jsonl`
      - `collect_existing_failures` — tail of `failures.jsonl`
      - `collect_existing_learnings` — the titles of the 50 most recent active learnings (file-name order; superseded and malformed notes are skipped)
    - **Build the prompt.** `build_prompt` composes a headless-Claude prompt that embeds all of the above plus the session summary. The prompt is calibration — its wording was iterated against hundreds of real sessions in the predecessor, and it is documented as load-bearing.
    - **Call the LLM backend.** `run_inference(prompt, role="distill", cfg=cfg, timeout=timeout_seconds)` resolves the `distill` role through `[llm.roles]` to a backend declared under `[llm.backends]` — headless `claude -p`, or any OpenAI-compatible endpoint such as Ollama. Returns an `InferenceResult`. The `claude` backend runs `claude -p --setting-sources "" --no-session-persistence`: the empty setting-sources list loads none of the profile's settings, so no hook fires inside the evaluation — plugin hooks such as a memory plugin's `UserPromptSubmit` included — and no session transcript is written for session export, metrics ingest or this loop to read back as a user session. Subscription (OAuth) login keeps working; `--bare` would not. With no transcript, the call's spend comes from the `--output-format json` result envelope instead: `run_inference` writes one `session_stats` row per billed model, keyed by the call's own `session_id`, with `workload = "inference:distill"` and `agent = "claude"`, priced exactly as the ingest prices a transcript (see [Metrics ingest](metrics-ingest.md#inference-calls)). There is deliberately no fallback to another backend: a silent fall-through from a local backend to a billed one hides the broken local one behind an invoice. When the call fails, the slim handoff is written (when `slim_handoff_enabled`) before the task is skipped.
    - **Parse the response.** `parse_response` strips markdown fences, then does three things in order: try raw `json.loads`, then look for the first `{` and walk a balanced-brace state machine to extract a JSON object out of a prose preamble, then give up and return `None`.
    - **Persist.** `persist_results` does the writes (next section).
5. **Move task to `done/`.** Always, even on failure. A poison task must not block the queue.

## Phase 3 — What gets written

`persist_results` takes the parsed JSON from the LLM and writes six categories of output, all using atomic writes where applicable.

The worker lock serialises one profile's queue, not the destination: workers of different profiles converge on the same project memory dir. Every read-modify-replace the compound-loop worker does there — appending to `claude-md.proposal.md`, updating `insights/.cursor.json` — runs under an exclusive `flock` on `<memory_dir>/.memory.lock`, and each of the worker's atomic writes uses its own uniquely named temp file, so two workers can neither overwrite each other's update nor truncate each other's temp file. A knowledge store under git should ignore `.memory.lock` alongside `*.tmp`.

The learnings store is shared by every project and profile too. Folding a near-duplicate learning into an existing note's `## Also seen` section (see below) reads and replaces that note under the same kind of exclusive `flock`, on `<learnings_dir>/.memory.lock`, so two workers folding into one note cannot drop each other's line. The lock file is empty and not a `*.md` file, so no learnings scan picks it up.

`lh memory proposals accept/reject/apply` also holds `<memory_dir>/.memory.lock` from reading the pending queue through archiving and replacing it, so CLI review cannot race the worker's updates.

### `decisions.jsonl` — medium-term episodic store

Each decision from the LLM becomes a single JSON line appended to `<memory_dir>/decisions.jsonl`:

```json
{"ts":"2026-04-13T18:32:45-03:00","type":"decision",
 "summary":"Profile deploy uses symlinks, not copies",
 "context":"We needed iterations to be instant and source to remain read-only",
 "alternatives":["copy on deploy","bind mount","direct CLAUDE_CONFIG_DIR"],
 "rationale":"Symlinks are zero-cost to update and decouple source from write-side state",
 "project":"lazy-harness","tags":["architecture","profiles"]}
```

The format is append-only and human-greppable. You can read years of decisions with `jq -r '.summary' decisions.jsonl` and see the full history of a project's choices.

### `failures.jsonl` — preventable errors

Same format, different fields:

```json
{"ts":"2026-04-13T18:32:45-03:00","type":"failure",
 "summary":"pytest collected an empty worktree",
 "root_cause":"Worktree was not gitignored; test discovery picked up shadow files",
 "resolution":"Added .worktrees/ to .gitignore and re-ran pytest from repo root",
 "prevention":"Every feature branch uses a dedicated worktree under .worktrees/ and the dir is in .gitignore",
 "project":"lazy-harness","session_id":"abcd1234-…","tags":["testing","worktrees"]}
```

Rows written before `session_id` existed lack it; the duplicate guard below ignores them.

The `prevention` field is the critical one — this is what the `context-inject` hook surfaces in `## Recent history` on the next session start, specifically to put the prevention in the agent's face before it repeats the same mistake.

### `grades.jsonl` — self-graded distillation quality

Same one-line-per-entry format. The worker prompt asks the LLM to score the run it just produced ([ADR-021](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/021-async-response-grading.md)) so a future review can spot sessions where the distillation went off the rails — empty outputs from a long session, an LLM that started hallucinating decisions, a confidence drop after a model swap.

```json
{"ts":"2026-04-13T18:32:45-03:00","type":"grade",
 "session_id":"abc123","project":"lazy-harness",
 "quality":"good","issues":["none"],
 "reasoning":"clean session, decisions and learnings are well-grounded",
 "confidence":0.9}
```

Grades never leave this file: `lh doctor` summarises the last seven days in *Memory hygiene* — weak grades (`poor`, or `acceptable` with real issues) over all grades, plus the most frequent issues. `grading_enabled = false` stops the rows. The file is append-only and not surfaced in `context-inject` — it is an audit trail, not session context.

### `handoff.md` — open items for next session

`memory/handoff.md` is overwritten (not appended) with the current pending items:

```markdown
Pendiente para próxima sesión:
- finish the docs restructure
- run mkdocs build --strict before commit
```

If the LLM returns an empty handoff list, the file is **deleted** — which is why the absence of `handoff.md` at session start means "nothing left hanging", not "there was no memory".

A handoff written with a session carries frontmatter: `session_id`, `written_at` (when the task was queued), `source_mtime` (the transcript's mtime at processing) and `source_jsonl` (the transcript's path). Each agent drains its own queue, so a worker can reach an old session's task after another agent's worker wrote a newer handoff; when the existing file names a different session with a later `source_mtime`, it is neither overwritten nor deleted.

The deterministic slim handoff, written when the user-char gate, the message-count gate or the backend call blocks evaluation (and `slim_handoff_enabled` is set), carries the same frontmatter (its `written_at` is the time it was written) and obeys the same rule: it never replaces a handoff from a session with a later `source_mtime`. The evaluator's own `claude -p` sessions are skipped by the worker before any gate, so they never write a handoff.

At session start `context-inject` warns that a handoff may be stale when its own transcript grew more than 300 s past `source_mtime`, or when a newer session sits in the reading agent's project directory — for a handoff from the same agent, any other latest session; for one written by another agent, found through `source_jsonl` (or the same path with `.zst`, once Codex has compressed it), only a session more than 300 s newer. A handoff whose transcript cannot be found at all is reported with its session id: the first eight characters for a UUID, the whole id otherwise.

### `learnings/YYYY-MM/YYYY-MM-DD-<slug>-<host>.md` — long-term cross-project knowledge

Each learning becomes a dedicated markdown file in the knowledge store under `<learnings_dir>/YYYY-MM/`. The filename is date-prefixed, slugified from the title, and suffixed with the writing machine's hostname; an existing file is never replaced or deleted. A later near-paraphrase of its title is appended to that note as one dated line under `## Also seen` (see [De-duplication](#de-duplication-why-the-same-learning-does-not-appear-twice)).

The host suffix is what makes the store safe for more than one writer. Two machines that distil a similar title on the same day would otherwise produce the same path with different content — an add/add conflict on the next merge. With the suffix every new filename is unique by construction, so new files from two clones merge as a union. Appending to an existing note's `## Also seen` is the exception: two hosts appending to the same note between syncs edit the same lines, which is an edit/edit conflict on merge. `knowledge-push` aborts that merge and reports the conflict (only conflicting handoff files are auto-resolved); resolve it by hand, keeping both lines.

Frontmatter:

```yaml
---
title: "File-based queue is enough for single-user async"
origin: lazy-harness
origin_session: 2026-04-13
tags: ["architecture","async","queue"]
scope: universal
agent: claude-code
host: laptop
status: active
deprecated_by: null
deprecated_on: null
deprecated_reason: null
---
```

Body:

```markdown
## Learning
<the 1-2 sentence learning>

## Context
<one paragraph of where it applies>
```

A note that absorbed later paraphrases ends with an optional `## Also seen` section, one bullet per fold: `- <title> (<date>, <agent>, <host>)`.

These are the entries QMD picks up and indexes semantically. The `scope` field (`universal | backend | infra | consulting`) lets a future query say "give me infra-scoped learnings from the last year".

### `insights/YYYY-MM/*.md` — verbatim `★ Insight ─` blocks

Insights surfaced mid-conversation by the assistant (via the `explanatory` output style) are captured deterministically — **regex, not LLM** — and persisted before any call to `claude -p` runs. This is the durability guarantee: an insight never depends on the headless extractor succeeding.

Captured properties:

- **Verbatim body.** The text between the open `★ Insight ─...` line and the trailing `─...` line is preserved exactly. The LLM step does not paraphrase it.
- **Gate-bypass.** If a session produces at least one insight, the `min_user_chars` and `min_messages` gates that normally skip thin sessions are bypassed. A dense single-question session with one insight still gets processed.
- **Hash-based dedup.** Each insight's `content_hash` is checked against existing files under `memory/insights/` before write. Re-running the worker on the same session never produces duplicates.
- **Delta scanning.** `memory/insights/.cursor.json` stores the last processed message index per `session_id`. Subsequent Stop hooks on the same session re-scan only the delta, bounding cost on long sessions.
- **LLM coordination.** Captured insights are passed into the worker prompt under a `## Insights already captured verbatim … (DO NOT re-emit as learnings)` section, so the LLM does not re-encode them as paraphrased learnings.

File layout matches `learnings/`:

```
memory/insights/2026-05/2026-05-20-abcdef12-1.md
```

Frontmatter:

```yaml
---
session_id: <full>
message_index: <int>
timestamp: <iso8601>
source: assistant
content_hash: <16 hex chars>
---
```

User messages with the same Unicode markers are ignored deliberately — only the assistant can author a canonical insight.

### `claude-md.proposal.md` — staged additions to the curated semantic layer

`MEMORY.md` (the project's curated semantic layer) has a hard ceiling of ~200 lines and 12KB and is owned by the human — the worker is not allowed to edit it directly (see "What the loop does NOT do" below). Instead, when the LLM identifies a workflow rule or convention that emerged during the session and would belong as a bullet in *that project's* `CLAUDE.md` or `MEMORY.md`, it returns a `claude_md_proposals` entry. The worker appends these to `<memory_dir>/claude-md.proposal.md`:

```markdown
<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->

## 2026-04-13T18:32:45-03:00

- **Rule:** Always run `uv run --group docs mkdocs build --strict` before committing docs changes
  - **Rationale:** Catches broken anchors and missing references that pass local preview but fail CI
```

`context-inject` reads this file on the next session start and surfaces it under `## Proposals to review` so the human sees it without having to grep the memory dir. The proposals only land in `MEMORY.md` (or another curated file) if the human chooses to merge them — the loop never crosses that line on its own.

The file is append-only from the worker's side. Pending entries are reviewed with the `lh memory proposals` subcommands (see the [CLI reference](../reference/cli.md#lh-memory-proposals)): `accept` archives an entry to `claude-md.accepted.md` and prints the rule for manual merge; `reject --reason` records it in `claude-md.rejected.md`. The rejected file doubles as an immunity registry — the grading prompt carries the newest rejected rules that fit in 20,000 characters (older ones are dropped) with an instruction not to re-propose equivalents, so a discarded rule stays discarded.

When a batch would exceed the pending cap, the worker records it in `proposals-held.jsonl` under the same memory lock. `lh memory proposals held` lists those source lines without modifying them; `held requeue <N>` selects one line for pending review when capacity permits. The command keeps the source file and writes a disposition to `proposals-held-requeued.jsonl`. It flushes the pending replacement before the disposition replacement. A source marker in the pending entry lets a retry, or an accept/reject/apply operation, finish the disposition after an interrupted process without adding the proposal twice. Malformed held lines stay visible as diagnostics and cannot be selected. Directory syncing is attempted where supported, so this protocol does not promise power-loss recovery on filesystems that reject it.

A pending proposal also ages out. Under the same memory lock, before the cap is checked, the worker moves every pending proposal whose `## <timestamp>` header is older than `[compound_loop].proposal_max_age_days` (default 30; `0` disables) to `claude-md.expired.md`. It runs when a task is processed as well as when results are persisted, because a full queue suppresses new proposals and would otherwise never free a slot. A header that does not parse is never expired. The expired file is **not** an immunity registry: the grading prompt never reads it, so an expired rule can be proposed again. `lh memory proposals expired` lists it and `expired requeue <N>` revives one, dated now. The lifecycle of a proposal is therefore pending, then accepted, rejected, expired or held.

The grading prompt also receives the last 30 entries from `failures.jsonl` under a `## Recorded failures from previous sessions` section. When the same root cause shows up two or more times — across sessions or within one — the LLM is instructed to emit a proposal whose rule starts with `[EVITAR]`, capturing the prevention. Repeated mistakes graduate into candidate rules instead of accumulating silently; the human gate on merging stays unchanged. `lh doctor` reports the state of this pipeline in its *Memory hygiene* section: `MEMORY.md` size against both the 200-line and the 12KB cap, pending proposal count and age, accepted/rejected totals, the proposals expired in the last 30 days, and the weak session grades of the last seven days from `grades.jsonl`.

## De-duplication — why the same learning does not appear twice

Every worker invocation passes the current tail of decisions, failures, and learnings into the prompt with explicit anti-dup instructions ("avoid duplicates", "Do NOT repeat these or semantic equivalents"). For decisions the LLM is the dedup mechanism — a semantic filter, not a string match. Learnings get a deterministic second guard at persist time: `persist_results` compares a new learning's title with every **active** learning title in the store (cosine over IDF-weighted tokens, the IDF taken over the store's own titles, English and Spanish stopwords dropped) and, at `DUPLICATE_TITLE_THRESHOLD` (0.7) or above, writes no new file. It appends a `- <title> (<date>, <agent>, <host>)` line under the best match's `## Also seen` section and reports `learning dedup: <title> -> <path>`. Superseded notes are never a match. Failures get their own deterministic second guard, because re-evaluating a growing session made the grader reword the same failure on every run: `persist_results` skips a failure whose summary overlaps a failure already recorded for the **same** `session_id` (token-set Jaccard of at least `FAILURE_DEDUPE_JACCARD`, 0.6, after lowercasing, accent folding and dropping stopwords and tokens of two characters or fewer) and reports it as `failure: skipped duplicate of this session`. The same failure from another session is kept: a repeat across sessions is the signal `[EVITAR]` promotion depends on.

This is why `collect_existing_learnings` has a `limit` parameter (default 50): the prompt has to stay bounded, but 50 entries is enough to cover the semantic neighborhood of "what was I learning in the last few weeks".

When a genuinely duplicate learning sneaks past the LLM filter, the title-similarity fold catches it: `persist_results` compares the new title with every active note's title (IDF-weighted cosine, `DUPLICATE_TITLE_THRESHOLD` = 0.7) and, at or above it, appends one line to the matched note's `## Also seen` instead of writing a new file. The per-title filename check is the exact-slug backstop: an existing file is never overwritten. Nothing deletes notes after the fact, and no hook merges them. `lh memory decay --apply`, or an external review job you schedule, can mark a note `status: superseded` in its frontmatter.

## What the loop does NOT do

- **It does not edit `MEMORY.md` or `CLAUDE.md` directly.** Those files are maintained by Claude Code itself during normal sessions via the auto-memory system documented in the user's `CLAUDE.md`. The compound loop *proposes* additions via `claude-md.proposal.md` (above) and `context-inject` surfaces them on the next session start, but only the human decides whether to merge them. The loop owns the `.jsonl`, `learnings/`, and `*.proposal.md` layers; `MEMORY.md` and `CLAUDE.md` are orthogonal.
- **It does not block session close.** Everything heavy happens after the producer exits. A session that closed at 18:32:45 with a busy queue behind it will still close at 18:32:45.
- **It does not write to the knowledge store's `sessions/` subtree.** That is `session-export`'s job. The loop only writes to `memory/*.jsonl`, `memory/handoff.md`, and `learnings/*.md`.
- **It does not touch git.** The store is a git repository, but neither the hook nor the worker commits or pushes. That is `lh knowledge push`, run on a scheduler cycle, so a broken transport can never stall a session or drop a write.
- **It does not fail the session if the LLM backend is unreachable.** `run_inference` timing out or returning empty just marks the task skipped and moves on. Memory enrichment is best-effort by design.

## Tuning knobs

All in `config.toml` under `[compound_loop]`:

| Field | Default | Effect |
|---|---|---|
This table covers the knobs that decide *whether and how often* a session is distilled. The full field list — including `backend`, `backend_options`, `grading_enabled`, `slim_handoff_enabled` and `max_pending_proposals` — is in the [config reference](../reference/config.md#compound_loop).

| `enabled` | `false` | Master switch. Off by default. |
| `model` | `claude-haiku-4-5-20251001` | Model the worker distils with, when the `distill` role routes to the `claude` backend. Haiku is the cost/speed sweet spot; swap for Sonnet or Opus for deeper analysis per session. Which backend the role resolves to is decided by `[llm.roles]` ([ADR-039](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/039-role-routed-inference.md)), so a `distill` role pointed at Ollama ignores this field entirely. |
| `min_messages` | `4` | Sessions with fewer interactive messages are skipped. |
| `min_user_chars` | `200` | Sessions where the user typed fewer than this many characters total are skipped — covers fast "what's the weather" prompts. |
| `debounce_seconds` | `60` | Debounce window for repeat Stop events on the same session. |
| `reprocess_min_growth_seconds` | `1800` | Minimum seconds of JSONL growth since the last `done/` task before a Stop event re-queues. Bounds worker cost on long sessions; the `session-end` hook and `lh knowledge handoff-now` both bypass this. |
| `timeout_seconds` | `120` | Hard timeout on the `claude -p` subprocess. |

Changes take effect on the next session — the producer and worker both reload config each run.

## Debugging

```bash
# Is the producer firing?
# Example path -- see the note at the top of this page. The producer loads
# config first and then resolves the agent directory for the invoked profile,
# so its `fired` line, the queue and the worker's log all live under that
# profile's agent directory (CODEX_HOME for a Codex profile, not ~/.claude).
# Only a hook invoked with no profile resolves through the global [agent].type.
tail -f ~/.claude/logs/hooks.log

# Is the worker running?
tail -f ~/.claude/logs/compound-loop.log

# What's in the queue right now?
ls -la ~/.claude/queue/

# What has already been processed?
ls -la ~/.claude/queue/done/

# Force-run the worker now
python -m lazy_harness.knowledge.compound_loop_worker

# Queue a forced evaluation for the current session (bypass Stop-hook gates)
lh knowledge handoff-now

# Where is this project's memory, and what is in it?
lh memory status

# Inspect recent decisions for a project (path from `lh memory status`)
jq -c '.summary' <memory_dir>/decisions.jsonl | tail -10
```

If the worker is silent, check: (1) `compound_loop.enabled = true` in config, (2) the session has ≥ `min_messages` messages and ≥ `min_user_chars` chars, (3) `claude` is on the worker's PATH, (4) `claude -p --model <model>` actually works from your shell.
