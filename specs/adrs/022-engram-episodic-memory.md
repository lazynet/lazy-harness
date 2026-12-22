# ADR-022: Engram as optional episodic memory backend

**Status:** accepted
**Date:** 2026-05-03

## Context

The harness covers semantic memory (the knowledge directory + optional QMD index, ADR-016) but does not address episodic memory: "what did the agent do in this project, when, and why". An on-machine audit of multi-repo projects flagged this as the most acute pain — most repos have no per-project agent diary, so every session re-explains decisions that the previous session already made.

Engram (https://github.com/Gentleman-Programming/engram) is a SQLite + FTS5 episodic-memory store with a built-in MCP server that the agent calls to save and recall what it did. It runs fully local by default, exposes an HTTP API on port 7437, and keeps memories scoped per project via a `--project` flag. Optional git sync ships compressed memory chunks under `.engram/chunks/` per repo, so a team's decision history travels with the code.

Engram is one of three tools converging on the harness's MCP deploy seam (ADR-024); the others are QMD (ADR-016, already wired) and Graphify (ADR-023, planned next). Each addresses a different memory layer; Engram covers the episodic layer specifically.

## Decision

**Add `src/lazy_harness/memory/engram.py` as a thin CLI wrapper, gated behind `shutil.which("engram")` and a config opt-in (`[memory.engram].enabled = true`). Wire it into the existing MCP deploy collector so `lh deploy` ships an `engram` entry to each profile's `settings.json` when both gates are open. Pin Engram to version `1.15.4` in config; `check_version()` exposes the comparison for `lh doctor` to use later.**

Concretely:

- `src/lazy_harness/memory/engram.py` — `is_engram_available()`, `_build_command(action, project=None)`, `run_engram(action, project=None, timeout=300)`, `mcp_server_config()` returning `{"command": "engram", "args": ["mcp"]}`, `check_version()` returning `(matches, current_version)`. Module-level `PINNED_VERSION = "1.15.4"` constant.
- `src/lazy_harness/core/config.py` — new `EngramConfig` dataclass (`enabled`, `git_sync`, `cloud`, `version` with `1.15.4` default), wrapped in a `MemoryConfig` table, exposed as `Config.memory`. Parsed by `_parse_memory` from the optional `[memory]` block in `config.toml`.
- `src/lazy_harness/deploy/engine.py` — `_collect_mcp_servers(cfg)` extends with `if cfg.memory.engram.enabled and engram.is_engram_available(): servers["engram"] = engram.mcp_server_config()`.
- The cloud sync flag is exposed (`cloud: bool = False`) but no code branches on it in this PR. Engram itself decides cloud behavior at the daemon level.

## Alternatives considered

- **Replace the existing `decisions.jsonl` / `failures.jsonl` files with Engram.** Rejected for now. The JSONL files are human-readable, version-controllable, and portable across machines without Engram installed. They are not redundant with Engram — Engram is the agent-facing real-time memory, the JSONLs are the post-session distilled record.
- **Make Engram a hard dependency.** Breaks the optionality contract from ADR-016. Users who do not install Engram would have a broken `lh deploy`. Same `shutil.which` gate keeps the framework installable without it.
- **Auto-install Engram during `lh init`.** Out of scope. Per the user-confirmed plan, the wizard prints the install command but does not run it. Detection-only, consistent with QMD.
- **Default the cloud sync to `true`.** Rejected. Engram cloud sync is opt-in by design. The harness reflects that with `cloud: bool = False` and a comment in the ADR; the user can flip it explicitly per project.

## Consequences

- A user who installs Engram (`brew install engram` or equivalent) and sets `[memory.engram].enabled = true` gets the `engram` MCP server wired into every profile on the next `lh deploy`. Removing Engram and re-running `lh deploy` does **not** remove the entry: `_collect_mcp_servers` rebuilds its dict from scratch, but the merge into the agent's MCP file adds and overwrites without removing, so a stale entry is deleted by hand (ADR-024, Evolution 2026-09-12).
- Pinning the version in config (`version = "1.15.4"`) gives `lh doctor` (future ADR) a single source of truth for compatibility checks. `check_version()` returns the tuple it needs.
- The wizard step (`enable_engram`) and `lh doctor` reporting are intentionally deferred to the Fase 3 ADR. This PR ships the runtime mechanism only, mirroring how ADR-016 left wizard discovery to ADR-018.
- The `[memory]` config namespace is new. `MemoryConfig` is intentionally a thin wrapper today — it exists so future episodic backends slot in next to `engram` without breaking the namespace.

## Evolution — 2026-08-18: the pin lives in the module, and the MCP file moved

- **The pin is `memory/engram.py:PINNED_VERSION`, then `1.20.0`, not
  `1.15.4`.** Since #192 `EngramConfig.version` imports the module constant
  instead of restating it, so the two cannot drift; the Decision's `1.15.4` is
  the value at the time of writing.
- **The MCP entry does not go to `settings.json`.** ADR-032 L2 put the file
  name behind the adapter and `ClaudeCodeAdapter.mcp_config_file()` returns
  `.claude.json` (ADR-024, Evolution 2026-09-12).

## Evolution — 2026-09-24: pin bumped to 2.1.0

- **`PINNED_VERSION` moved to `2.1.0`.** Probed the release tarball's `save`
  behaviour against a copy of the live Mac DB first — same CLI contract
  (`engram save <title> <content> --type T --project P --scope project`),
  exit 0, `manual-save-<project>` session with `project_owned` ownership —
  see `specs/designs/engram-evidence.md` and
  `specs/designs/2026-09-24-engram-2-migration.md`.
- **`mcp_server_config()` now mirrors engram's own MCP entry shape** —
  `{"command": <absolute engram binary>, "args": ["mcp", "--tools=agent"]}` —
  so enabling `[memory.engram]` does not trip 2.x's exact-match conflict
  check in `setup claude-code --mcp-only` (plan §1.4, §5.2 item 3).

## Evolution — 2026-10-05: supported pin moved to 3.0.0

- **`PINNED_VERSION` moved to `3.0.0`.** The shipped deterministic persister
  passed first-open, steady-write and no-op probes on consistent copies of
  real Darwin/APFS and Linux/ZFS stores before this change. Four exact rows,
  complete cursors and integrity checks passed; no save adaptation was needed.
  Executed evidence and limits: [`engram-evidence.md`](../designs/engram-evidence.md).
- **The default is support metadata, not an upgrade or write gate.** Config,
  wizard and capability defaults derive from the module pin. Existing explicit
  version overrides survive save/load cycles; doctor compares the configured
  pin. `check_version()` compares the module pin. Neither controls persistence.
- **The breaking mutation contract belongs to MCP/HTTP clients.** Engram 3.0.0
  requires `expected_project` for observation update/delete. The harness mirror
  uses CLI `save`, and no harness caller builds those mutation payloads.
- **Registration remains explicit.** The MCP entry stays an absolute binary
  path plus `mcp --tools=agent`. Claude plugin 0.1.5 stops running setup at
  SessionStart; copied-store script probes do not prove live runtime wiring.
  Binary/plugin deployment, fresh-session smoke and DB/cursor backup remain
  separate rollout gates. This support change enables no integration or sync.

## Evolution — 2026-10-10: supported pin moved to 3.3.2

- **`PINNED_VERSION` moved to `3.3.2`.** Real-store copies on Darwin arm64
  and Linux amd64 retained observation, session and prompt content, apart
  from one documented legacy-session ownership backfill. The installed
  persister saved two exact entries and saved none on a repeated pass;
  SQLite integrity remained `ok`. See `specs/designs/engram-evidence.md`.
- **No persistence contract changed.** The mirror still uses CLI `save`.
  HTTP/Pi operation-ID replay recovery does not make this CLI path replay-safe.
  The `expected_project` requirement for MCP/HTTP mutations remains in force.
- **Agent deployment remains separate.** The release includes Claude plugin
  `0.1.7`; install it and refresh MCP schemas with the binary. Existing
  diagnostics are compared with the baseline, rather than hidden or repaired
  as a side effect of the version bump.

## Evolution — 2026-10-30: supported pin moved to 3.6.0

- **`PINNED_VERSION` moved to `3.6.0`.** Both hosts were upgraded in place,
  without a copied-store probe first: a fresh SQLite backup on each host,
  then the binary, then Claude plugin `0.1.17`. Integrity stayed `ok`, counts
  only grew, and the `engram doctor` findings matched the pre-upgrade
  baseline. See `specs/designs/engram-evidence.md`.
- **No persistence contract changed.** The mirror still uses CLI `save` with
  flags first and `--` before the positionals; 3.6.0 accepts that argv and
  rejects the unsafe one exactly as 3.5.2 did.
- **Why 3.6.0.** It binds an omitted MCP `session_id` to the host Claude
  process, so parallel sessions on one project no longer fail to save
  (upstream #1954).
- **Codex registration is owned by `engram setup codex`**, as Claude's is by
  `engram setup claude-code --mcp-only`; `[memory.engram].enabled` stays
  `false`, and `lh deploy` preserves the foreign entry. The setup command
  installs the Codex plugin from `main`, so the marketplace is re-added at
  the release tag afterwards.

## Evolution — 2026-11-17: supported pin moved to 3.7.2

- **`PINNED_VERSION` moved to `3.7.2`.** A copied-store probe ran first this
  time, then a fresh SQLite backup on each host, the binary, a warm-up
  `engram doctor` and Claude plugin `0.1.22`. Counts and integrity were
  unchanged and `engram doctor` matched the pre-upgrade baseline. See
  `specs/designs/engram-evidence.md`.
- **The first open migrates the store.** It adds an `org` column, a
  `sync_chunk_delete_evidence` table and three indexes, and rebuilds both FTS
  tables with `remove_diacritics`. Warm it with `engram doctor` before a hook
  pays for it: it took 65 s on the larger live store.
- **Rollback is a binary swap.** 3.6.0 runs `doctor`, `save` and `search`
  against a store 3.7.2 already migrated, so a long-lived 3.6.0 `serve` or
  `mcp` process survives the upgrade. `serve` still has to be restarted to
  report the new version.
- **No persistence contract changed.** `save` accepts the flags-then-`--`
  argv and rejects the unsafe one exactly as 3.6.0 did.
- **Plugin `0.1.22` changes the agent's save policy.** Its SessionStart
  protocol replaces "save proactively after any decision" with selective,
  search-then-update memory writes.

## Evolution — noted 2026-12-22: the deferred surfaces shipped

`lh doctor` reports Engram through its Features section
([ADR-025](025-doctor-features-section.md)), and the wizard step is
`lh config memory --init` ([ADR-026](026-config-wizards.md)). No
`enable_engram` symbol exists.
