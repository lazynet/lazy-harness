# ADR-074: `MetricEvent` v5 — reasoning effort, with disagreement named

**Status:** accepted
**Date:** 2026-12-22
**Supersedes:** —
**Superseded by:** —
**Related:** ADR-037 (the schema-append mechanism), ADR-050 (v3), ADR-061 (v4), ADR-053 (the reader carries metering)

## Context

Effort changes what a session costs as much as the model does, and both move at
once when a model ships: a new version can arrive with a new default level.
Without the level on the row, "5.6 costs more than 5.5" and "it ran at a higher
effort" are the same number.

Both agents already record it. Measured 2026-12-22: Claude Code 2.1.355 writes
`effort` on the assistant line, beside `message`; codex-cli 0.179.0 writes
`payload.effort` on `turn_context`, beside `payload.model`.

A row is one `(session, model)` pair and a session can change level mid-way.
Subagents bill to their parent session, so one on the same model at another
level lands on the same row.

## Decision

- `MetricEvent` v5 appends `effort: str = ""`. `TranscriptEvent` gains
  `effort: str | None`, filled by the Claude Code and Codex readers.
- A row whose turns agree stores that level in the provider's own word. A row
  whose turns disagree stores `mixed`. Turns that name none are ignored when
  another turn names one; a row where none does stores the empty string.
- `effort` is a dimension and a filter of `lh status tokens`.
- The migration leaves old rows empty. The next ingest fills in those whose
  transcript it can still read; Codex compresses old rollouts to `.jsonl.zst`,
  which `locate_sessions` does not match.

## Alternatives

- **Add effort to the row key.** Exact per level, but it changes
  `derive_event_id`, so every event already sent would land again under a new
  id and double the recorded cost. ADR-050 D2 refused that for `agent`.
- **Store the level with the most tokens.** It hides that the row is not a
  clean sample, which is the one thing a comparison needs to know.

## Consequences

- The receiver must learn the column before any client sends v5. It ignores
  unknown keys and answers 2xx, so an early client loses the field silently and
  the outbox does not resend an unchanged payload.
- The first ingest after the upgrade queues again every event whose transcript
  it can still read, once.
- `_stats_schema_version` has to track the version the sinks stamp. If it lags,
  the upsert guard keeps the old cost and repricing stops.

## Evolution — 2026-12-22: compressed rollouts are read

`locate_sessions` now matches `.jsonl.zst` too, so the ingest also fills in
`effort` for the rollouts Codex has compressed. Only a deleted transcript keeps
an empty one.
