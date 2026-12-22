# lazy-harness

[![Docs](https://img.shields.io/badge/docs-lazynet.github.io-blue)](https://lazynet.github.io/lazy-harness/)
[![PyPI compatible](https://img.shields.io/badge/install-uv%20tool-blueviolet)](#install)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](#license)
[![Python: 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform: macOS | Linux](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-lightgrey.svg)](#status)

> **Stop re-explaining your project to your AI agent every morning.**

`lazy-harness` is the missing scaffolding around AI coding agents: persistent memory across sessions, isolated profiles for personal/work/client setups, a cross-platform hook engine, SQLite-backed monitoring, a knowledge directory, and a unified scheduler — all driven by one TOML file.

It does not fork or proxy the agent. It wraps the environment around it — and it wraps **more than one**. [Claude Code](https://claude.com/claude-code) and [Codex CLI](https://developers.openai.com/codex/cli) are first-class adapters, [Copilot CLI](https://github.com/github/copilot-cli) is partial, and a profile picks its agent independently of every other profile. The same hook, the same `lh deploy`, the same metrics database.

Full docs: **https://lazynet.github.io/lazy-harness/**

<details>
<summary><b>Table of contents</b></summary>

- [Why](#why)
- [Features](#features)
- [The memory problem (and how it's solved)](#the-memory-problem-and-how-its-solved)
- [More than one agent](#more-than-one-agent)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Is this for you?](#is-this-for-you)
- [Documentation](#documentation)
- [Status](#status)
- [Contributing](#contributing)
- [License](#license)

</details>

## Why

AI coding agents ship as a chat interface and a file tool. That's enough for a demo. It's not enough for 8 hours a day across three projects. You hit predictable walls:

- **Session amnesia.** Every conversation starts from zero. You re-paste the same context every morning.
- **One global config.** Personal experiments, employer code, client work and side projects all share `~/.claude/`. There is no clean switch.
- **No observability.** What did last week cost? Which sessions touched the repo? You can't say.
- **Knowledge is write-only.** What you learn in a session dies when the window closes.
- **Recurring jobs are yours to build.** Pre-compact summaries, weekly reviews, nightly re-indexes — you write the cron entries per platform, by hand.

`lazy-harness` is the scripts, the schedulers and the discipline, packaged as a Python tool.

## Features

| Feature | What it does | Try it |
|---|---|---|
| **Profiles** | Isolate `personal`, `work`, `client` — each with its own instructions, agent config, skills and knowledge, and each naming the agent it runs. Switch by directory or env var. | `lh profile add work --config-dir ~/.claude-work --roots ~/repos/work` |
| **Hooks** | Cross-platform hook engine with built-ins for session-start context injection, pre-compact summaries, session export and compound-loop enforcement. Bring your own via `config.toml`. | `lh hooks list` |
| **Monitoring** | SQLite-backed metrics on every session — duration, tokens, tools, cost. Ten built-in dashboard views. | `lh status sessions --period week` |
| **Knowledge** | Filesystem knowledge directory for sessions and distilled learnings, optionally indexed by [QMD](https://github.com/tobi/qmd) for semantic search. | `lh knowledge sync && lh knowledge embed` |
| **Scheduler** | Declare jobs in TOML; the harness writes the native unit files — launchd plists, systemd user timers, or a delimited crontab block. | `lh scheduler install` |
| **Multi-agent** | One adapter per agent — Claude Code, Codex, Copilot. A profile declares `agent = "codex"` and the whole stack follows: hooks, deploy, launch, metering. | `lh doctor` |
| **Migration** | Take an existing Claude Code setup and convert it in place — dry-run gate, full backup, one-command rollback. | `lh migrate --dry-run` |

A typical `~/.config/lazy-harness/config.toml` is small:

```toml
[profiles.personal]
config_dir = "~/.claude-personal"
roots = ["~/code/personal"]

[profiles.work]
config_dir = "~/.claude-work"
roots = ["~/code/work"]

[profiles.cx]
agent = "codex"                 # same harness, different agent
config_dir = "~/.codex-cx"
roots = ["~/code/experiments"]

[hooks.SessionStart]
context-inject = { enabled = true }

[hooks.PreCompact]
summarize = { enabled = true }

[scheduler.jobs.metrics-ingest]
schedule = "*/15 * * * *"
command = "lh metrics ingest"
```

## The memory problem (and how it's solved)

The single feature most users notice on day one is that the agent stops forgetting. On top of the agent's built-in `CLAUDE.md`, `lazy-harness` ships a **five-layer memory stack** ([ADR-027](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/027-memory-stack-overview.md)). Two layers are file-based and shipped by the framework itself; three are best-of-breed external tools that `lh` detects, configures and (where applicable) wires into the agent automatically via [ADR-024](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/024-mcp-server-orchestration.md).

| Layer | Backend | Provided by | What it answers |
|---|---|---|---|
| **Curated semantic** | `MEMORY.md` (file, ≤ 200 lines) | shipped — `<config_dir>/projects/<slug>/memory/` | "What rules and patterns govern this project?" |
| **Distilled episodic** | `decisions.jsonl` / `failures.jsonl` (append-only) | shipped — written by the compound-loop worker | "What did we decide? What broke and why?" |
| **Raw episodic** | [Engram](https://github.com/Gentleman-Programming/engram) — SQLite + FTS5, MCP server | external CLI, auto-wired when installed | "What did we do in this project last week, and when?" |
| **Searchable semantic** | [QMD](https://github.com/tobi/qmd) — BM25 + vectors, MCP server | external CLI, auto-wired when installed | "Where did I see this pattern across all my notes and repos?" |
| **Structural** | [Graphify](https://github.com/safishamsi/graphify) — tree-sitter call graph (`graphify-out/graph.json`) | external CLI, detected and exposed via `lh doctor` and the `/graphify` skill | "What calls X? What does this module look like?" |

The layers map to three classic memory archetypes: **episodic** (distilled + raw), **semantic** (curated + searchable) and **structural** (the code-graph index). User-facing rule: pick the layer first, then the tool — `lh doctor` and the `lh config` wizards group their output the same way.

Before `lazy-harness`, the first 5 minutes of every session were context reconstruction. After, they're work.

## More than one agent

Supporting a second coding agent is not a plugin — it is a contract: what a hook may decide, which of those decisions an agent actually honours, what it can be asked to report, and which config documents it owns. That contract is [ADR-041](https://github.com/lazynet/lazy-harness/blob/main/specs/adrs/041-multi-agent-hook-contract.md), frozen only after a second, non-identity adapter had run against it.

| | Claude Code | Codex | Copilot |
|---|---|---|---|
| Config-dir env var | `CLAUDE_CONFIG_DIR` | `CODEX_HOME` | `COPILOT_HOME` |
| System doc | `CLAUDE.md` | `AGENTS.md` | `copilot-instructions.md` |
| Config documents | `settings.json`, `.claude.json` | `hooks.json`, `config.toml` | `hooks/lazy-harness.json` |
| MCP servers placed | ✅ | ✅ | ❌ |
| Metered by `lh metrics` | ✅ | ✅ | — |
| Headless `lh exec` | ✅ | ❌ | ❌ |
| Skills projected | ✅ | ✅ (`~/.agents/skills`) | — |

✅ measured and present · ❌ measured and absent · — not measured, so nothing is asserted.

That third column state is the point. An adapter encodes what a real run or a real log showed, never what a vendor help page claims — `CopilotAdapter` returns no bypass flag for any level not because Copilot lacks one but because no probe has measured it, and putting an unmeasured flag in front of a binary is how you hand an agent a permission grant you did not intend.

Three things follow from the contract being a contract:

- **A hook the agent cannot serve is left out, and named.** Each built-in declares the signals it needs; each adapter declares what it delivers. `lh deploy` omits the mismatches and prints `· stop-verify-guard omitted in 'cx': agent 'codex' does not deliver goal_status`. Installed instead, that hook would run, find nothing to verify and pass — green because it *could not fail*.
- **Agent selection is per profile, not per machine.** Two profiles can share a root, run different agents, and both stay correct. `lh doctor` names the ambiguity before a launch hits it.
- **Intent is declared, not forwarded.** `lh run --bypass=activate` asks for a named level and the profile's adapter decides the flag. An unsupported level is an error, never quietly answered with a more permissive neighbour.

Full detail: **[Supported agents](https://lazynet.github.io/lazy-harness/agents/)** · [The agent contract](https://lazynet.github.io/lazy-harness/agents/contract/) · [Portable assets](https://lazynet.github.io/lazy-harness/agents/portable-assets/)

## Quick start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) — `curl -LsSf https://astral.sh/uv/install.sh | sh`
- At least one supported agent — [Claude Code](https://claude.com/claude-code), [Codex CLI](https://developers.openai.com/codex/cli), or [Copilot CLI](https://github.com/github/copilot-cli)
- `git`

### Install

```bash
uv tool install git+https://github.com/lazynet/lazy-harness
lh --version
lh doctor      # verify environment is sane
```

### First run

Pick the entry point that matches your machine:

```bash
# A — Fresh machine, no Claude Code state yet
lh init

# B — Existing Claude Code setup (always dry-run first)
lh migrate --dry-run
lh migrate
```

`lh init` refuses to run when existing Claude Code state is present. `lh migrate` requires a recent dry-run before writing, takes a full backup, and supports `lh migrate --rollback`.

### See it working

```bash
lh selftest                   # end-to-end validation
lh status                     # overview dashboard
lh status sessions --period week
lh hooks list
```

The full walkthrough lives in the [getting-started guide](https://lazynet.github.io/lazy-harness/getting-started/install/).

## How it works

`lazy-harness` keeps a hard boundary between framework code (upgraded with `uv tool upgrade`) and your personal harness content (versioned with your dotfiles). The framework reads from your config and **deploys** it into the agent's directories via symlinks and generated settings — you never edit anything inside the framework package.

```
┌──────────────────────────────┐         ┌─────────────────────────────────┐
│  Framework (Python package)  │         │  User-owned harness content     │
│  installed via uv tool       │         │  ~/.config/lazy-harness/        │
│                              │  reads  │  ├── config.toml                │
│   src/lazy_harness/          │  ────►  │  ├── profiles/                  │
│     cli/  core/  agents/     │         │  │   ├── personal/              │
│     hooks/  knowledge/       │         │  │   │   ├── CLAUDE.md          │
│     monitoring/  scheduler/  │         │  │   │   ├── skills/            │
│     migrate/  selftest/      │         │  │   │   └── settings.json      │
│     init/  deploy/           │         │  │   └── work/                  │
│                              │         │  └── hooks/  (user hooks, opt)  │
└──────────────────────────────┘         └─────────────────────────────────┘
                                                          │
                                                          │ lh deploy
                                                          ▼
                                         ┌─────────────────────────────────┐
                                         │  Agent target dirs (symlinks +  │
                                         │  generated config)              │
                                         │  ~/.claude-personal/            │
                                         │  ~/.claude-work/                │
                                         │  ~/.codex-cx/     (agent = codex)│
                                         │  ~/.claude → default            │
                                         └─────────────────────────────────┘

Each profile's directory is written by **its own** agent's adapter: `settings.json` and
`.claude.json` for Claude Code, `hooks.json` plus a merged `config.toml` for Codex. One
`plan_config` call returns every write and delete for a profile, and the engine refuses
the whole plan — rather than locking a file — if any target moved between read and apply.
```

More: [Architecture overview](https://lazynet.github.io/lazy-harness/architecture/overview/) · [ADRs](https://github.com/lazynet/lazy-harness/tree/main/specs/adrs).

## Is this for you?

| You will probably love it if... | You probably do not need it if... |
|---|---|
| You use an AI coding agent for hours a day | You open the agent occasionally to ask a one-off question |
| You juggle multiple repos, employers or clients | You only have one project and one global config |
| You want session metrics and per-project history | You don't care what last week cost |
| You're comfortable in a terminal and editing TOML | You want a GUI |
| You run macOS or Linux | You're on Windows (not supported yet) |

`lazy-harness` is opinionated about *plumbing*, not about *workflow*. Every default is overridable; every feature is opt-in via `config.toml`. It is not a Claude Code fork, not a chat wrapper, not an MCP server.

## Documentation

The full site is built from [`docs/`](docs/) with MkDocs Material and published on every push to `main`:

- [The problem it solves](https://lazynet.github.io/lazy-harness/why/problem/)
- [Philosophy](https://lazynet.github.io/lazy-harness/why/philosophy/)
- [Memory model](https://lazynet.github.io/lazy-harness/why/memory-model/)
- [Getting started](https://lazynet.github.io/lazy-harness/getting-started/install/) · [Migrating from a stock setup](https://lazynet.github.io/lazy-harness/getting-started/migrating/)
- Agents: [Supported agents](https://lazynet.github.io/lazy-harness/agents/) · [The agent contract](https://lazynet.github.io/lazy-harness/agents/contract/) · [Portable assets](https://lazynet.github.io/lazy-harness/agents/portable-assets/) · [Codex](https://lazynet.github.io/lazy-harness/agents/codex/) · [Copilot](https://lazynet.github.io/lazy-harness/agents/copilot/)
- How-tos: [Hooks](https://lazynet.github.io/lazy-harness/how/hooks/) · [Profiles & deploy](https://lazynet.github.io/lazy-harness/how/profiles-and-deploy/) · [Metrics ingest](https://lazynet.github.io/lazy-harness/how/metrics-ingest/) · [Knowledge pipeline](https://lazynet.github.io/lazy-harness/how/knowledge-pipeline/) · [Compound-loop memory](https://lazynet.github.io/lazy-harness/how/memory-compound/)
- Reference: [CLI](https://lazynet.github.io/lazy-harness/reference/cli/) · [Config](https://lazynet.github.io/lazy-harness/reference/config/)
- [Architecture overview](https://lazynet.github.io/lazy-harness/architecture/overview/) · [Roadmap](https://lazynet.github.io/lazy-harness/roadmap/)

## Status

Actively developed. Versioned via [release-please](https://github.com/googleapis/release-please) — see the [changelog](CHANGELOG.md) and [GitHub releases](https://github.com/lazynet/lazy-harness/releases) for what's in each cut.

- **Platforms:** macOS 13+ (Apple Silicon and Intel), Linux (tested on Arch, Debian, Ubuntu).
- **Windows:** not supported yet.
- **Supported agents:** [Claude Code](https://claude.com/claude-code) and [Codex CLI](https://developers.openai.com/codex/cli) as first-class adapters; [Copilot CLI](https://github.com/github/copilot-cli) partially, with its unmeasured surface documented rather than guessed. See [supported agents](https://lazynet.github.io/lazy-harness/agents/) for the capability matrix.
- **Multi-agent adoption is measured, not assumed.** A kill criterion compares launches on a non-Claude profile against the trailing Claude baseline; below the threshold the adapters are removed rather than kept. Its horizon opened on 2026-11-11 above the threshold.

## Contributing

Issues and PRs welcome at [github.com/lazynet/lazy-harness](https://github.com/lazynet/lazy-harness). For non-trivial changes, please open an issue first to discuss scope.

Local development:

```bash
git clone https://github.com/lazynet/lazy-harness
cd lazy-harness
uv sync
uv run pytest
uv run ruff check src tests
uv run --group docs mkdocs build --strict
```

Contributor workflow (worktrees, conventional commits, release flow): [`specs/workflow/`](specs/workflow/) · [`AGENTS.md`](AGENTS.md).

## License

MIT — see [`LICENSE`](LICENSE).
