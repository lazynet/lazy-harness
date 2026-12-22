"""Compound-loop evaluator — distills session learnings via an LLM backend.

Port of lazy-claudecode/scripts/hooks/compound-loop-worker. Runs as a
background worker off a file queue: each task points at a session JSONL,
and the worker invokes the configured LLM backend (ADR-033; default headless
`claude -p`) to extract decisions, failures, learnings, and handoff items,
persisting to JSONL + markdown.

The module is intentionally flat so each pure function is testable in
isolation without mocking a class.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import time
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from lazy_harness.core.config import Config
from lazy_harness.core.decay import ALSO_SEEN_HEADING
from lazy_harness.core.memory_store import memory_dir_lock
from lazy_harness.core.proposals import expire_pending, rule_lines
from lazy_harness.knowledge.evaluator_prompt import EVALUATOR_PROMPT_HEAD, is_evaluator_prompt
from lazy_harness.knowledge.title_dedup import TitleIndex
from lazy_harness.llm.invoke import run_inference

_INTERACTIVE_MARKERS = ("permission-mode", "last-prompt")
_INTERACTIVE_SCAN_RECORDS = 10
_INTERACTIVE_SCAN_MAX_LINES = 200

_INSIGHT_PATTERN = re.compile(r"★ Insight ─+\s*\n(.*?)\n─+", re.DOTALL)
_TRANSCRIPT_TEXT_BLOCKS = frozenset({"text", "input_text", "output_text"})


@dataclass(frozen=True)
class Insight:
    """One verbatim `★ Insight ─` block captured from an assistant message."""

    body: str
    message_index: int
    timestamp: str
    session_id: str
    content_hash: str


def _normalize_for_hash(body: str) -> str:
    return " ".join(body.split())


#: Token-set Jaccard at or above which two failure summaries of one session are
#: the same failure reworded. Not a config key: calibration is frozen until the
#: kill-criteria horizon closes, and 0.6 is stricter than the 0.4/0.5 that
#: measured the same duplicates, so it errs toward keeping rows.
FAILURE_DEDUPE_JACCARD = 0.6

#: Cosine (IDF-weighted, over titles) at which a new learning is folded into the
#: active note it paraphrases instead of becoming a new file.
DUPLICATE_TITLE_THRESHOLD = 0.7

_FAILURE_STOPWORDS = frozenset(
    "a al algo ante como con cual cuando de del desde donde el ella ellos en entre era es "
    "esta este esto fue ha han la las le lo los mas me mi muy no nos o para pero por que "
    "se si sin sobre su sus te un una uno unos y ya the and for with from that this was "
    "were not but are has had into onto its it".split()
)


def _failure_tokens(summary: str) -> frozenset[str]:
    folded = unicodedata.normalize("NFKD", summary.lower())
    plain = "".join(c for c in folded if not unicodedata.combining(c))
    return frozenset(
        t for t in re.findall(r"\w+", plain) if len(t) > 2 and t not in _FAILURE_STOPWORDS
    )


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _session_failure_tokens(memory_dir: Path, session_id: str) -> list[frozenset[str]]:
    """Token sets of failures already recorded for `session_id`.

    Rows without a `session_id` (written before the field existed) are ignored:
    attributing them to a session would be a guess, and a guard that can drop a
    real failure on a guess is worse than a duplicate.
    """
    if not session_id:
        return []
    try:
        text = (memory_dir / "failures.jsonl").read_text()
    except OSError:
        return []
    out: list[frozenset[str]] = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("session_id") == session_id:
            out.append(_failure_tokens(str(row.get("summary", ""))))
    return out


def _content_hash(body: str) -> str:
    return hashlib.sha256(_normalize_for_hash(body).encode("utf-8")).hexdigest()[:16]


def _transcript_message(record: object) -> tuple[str, list[str]] | None:
    """Normalise one Claude Code or Codex transcript message."""
    if not isinstance(record, dict):
        return None
    kind = record.get("type")
    if kind in ("user", "assistant"):
        role = kind
        message = record.get("message")
        if not isinstance(message, dict):
            return None
        content = message.get("content", "")
    elif kind == "response_item":
        payload = record.get("payload")
        if not isinstance(payload, dict) or payload.get("type") != "message":
            return None
        role = payload.get("role")
        if role not in ("user", "assistant"):
            return None
        content = payload.get("content", "")
    else:
        return None

    if isinstance(content, str):
        stripped = content.strip()
        return (role, [stripped]) if stripped else None
    if not isinstance(content, list):
        return None
    texts: list[str] = []
    for block in content:
        if not isinstance(block, dict) or block.get("type") not in _TRANSCRIPT_TEXT_BLOCKS:
            continue
        raw_text = block.get("text")
        if isinstance(raw_text, str) and (text := raw_text.strip()):
            texts.append(text)
    return (role, texts) if texts else None


def _assistant_text(message: dict) -> str:
    content = message.get("content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return ""


def extract_insights(session_jsonl: Path, since_index: int = 0) -> list[Insight]:
    """Stream a session JSONL and return one `Insight` per `★ Insight ─` block.

    Only assistant messages are scanned — user messages with the same marker
    are ignored deliberately so the human cannot fabricate canonical insights
    by copy-pasting the markup.
    """
    insights: list[Insight] = []
    session_id = session_jsonl.stem
    try:
        with open(session_jsonl) as f:
            for index, line in enumerate(f):
                if index < since_index:
                    continue
                try:
                    record = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                if record.get("type") != "assistant":
                    continue
                text = _assistant_text(record.get("message", {}))
                ts = record.get("timestamp", "") or ""
                for match in _INSIGHT_PATTERN.finditer(text):
                    body = match.group(1)
                    insights.append(
                        Insight(
                            body=body,
                            message_index=index,
                            timestamp=ts,
                            session_id=session_id,
                            content_hash=_content_hash(body),
                        )
                    )
    except OSError:
        return []
    return insights


@dataclass(frozen=True)
class AgentDispatch:
    """One `Agent` tool_use block found in a session transcript.

    Verified against real transcripts under `~/.claude-lazy/projects/`
    (September 2026): the tool_use block's `name` is `Agent`, not `Task` —
    grepping an adapter's tool-name constant is not the same as checking
    what the agent actually wrote to disk. `model` is empty when the
    dispatch omitted the optional `model` param (the subagent then inherits
    the caller's model) or passed it as JSON `null`, which real dispatches
    do for `subagent_type` too.
    """

    subagent_type: str
    model: str


def extract_agent_dispatches(session_jsonl: Path) -> list[AgentDispatch]:
    """Scan a session JSONL for Agent-tool dispatches.

    Only assistant `tool_use` blocks named `Agent` count — a user message
    carrying the same shape cannot fabricate a dispatch. Malformed lines and
    unexpected value shapes are skipped rather than raised: this parses
    transcript JSON whose shape is not guaranteed.
    """
    dispatches: list[AgentDispatch] = []
    try:
        with open(session_jsonl) as f:
            for line in f:
                try:
                    record = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                if not isinstance(record, dict) or record.get("type") != "assistant":
                    continue
                message = record.get("message", {})
                if not isinstance(message, dict):
                    continue
                content = message.get("content", "")
                if not isinstance(content, list):
                    continue
                for block in content:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    if block.get("name") != "Agent":
                        continue
                    inp = block.get("input", {})
                    if not isinstance(inp, dict):
                        inp = {}
                    subagent_type = inp.get("subagent_type", "")
                    model = inp.get("model", "")
                    dispatches.append(
                        AgentDispatch(
                            subagent_type=subagent_type if isinstance(subagent_type, str) else "",
                            model=model if isinstance(model, str) else "",
                        )
                    )
    except OSError:
        return []
    return dispatches


def _insight_date(timestamp: str) -> datetime:
    if timestamp:
        try:
            return datetime.fromisoformat(timestamp)
        except ValueError:
            pass
    return datetime.now()


def _format_insight_md(insight: Insight) -> str:
    return (
        "---\n"
        f"session_id: {insight.session_id}\n"
        f"message_index: {insight.message_index}\n"
        f"timestamp: {insight.timestamp}\n"
        "source: assistant\n"
        f"content_hash: {insight.content_hash}\n"
        "---\n"
        f"{insight.body}\n"
    )


def _existing_insight_hashes(insights_dir: Path) -> set[str]:
    hashes: set[str] = set()
    if not insights_dir.is_dir():
        return hashes
    for path in insights_dir.rglob("*.md"):
        try:
            text = path.read_text()
        except OSError:
            continue
        match = re.search(r"^content_hash:\s*(\S+)", text, re.MULTILINE)
        if match:
            hashes.add(match.group(1))
    return hashes


def _first_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def persist_insights(memory_dir: Path, insights: list[Insight]) -> list[Path]:
    """Write each Insight to `memory_dir/insights/YYYY-MM/<filename>.md`.

    Idempotent across re-runs: insights whose `content_hash` already exists on
    disk are skipped. Returns the list of paths actually written.
    """
    if not insights:
        return []
    insights_dir = memory_dir / "insights"
    existing = _existing_insight_hashes(insights_dir)
    written: list[Path] = []
    for insight in insights:
        if insight.content_hash in existing:
            continue
        date = _insight_date(insight.timestamp)
        ym = date.strftime("%Y-%m")
        ymd = date.strftime("%Y-%m-%d")
        short = insight.session_id[:8]
        month_dir = insights_dir / ym
        month_dir.mkdir(parents=True, exist_ok=True)
        n = 1
        while (month_dir / f"{ymd}-{short}-{n}.md").exists():
            n += 1
        path = month_dir / f"{ymd}-{short}-{n}.md"
        _atomic_write(path, _format_insight_md(insight))
        existing.add(insight.content_hash)
        written.append(path)
    return written


def _insight_cursor_path(memory_dir: Path) -> Path:
    return memory_dir / "insights" / ".cursor.json"


def _read_insight_cursor(memory_dir: Path, session_id: str) -> int:
    """Return the last processed insight message index for this session, or -1."""
    path = _insight_cursor_path(memory_dir)
    if not path.is_file():
        return -1
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError, ValueError):
        return -1
    value = data.get(session_id, -1)
    return value if isinstance(value, int) else -1


def _write_insight_cursor(memory_dir: Path, session_id: str, last_index: int) -> None:
    path = _insight_cursor_path(memory_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with memory_dir_lock(memory_dir):
        data: dict[str, int] = {}
        if path.is_file():
            try:
                existing = json.loads(path.read_text())
                if isinstance(existing, dict):
                    data = {k: v for k, v in existing.items() if isinstance(v, int)}
            except (json.JSONDecodeError, OSError, ValueError):
                data = {}
        data[session_id] = last_index
        _atomic_write(path, json.dumps(data, sort_keys=True) + "\n")


def is_interactive_session(session_jsonl: Path) -> bool:
    """Interactive sessions emit a `permission-mode` or `last-prompt` record early.

    Headless `claude -p` sessions and subagents start with other types; we
    only want to evaluate actual user conversations. We scan a bounded prefix
    because Claude Code's session JSONL layout is not strictly ordered — the
    marker may sit on line 1 or a few lines down depending on session origin
    (fresh vs resumed). `attachment` records (hook output, environment, skill
    listings) do not spend the record budget: a session started after /clear
    leads with 10-20 of them, so only a hard line cap bounds them.
    """
    try:
        with open(session_jsonl) as f:
            records = 0
            for _ in range(_INTERACTIVE_SCAN_MAX_LINES):
                if records >= _INTERACTIVE_SCAN_RECORDS:
                    return False
                line = f.readline()
                if not line:
                    return False
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    records += 1
                    continue
                if not (isinstance(d, dict) and d.get("type") == "attachment"):
                    records += 1
                if isinstance(d, dict) and d.get("type") in _INTERACTIVE_MARKERS:
                    return True
                message = _transcript_message(d)
                if isinstance(d, dict) and d.get("type") == "response_item" and message:
                    if message[0] == "user":
                        return True
        return False
    except OSError:
        return False


def _last_user_prompt(session_jsonl: Path) -> str | None:
    """Last user-typed text in the session, or None if there are none."""
    last: str | None = None
    try:
        with open(session_jsonl) as f:
            for line in f:
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                message = _transcript_message(d)
                if message is not None and message[0] == "user":
                    last = "\n".join(message[1])
    except OSError:
        return None
    return last


def _files_touched(session_jsonl: Path, limit: int = 20) -> list[str]:
    """File paths surfaced by assistant tool_use blocks (Edit/Write/Read)."""
    seen: list[str] = []
    seen_set: set[str] = set()
    try:
        with open(session_jsonl) as f:
            for line in f:
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                if d.get("type") != "assistant":
                    continue
                msg = d.get("message", {})
                content = msg.get("content", "")
                if not isinstance(content, list):
                    continue
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "tool_use":
                        continue
                    inp = block.get("input", {})
                    if not isinstance(inp, dict):
                        continue
                    path = inp.get("file_path") or inp.get("path") or ""
                    if not path or path in seen_set:
                        continue
                    seen.append(path)
                    seen_set.add(path)
    except OSError:
        return []
    return seen[-limit:]


def _current_branch(cwd: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def project_name_for_cwd(cwd: Path) -> str:
    """Canonical repository name from the common git dir, with a local fallback."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return cwd.name
    if result.returncode != 0:
        return cwd.name
    common_dir = Path(result.stdout.strip())
    return common_dir.parent.name or cwd.name


def write_slim_handoff(
    session_jsonl: Path,
    memory_dir: Path,
    cwd: str,
) -> bool:
    """Deterministic minimal handoff written when LLM evaluation is gated out.

    Captures branch, last user prompt verbatim, and files touched. Returns
    True if a handoff was written, False if there was nothing useful to record
    (no user prompts in the session) or the existing handoff.md was written by
    a session whose transcript is newer. Otherwise overwrites handoff.md, with
    the same provenance frontmatter `persist_results` writes.
    """
    last_prompt = _last_user_prompt(session_jsonl)
    if not last_prompt:
        return False

    session_id = session_jsonl.stem
    try:
        source_mtime = session_jsonl.stat().st_mtime
    except OSError:
        source_mtime = 0.0
    if _handoff_belongs_to_newer_session(memory_dir / "handoff.md", session_id, source_mtime):
        return False

    branch = _current_branch(Path(cwd)) if cwd else ""
    files = _files_touched(session_jsonl)
    written_at = datetime.now().astimezone().isoformat(timespec="seconds")

    lines: list[str] = [
        "---",
        f"session_id: {session_id}",
        f"written_at: {written_at}",
        f"source_mtime: {source_mtime:.0f}",
        f"source_jsonl: {session_jsonl}",
        "---",
        "# Handoff (slim)",
        "",
    ]
    lines.append("Compound-loop gates blocked LLM evaluation; this is a deterministic snapshot.")
    lines.append("")
    lines.append(f"- Written at: {written_at}")
    if branch:
        lines.append(f"- Branch: `{branch}`")
    lines.append("")
    lines.append("## Last user prompt")
    lines.append("")
    lines.append(last_prompt)
    lines.append("")
    if files:
        lines.append("## Files touched")
        lines.append("")
        for fp in files:
            lines.append(f"- `{fp}`")
        lines.append("")

    memory_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write(memory_dir / "handoff.md", "\n".join(lines))
    return True


def count_user_chars(session_jsonl: Path) -> int:
    """Total characters in user text messages. Used as a signal of session weight."""
    total = 0
    try:
        with open(session_jsonl) as f:
            for line in f:
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                message = _transcript_message(d)
                if message is not None and message[0] == "user":
                    total += sum(len(text) for text in message[1])
    except OSError:
        return 0
    return total


def extract_messages(session_jsonl: Path, tail: int = 20, head: int = 8) -> tuple[str, int]:
    """Extract messages from a session JSONL into a markdown summary.

    Returns (formatted_text, total_message_count). The first `head` and the
    last `tail` messages are included, the middle elided, to keep the prompt
    bounded. The head is there for `goal_declared`: a success criterion is
    stated before the work, and a tail-only window graded every long session
    that declared one up front as goal_absent.
    """
    messages: list[str] = []
    try:
        with open(session_jsonl) as f:
            for line in f:
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                message = _transcript_message(d)
                if message is not None:
                    msg_role, texts = message
                    role = "User" if msg_role == "user" else "Assistant"
                    messages.append(f"## {role}\n\n{chr(10).join(texts)}")
    except OSError:
        return "", 0
    if len(messages) <= head + tail:
        return "\n\n".join(messages), len(messages)
    omitted = len(messages) - head - tail
    kept = [*messages[:head], f"[... {omitted} messages omitted ...]", *messages[-tail:]]
    return "\n\n".join(kept), len(messages)


#: Lines scanned for the evaluator's first user message. Its transcript opens
#: with queue operations and one attachment per SessionStart hook.
_EVALUATOR_SCAN_LINES = 50


def is_evaluator_session(session_jsonl: Path) -> bool:
    """True when the transcript's first user message is the evaluator prompt."""
    try:
        with open(session_jsonl) as f:
            for _ in range(_EVALUATOR_SCAN_LINES):
                line = f.readline()
                if not line:
                    return False
                try:
                    d = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                message = _transcript_message(d)
                if message is not None and message[0] == "user":
                    return is_evaluator_prompt("\n".join(message[1]))
    except OSError:
        return False
    return False


def parse_task(task_file: Path) -> dict[str, str]:
    """Parse a `key=value` task file dropped by the Stop hook."""
    result: dict[str, str] = {}
    for line in task_file.read_text().splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            result[key.strip()] = value.strip()
    return result


def create_task(
    queue_dir: Path,
    cwd: Path,
    session_jsonl: Path,
    session_id: str,
    memory_dir: Path,
) -> Path:
    """Drop a task file in the queue. Returns its path."""
    queue_dir.mkdir(parents=True, exist_ok=True)
    short_id = session_id[:8]
    task_file = queue_dir / f"{int(time.time())}-{short_id}.task"
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    task_file.write_text(
        f"cwd={cwd}\n"
        f"session_jsonl={session_jsonl}\n"
        f"session_id={session_id}\n"
        f"memory_dir={memory_dir}\n"
        f"timestamp={timestamp}\n"
    )
    return task_file


def is_debounced(queue_dir: Path, session_id: str, window_seconds: int) -> bool:
    """True if a task for this session was queued within `window_seconds`."""
    short_id = session_id[:8]
    now = time.time()
    for f in queue_dir.glob(f"*-{short_id}.task"):
        try:
            age = now - f.stat().st_mtime
        except OSError:
            continue
        if age < window_seconds:
            return True
    return False


def last_processed_mtime(queue_dir: Path, session_id: str) -> float | None:
    """Return the mtime of the most recent processed task for `session_id`.

    None if the session has never been processed. Used to decide whether a
    new Stop event should re-run the evaluator: if the session JSONL has
    grown past a threshold since this timestamp, it's worth re-processing.
    """
    done_dir = queue_dir / "done"
    if not done_dir.is_dir():
        return None
    short_id = session_id[:8]
    best: float | None = None
    for f in done_dir.glob(f"*-{short_id}.task"):
        try:
            m = f.stat().st_mtime
        except OSError:
            continue
        if best is None or m > best:
            best = m
    return best


def should_reprocess(
    session_jsonl: Path, last_processed: float | None, min_growth_seconds: int
) -> bool:
    """True if the session is eligible for re-evaluation.

    Policy: process once if never seen; re-process only after the session's
    JSONL has grown by at least `min_growth_seconds` of wall time since the
    previous successful processing. Bounds LLM cost on long sessions.
    """
    if last_processed is None:
        return True
    try:
        session_mtime = session_jsonl.stat().st_mtime
    except OSError:
        return False
    return session_mtime - last_processed >= min_growth_seconds


def should_queue_task(
    *,
    queue_dir: Path,
    session_jsonl: Path,
    session_id: str,
    debounce_seconds: int,
    min_growth_seconds: int,
    force: bool,
) -> bool:
    """Combine debounce + growth gates, with an override for session-end paths.

    When `force=True` (e.g. the SessionEnd hook fired, or a user invoked
    `lh knowledge handoff-now`), bypass both gates: the caller is asserting
    that the session is closing and the handoff must reflect its final state.
    """
    if force:
        return True
    if is_debounced(queue_dir, session_id, debounce_seconds):
        return False
    return should_reprocess(
        session_jsonl, last_processed_mtime(queue_dir, session_id), min_growth_seconds
    )


def _frontmatter_fields(md_file: Path) -> dict[str, str] | None:
    """Scalar fields of the leading `---` block, reading no further than its close.

    None when the file has no complete frontmatter block.
    """
    fields: dict[str, str] = {}
    with md_file.open(encoding="utf-8") as fh:
        if fh.readline().strip() != "---":
            return None
        for line in fh:
            if line.strip() == "---":
                return fields
            key, sep, value = line.partition(":")
            if sep:
                fields[key.strip()] = value.strip()
    return None


def collect_existing_learnings(learnings_dir: Path, limit: int = 50) -> str:
    """Titles of the most recent active learnings, for deduplication.

    Recency is the file name order (names lead with their date). Superseded notes
    and notes with missing or malformed frontmatter are never offered.
    """
    if not learnings_dir.is_dir():
        return ""
    titles: list[str] = []
    for md_file in sorted(learnings_dir.rglob("*.md"), reverse=True):
        if md_file.name.startswith("_review-"):
            continue
        try:
            fields = _frontmatter_fields(md_file)
        except (OSError, UnicodeDecodeError):
            continue
        if fields is None or fields.get("status", "active") != "active":
            continue
        title = fields.get("title", "").strip('"')
        if title:
            titles.append(title)
        if len(titles) >= limit:
            break
    return "\n".join(f"- {t}" for t in titles)


def _active_title_index(learnings_dir: Path) -> TitleIndex:
    """Every active learning's title, keyed by its path. Reads frontmatter only."""
    index = TitleIndex()
    if not learnings_dir.is_dir():
        return index
    for md_file in sorted(learnings_dir.rglob("*.md")):
        if md_file.name.startswith("_review-"):
            continue
        try:
            fields = _frontmatter_fields(md_file)
        except (OSError, UnicodeDecodeError):
            continue
        if fields is None or fields.get("status", "active") != "active":
            continue
        title = fields.get("title", "").strip('"')
        if title:
            index.add(title, md_file)
    return index


def _append_also_seen(path: Path, line: str) -> None:
    """Add `line` to the note's `## Also seen` bullets, creating the section last.

    The section may be followed by other sections, so the line goes at the end of
    its own block, not at the end of the file. The frontmatter is never touched.
    """
    lines = path.read_text(encoding="utf-8").split("\n")
    if ALSO_SEEN_HEADING in lines:
        start = lines.index(ALSO_SEEN_HEADING)
        end = start + 1
        while end < len(lines) and not lines[end].startswith("## "):
            end += 1
        while end > start + 1 and lines[end - 1].strip() == "":
            end -= 1
        lines.insert(end, line)
        text = "\n".join(lines)
    else:
        text = "\n".join(lines).rstrip("\n") + f"\n\n{ALSO_SEEN_HEADING}\n\n{line}\n"
    _atomic_write(path, text)


def _collect_jsonl_summaries(jsonl_file: Path, limit: int = 10) -> str:
    if not jsonl_file.is_file():
        return ""
    summaries: list[str] = []
    try:
        lines = jsonl_file.read_text().splitlines()
    except OSError:
        return ""
    for line in lines[-limit:]:
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        summary = d.get("summary", "")
        if summary:
            summaries.append(f"- {summary}")
    return "\n".join(summaries)


def collect_existing_decisions(memory_dir: Path, limit: int = 10) -> str:
    return _collect_jsonl_summaries(memory_dir / "decisions.jsonl", limit)


def collect_existing_failures(memory_dir: Path, limit: int = 10) -> str:
    return _collect_jsonl_summaries(memory_dir / "failures.jsonl", limit)


def collect_recent_failures(memory_dir: Path, limit: int = 30) -> list[str]:
    """Compact one-line renderings of the last `limit` failures.jsonl entries.

    Feeds the failure-promotion section of the grading prompt (Phase 3b):
    repeated root causes become [EVITAR] claude_md_proposals. Malformed or
    summary-less lines are skipped.
    """
    path = memory_dir / "failures.jsonl"
    if not path.is_file():
        return []
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    rendered: list[str] = []
    for line in lines[-limit:]:
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(d, dict):
            continue
        summary = d.get("summary", "")
        if not summary:
            continue
        ts = d.get("ts", "")
        date = ts[:10] if len(ts) >= 10 else "unknown"
        details = []
        if d.get("root_cause"):
            details.append(f"root cause: {d['root_cause']}")
        if d.get("prevention"):
            details.append(f"prevention: {d['prevention']}")
        tail = f" ({'; '.join(details)})" if details else ""
        rendered.append(f"- {date}: {summary}{tail}")
    return rendered


#: Prompt budget for the immunity registry, in characters. Bounded by what a
#: prompt costs rather than by a rule count: a 20-rule tail hid 94% of one
#: repo's 337 rejections, and the grader re-proposed what the human had already
#: refused. Rules are short, so this admits several hundred of them.
REJECTED_PROPOSALS_MAX_CHARS = 20_000


def collect_rejected_proposals(
    memory_dir: Path, max_chars: int = REJECTED_PROPOSALS_MAX_CHARS
) -> list[str]:
    """Rule lines from claude-md.rejected.md — the immunity registry (Phase 3c).

    Returns rejected rules (rules only, no reasons) so the grading prompt can
    tell the evaluator not to re-propose them, newest last. When the registry
    exceeds `max_chars` the oldest rules are dropped: recency is the only cheap
    proxy for "about to be re-proposed" available here.
    """
    path = memory_dir / "claude-md.rejected.md"
    if not path.is_file():
        return []
    try:
        text = path.read_text()
    except OSError:
        return []
    rules = rule_lines(text)
    return _tail_within_budget(rules, max_chars)


def _tail_within_budget(rules: list[str], max_chars: int) -> list[str]:
    """The newest suffix of `rules` whose combined length fits `max_chars`."""
    kept: list[str] = []
    spent = 0
    for rule in reversed(rules):
        spent += len(rule)
        if spent > max_chars:
            break
        kept.append(rule)
    kept.reverse()
    return kept


#: Prompt budget for the pending queue, in characters. Smaller than the
#: immunity budget: the queue is meant to stay short, and a queue big enough to
#: exhaust this is itself the signal that emission should stop (see
#: `CompoundLoopConfig.max_pending_proposals`).
PENDING_PROPOSALS_MAX_CHARS = 10_000

#: Budget that admits any queue — for counting, where truncation would lie.
_UNBOUNDED = 1 << 30

#: Proposals the cap refused, one JSON record per line, next to the queue. Kept
#: out of `claude-md.proposal.md` so they do not count toward the cap, and out
#: of `claude-md.rejected.md` so the grader never reads them as refusals.
HELD_PROPOSALS_FILE = "proposals-held.jsonl"


def collect_pending_proposals(
    memory_dir: Path, max_chars: int = PENDING_PROPOSALS_MAX_CHARS
) -> list[str]:
    """Rule lines already queued in claude-md.proposal.md, newest last.

    The grader was shown decisions, failures, learnings and rejections but never
    the queue itself, so it re-proposed what was already waiting for review.
    Archived blocks (HTML comments) are not pending and are excluded.
    """
    path = memory_dir / "claude-md.proposal.md"
    if not path.is_file():
        return []
    try:
        text = path.read_text()
    except OSError:
        return []
    return _tail_within_budget(rule_lines(text), max_chars)


def build_prompt(
    project_name: str,
    cwd: str,
    session_id: str,
    timestamp: str,
    existing_decisions: str,
    existing_failures: str,
    existing_learnings: str,
    summary: str,
    captured_insights: list[Insight] | None = None,
    rejected_proposals: list[str] | None = None,
    pending_proposals: list[str] | None = None,
    recent_failures: list[str] | None = None,
    proposals_enabled: bool = True,
) -> str:
    """Build the headless-Claude prompt. Ported verbatim from the bash worker
    to preserve the calibration of the evaluator — reword with care.

    `proposals_enabled=False` is for a queue already at the cap: whatever the
    grader proposed would only be held, so the prompt neither shows the pending
    queue nor asks for `claude_md_proposals`.
    """
    insights_section = ""
    if captured_insights:
        titles = "\n".join(f"- {_first_line(i.body)}" for i in captured_insights)
        insights_section = (
            "\n## Insights already captured verbatim from this session "
            "(DO NOT re-emit as learnings):\n"
            f"{titles}\n"
        )
    rejected_section = ""
    if rejected_proposals:
        rejected = "\n".join(f"- {rule}" for rule in rejected_proposals)
        rejected_section = (
            "\n## Previously rejected proposals — do NOT re-propose rules "
            "equivalent to these:\n"
            f"{rejected}\n"
        )
    pending_section = ""
    if pending_proposals and proposals_enabled:
        pending = "\n".join(f"- {rule}" for rule in pending_proposals)
        pending_section = (
            "\n## Proposals already pending review — do NOT re-propose rules "
            "equivalent to these:\n"
            f"{pending}\n"
        )
    failures_section = ""
    if recent_failures:
        rendered_failures = "\n".join(recent_failures)
        failures_section = f"\n## Recorded failures from previous sessions:\n{rendered_failures}\n"
    if recent_failures and proposals_enabled:
        failures_section += (
            "If this session's failures, or the recorded failures above, show "
            "the same root cause occurring 2+ times, emit a claude_md_proposals "
            "entry whose rule starts with `[EVITAR]` capturing the prevention. "
            "Do not duplicate rules already proposed or listed in the rejected "
            "section.\n"
        )
    proposals_schema = proposals_rule = proposals_empty = ""
    if proposals_enabled:
        proposals_schema = (
            '\n  "claude_md_proposals": [\n'
            '    {"rule": "one-line workflow rule worth adding to this project\'s CLAUDE.md", '
            '"rationale": "why this rule belongs in CLAUDE.md specifically"}\n'
            "  ],"
        )
        proposals_rule = (
            "- claude_md_proposals: workflow rules or conventions that emerged this session "
            "and would belong as a bullet in *this project's* CLAUDE.md. Different from "
            "learnings (cross-project) and decisions (one-off). Only include if the rule is "
            "concrete, durable, and specific to how to work in this repo. Empty list `[]` if "
            "nothing qualifies — this is the common case.\n"
        )
        proposals_empty = ' "claude_md_proposals": [],'
    return f"""{EVALUATOR_PROMPT_HEAD} Analyze the conversation and output ONLY valid JSON.

Project: {project_name}
CWD: {cwd}
Session: {session_id}
Timestamp: {timestamp}

## Recent decisions already recorded (avoid duplicates):
{existing_decisions}

## Recent failures already recorded (avoid duplicates):
{existing_failures}

## Existing learnings already recorded (DO NOT repeat these or semantic equivalents):
{existing_learnings}
{insights_section}{rejected_section}{pending_section}{failures_section}
## Session conversation:
{summary}

## Output format

Return ONLY this JSON structure (no markdown fences, no explanation):
{{
  "decisions": [
    {{"summary": "...", "context": "...", "alternatives": ["..."], "rationale": "...", "tags": ["..."]}}
  ],
  "failures": [
    {{"summary": "...", "root_cause": "...", "resolution": "...", "prevention": "...", "tags": ["..."]}}
  ],
  "learnings": [
    {{"title": "...", "learning": "1-2 sentences", "context": "...", "scope": "universal|backend|infra|consulting", "tags": ["..."]}}
  ],
  "handoff": ["concrete pending item for next session"],{proposals_schema}
  "grade": {{
    "quality": "excellent|good|acceptable|poor",
    "issues": ["incomplete|hallucination|tool_misuse|missed_context|wrong_approach|inefficient|none"],
    "reasoning": "1-2 sentences on why this grade",
    "confidence": 0.0
  }},
  "goal_declared": false
}}

Rules:
- decisions: architectural or design decisions made. Skip if already in recent decisions above.
- failures: preventable errors. Skip if already in recent failures above. Include root cause and prevention. Do not record a failure for the engram/mem_save memory persistence protocol not being invoked by hand — the `engram-persist` Stop hook already persists session memory automatically on every session close, so the model not calling `mem_save`/`mem_session_summary` itself is not a preventable error. Only record a failure here if the hook itself malfunctioned (crashed, wrote nothing, cursor stuck).
- learnings: ONLY transferable knowledge useful outside this project. Universal patterns, reusable insights. Project-specific stuff goes in decisions.
{proposals_rule}- CRITICAL: Check ALL existing lists above. If a decision, failure, or learning already exists that covers the same concept (even with different wording), do NOT generate a new one. Only add genuinely new insights.
- handoff: concrete, actionable items left pending for the next session. NOT summaries of what was done. Only what remains to be done. If everything was resolved or it was just a Q&A, return [].
- grade: rate the assistant's overall performance against the user's intent. quality is one of excellent|good|acceptable|poor. issues come from this fixed taxonomy: incomplete (stopped before resolving), hallucination (invented APIs/files/tools), tool_misuse (wrong tool/args/repeated failures), missed_context (ignored a stated constraint), wrong_approach (solved a different problem), inefficient (right answer, avoidable cost), none (no issues observed). Use ["none"] when quality is excellent or good. confidence is 0.0-1.0. reasoning must reference concrete evidence from the transcript.
- goal_declared: true only if, BEFORE doing the work, the assistant stated a concrete verifiable success criterion for this session — a specific command, test, or check whose outcome would demonstrate the task is done (for example: "this is done when `pytest tests/test_foo.py` passes", or "verify by curling /health and confirming a 200"). What does NOT count: restating the user's request in different words is not a criterion; a summary of what was done written after the work is finished is not a criterion (this field asks whether a target was set before execution, not whether the result got described afterward); a vague intention such as "I'll make sure it works" or "let's get this right" is not a criterion. Use false for trivial or purely conversational sessions, or whenever no such criterion was stated.
- Empty session or just status checks? Return {{"decisions": [], "failures": [], "learnings": [], "handoff": [],{proposals_empty} "grade": {{"quality": "good", "issues": ["none"], "reasoning": "trivial session", "confidence": 0.9}}, "goal_declared": false}}
- Output ONLY the JSON object."""


def strip_markdown_fences(text: str) -> str:
    """Strip a leading/trailing ``` fence from an LLM response."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def parse_response(raw_output: str) -> dict | None:
    """Strip fences and parse the JSON payload. Returns None on failure.

    Handles three common shapes from `claude -p`:
      1. Bare JSON object
      2. ```json ... ``` fenced block at the start
      3. Prose preamble followed by a JSON object somewhere in the text
    """
    cleaned = strip_markdown_fences(raw_output)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Fallback: find the first balanced JSON object in the text.
    start = cleaned.find("{")
    if start == -1:
        return None
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(cleaned)):
        ch = cleaned[i]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(cleaned[start : i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _atomic_write(path: Path, content: str) -> None:
    """Atomic write via tempfile in the same dir + os.replace.

    iCloud/Dropbox observe a single rename event instead of an open-write-close
    window. Required whenever LEARNINGS_DIR points into a cloud-synced directory.
    The temp name is unique per call: workers of two profiles can write the
    same project memory file, and a shared name let one truncate the other's.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp, "x") as f:
            f.write(content)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _slugify(title: str, max_len: int = 50) -> str:
    slug = re.sub(r"[^a-z0-9\-_ ]", "", title.lower()).strip().replace(" ", "-")
    return slug[:max_len] or "untitled"


def origin_host() -> str:
    """Slugified first label of the machine's hostname.

    Used to make learning filenames unique per writer. An empty result is a hard
    error: an unsuffixed name is precisely the cross-machine collision this
    prevents.
    """
    label = platform.node().split(".")[0]
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    if not slug:
        raise ValueError(f"cannot derive an origin host slug from {platform.node()!r}")
    return slug


def _task_now(timestamp: str) -> datetime:
    """The task's own timestamp as the clock, falling back to the wall clock."""
    try:
        stamp = datetime.fromisoformat(timestamp)
    except ValueError:
        return datetime.now(UTC)
    return stamp if stamp.tzinfo is not None else stamp.replace(tzinfo=UTC)


def _expiry_line(count: int, max_age_days: int | None) -> str:
    return f"claude_md_proposals: expired {count} (> {max_age_days} d)"


def persist_results(
    data: dict,
    memory_dir: Path,
    learnings_dir: Path,
    project_name: str,
    timestamp: str,
    *,
    session_id: str = "",
    session_jsonl: Path | None = None,
    max_pending_proposals: int | None = None,
    proposal_max_age_days: int | None = None,
    agent: str = "unknown",
) -> list[str]:
    """Persist decisions/failures/learnings/handoff. Returns a list of summaries
    of what was written, suitable for logging. Atomic writes everywhere."""
    memory_dir.mkdir(parents=True, exist_ok=True)
    wrote: list[str] = []

    for d in data.get("decisions", []):
        entry = {
            "ts": timestamp,
            "type": "decision",
            "summary": d.get("summary", ""),
            "context": d.get("context", ""),
            "alternatives": d.get("alternatives", []),
            "rationale": d.get("rationale", ""),
            "project": project_name,
            "tags": d.get("tags", []),
        }
        with open(memory_dir / "decisions.jsonl", "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        wrote.append(f"decision: {d.get('summary', '')[:60]}")

    seen_failures = _session_failure_tokens(memory_dir, session_id)
    for fe in data.get("failures", []):
        tokens = _failure_tokens(str(fe.get("summary", "")))
        if any(_jaccard(tokens, prior) >= FAILURE_DEDUPE_JACCARD for prior in seen_failures):
            wrote.append(
                f"failure: skipped duplicate of this session ({fe.get('summary', '')[:60]})"
            )
            continue
        seen_failures.append(tokens)
        entry = {
            "ts": timestamp,
            "type": "failure",
            "session_id": session_id,
            "summary": fe.get("summary", ""),
            "root_cause": fe.get("root_cause", ""),
            "resolution": fe.get("resolution", ""),
            "prevention": fe.get("prevention", ""),
            "project": project_name,
            "tags": fe.get("tags", []),
        }
        with open(memory_dir / "failures.jsonl", "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        wrote.append(f"failure: {fe.get('summary', '')[:60]}")

    date_str = timestamp[:10] if len(timestamp) >= 10 else "unknown"
    year_month = date_str[:7]
    month_bucket = learnings_dir / year_month

    title_index: TitleIndex | None = None
    for learning in data.get("learnings", []):
        title = learning.get("title", "untitled")
        filepath = month_bucket / f"{date_str}-{_slugify(title)}-{origin_host()}.md"
        if filepath.exists():
            continue
        if title_index is None:
            title_index = _active_title_index(learnings_dir)
        match = title_index.closest(title)
        if match is not None and match[1] >= DUPLICATE_TITLE_THRESHOLD:
            # `learnings_dir` is shared by every project and profile: the read
            # and the replace of the note must not interleave with another worker's.
            with memory_dir_lock(learnings_dir):
                _append_also_seen(match[0], f"- {title} ({date_str}, {agent}, {origin_host()})")
            wrote.append(f"learning dedup: {title[:60]} -> {match[0]}")
            continue
        tags_json = json.dumps(learning.get("tags", []))
        scope = learning.get("scope", "universal")
        content = f"""---
title: "{title}"
origin: {project_name}
origin_session: {date_str}
tags: {tags_json}
scope: {scope}
agent: {agent}
host: {origin_host()}
status: active
deprecated_by: null
deprecated_on: null
deprecated_reason: null
---

## Learning

{learning.get("learning", "")}

## Context

{learning.get("context", "")}
"""
        _atomic_write(filepath, content)
        title_index.add(title, filepath)
        wrote.append(f"learning: {title[:60]}")

    grade = data.get("grade")
    if isinstance(grade, dict) and grade.get("quality"):
        grade_entry = {
            "ts": timestamp,
            "type": "grade",
            "session_id": session_id,
            "project": project_name,
            "quality": grade.get("quality", ""),
            "issues": grade.get("issues", []),
            "reasoning": grade.get("reasoning", ""),
            "confidence": grade.get("confidence", 0.0),
        }
        with open(memory_dir / "grades.jsonl", "a") as f:
            f.write(json.dumps(grade_entry, ensure_ascii=False) + "\n")
        wrote.append(f"grade: {grade.get('quality', '')}")

    proposals = [
        p for p in data.get("claude_md_proposals", []) if isinstance(p, dict) and p.get("rule")
    ]
    if proposals:
        proposal_file = memory_dir / "claude-md.proposal.md"
        with memory_dir_lock(memory_dir):
            # Before the cap check, so a slot an old proposal frees is used by this run.
            expired = expire_pending(memory_dir, proposal_max_age_days, _task_now(timestamp))
            if expired:
                wrote.append(_expiry_line(len(expired), proposal_max_age_days))
            queued = len(collect_pending_proposals(memory_dir, max_chars=_UNBOUNDED))
            if (
                max_pending_proposals is not None
                and queued + len(proposals) > max_pending_proposals
            ):
                with open(memory_dir / HELD_PROPOSALS_FILE, "a") as f:
                    for p in proposals:
                        held = {
                            "ts": timestamp,
                            "rule": p.get("rule", ""),
                            "rationale": p.get("rationale", ""),
                            "project": project_name,
                        }
                        f.write(json.dumps(held, ensure_ascii=False) + "\n")
                wrote.append(
                    f"claude_md_proposals: halted ({queued} pending + {len(proposals)} new "
                    f"> cap {max_pending_proposals}), held {len(proposals)}"
                )
            else:
                block_lines = [f"## {timestamp}\n"]
                for p in proposals:
                    block_lines.append(f"- **Rule:** {p.get('rule', '')}")
                    rationale = p.get("rationale", "")
                    if rationale:
                        block_lines.append(f"  - **Rationale:** {rationale}")
                block_lines.append("")
                block = "\n".join(block_lines)
                if proposal_file.exists():
                    existing = proposal_file.read_text()
                    _atomic_write(proposal_file, existing + "\n" + block)
                else:
                    header = (
                        "<!-- claude-md proposals (append-only). "
                        "Review and merge into CLAUDE.md or discard. -->\n\n"
                    )
                    _atomic_write(proposal_file, header + block)
                wrote.append(f"claude_md_proposals: {len(proposals)}")

    handoff_file = memory_dir / "handoff.md"
    handoff_items = data.get("handoff", [])
    source_mtime = 0.0
    if session_jsonl is not None:
        try:
            source_mtime = session_jsonl.stat().st_mtime
        except OSError:
            source_mtime = 0.0
    if _handoff_belongs_to_newer_session(handoff_file, session_id, source_mtime):
        wrote.append("handoff: kept, a more recent session wrote it")
    elif handoff_items:
        lines = "\n".join(f"- {item}" for item in handoff_items)
        body = f"Pendiente para próxima sesión:\n{lines}\n"
        if session_id and session_jsonl is not None:
            frontmatter = (
                "---\n"
                f"session_id: {session_id}\n"
                f"written_at: {timestamp}\n"
                f"source_mtime: {source_mtime:.0f}\n"
                f"source_jsonl: {session_jsonl}\n"
                "---\n"
            )
            body = frontmatter + body
        _atomic_write(handoff_file, body)
        wrote.append(f"handoff: {len(handoff_items)} items")
    elif handoff_file.exists():
        handoff_file.unlink()

    return wrote


def _handoff_belongs_to_newer_session(
    handoff_file: Path, session_id: str, source_mtime: float
) -> bool:
    """True when `handoff_file` was written from a different session whose
    transcript was newer than this one's.

    One queue per agent drains in its own order, so a worker can reach an old
    session's task hours after another agent's worker wrote a newer handoff.
    """
    if not session_id or not source_mtime:
        return False
    try:
        text = handoff_file.read_text()
    except OSError:
        return False
    meta, _ = parse_handoff_frontmatter(text)
    if meta.get("session_id", "") in ("", session_id):
        return False
    try:
        existing_mtime = float(meta.get("source_mtime", "0") or 0)
    except ValueError:
        return False
    return existing_mtime > source_mtime


def parse_handoff_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split a handoff.md into (metadata, body_without_frontmatter).

    Returns an empty metadata dict if the file has no leading `---` block.
    """
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta_block = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, str] = {}
    for line in meta_block.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, body


def is_weak_grade(grade: dict) -> bool:
    """A grade worth a human's attention: poor, or acceptable with real issues."""
    issues = grade.get("issues")
    real = [i for i in issues if i and i != "none"] if isinstance(issues, list) else []
    quality = grade.get("quality", "")
    return quality == "poor" or (quality == "acceptable" and bool(real))


class TaskOutcome:
    """Result of processing a single task — pure data for logging and tests."""

    def __init__(
        self,
        skipped: str | None = None,
        wrote: list[str] | None = None,
    ) -> None:
        self.skipped = skipped
        self.wrote = wrote or []

    @property
    def was_processed(self) -> bool:
        return self.skipped is None


def _db_path() -> Path:
    from lazy_harness.monitoring.db import resolve_db_path

    return resolve_db_path()


def _record_goal_verdict(data: dict, *, session_id: str, cwd: str) -> None:
    """Record the worker's goal_declared/goal_absent verdict into loop_events.

    The grading JSON is untrusted LLM output: a missing or wrong-typed
    `goal_declared` field must degrade silently rather than emit a guessed
    verdict or crash the worker.

    Idempotent across reprocessing: `MetricsDB.clear_goal_verdict` deletes
    any prior verdict for this session before the new one is inserted, so a
    session that grows and gets re-evaluated (`should_reprocess`) still
    contributes exactly one row toward the goal_declared/goal_absent ratio —
    the most recent processing's verdict is the one that counts.

    Fail-soft like every other metrics write in this codebase: a DB error
    here must not stop the rest of process_task's persistence.
    """
    goal_declared = data.get("goal_declared")
    if not isinstance(goal_declared, bool):
        return
    kind = "goal_declared" if goal_declared else "goal_absent"
    try:
        from lazy_harness.hooks.builtins._shared import profile_name, project_key
        from lazy_harness.monitoring.db import MetricsDB

        db = MetricsDB(_db_path())
        db.clear_goal_verdict(session_id)
        db.record_loop_event(
            session=session_id,
            kind=kind,
            project=project_key(Path(cwd)) if cwd else "",
            profile=profile_name(),
        )
    except Exception:  # noqa: BLE001 — a metrics write must not break the worker
        pass


def _record_agent_dispatches(session_jsonl: Path, *, session_id: str, cwd: str) -> None:
    """Record one `agent_dispatched` loop event per Task dispatch in the transcript.

    Idempotent across reprocessing the same way as `_record_goal_verdict`:
    `MetricsDB.clear_agent_dispatches` deletes any prior dispatch rows for
    this session before the fresh scan's rows are inserted, so a session
    reprocessed as it grows (`should_reprocess`) still contributes exactly
    the dispatch count of its latest scan — never a running sum across scans.

    Fail-soft like every other metrics write in this codebase: a DB error
    here must not stop the rest of process_task's persistence.
    """
    dispatches = extract_agent_dispatches(session_jsonl)
    try:
        from lazy_harness.hooks.builtins._shared import profile_name, project_key
        from lazy_harness.monitoring.db import MetricsDB

        db = MetricsDB(_db_path())
        db.clear_agent_dispatches(session_id)
        project = project_key(Path(cwd)) if cwd else ""
        profile = profile_name()
        for dispatch in dispatches:
            detail = json.dumps({"model": dispatch.model, "subagent_type": dispatch.subagent_type})
            db.record_loop_event(
                session=session_id,
                kind="agent_dispatched",
                project=project,
                profile=profile,
                detail=detail,
            )
    except Exception:  # noqa: BLE001 — a metrics write must not break the worker
        pass


def process_task(
    task_file: Path,
    cfg: Config,
    learnings_dir: Path,
    *,
    agent: str = "unknown",
) -> TaskOutcome:
    """Process one queued task, routing inference through the `distill` role (ADR-039).

    `agent` is the adapter name the worker resolved from its `--profile`; it is
    stamped on every learning written and is `unknown` when nobody said.
    """
    cl = cfg.compound_loop
    meta = parse_task(task_file)
    session_jsonl = Path(meta.get("session_jsonl", ""))
    session_id = meta.get("session_id", "")
    cwd = meta.get("cwd", "")
    memory_dir = Path(meta.get("memory_dir", ""))
    timestamp = meta.get("timestamp", "")

    if not session_jsonl.is_file():
        return TaskOutcome(skipped=f"session JSONL not found: {session_jsonl}")

    # Before any gate that can write a slim handoff: the evaluator's own
    # `claude -p` transcript looks interactive (`last-prompt` is written in
    # headless runs too) and would replace the real session's handoff.
    if is_evaluator_session(session_jsonl):
        return TaskOutcome(skipped=f"evaluator session: {session_id[:8]}")

    if not is_interactive_session(session_jsonl):
        return TaskOutcome(skipped=f"non-interactive: {session_id[:8]}")

    _record_agent_dispatches(session_jsonl, session_id=session_id, cwd=cwd)

    cursor = _read_insight_cursor(memory_dir, session_id)
    insights = extract_insights(session_jsonl, since_index=cursor + 1)
    persisted_insights = persist_insights(memory_dir, insights) if insights else []
    if insights:
        last_idx = max(i.message_index for i in insights)
        _write_insight_cursor(memory_dir, session_id, last_idx)
    insight_bypass = bool(insights)

    user_chars = count_user_chars(session_jsonl)
    if user_chars < cl.min_user_chars and not insight_bypass:
        if cl.slim_handoff_enabled:
            write_slim_handoff(session_jsonl, memory_dir, cwd)
        return TaskOutcome(skipped=f"{user_chars} user chars (min {cl.min_user_chars})")

    summary, msg_count = extract_messages(session_jsonl)
    if (not summary or msg_count < cl.min_messages) and not insight_bypass:
        if cl.slim_handoff_enabled:
            write_slim_handoff(session_jsonl, memory_dir, cwd)
        return TaskOutcome(skipped=f"{msg_count} messages (min {cl.min_messages})")

    existing_decisions = collect_existing_decisions(memory_dir)
    existing_failures = collect_existing_failures(memory_dir)
    project_name = project_name_for_cwd(Path(cwd))
    existing_learnings = collect_existing_learnings(learnings_dir)
    # Expiry runs here as well as in persist_results: a full queue suppresses
    # proposals, so persist_results would never see one and the queue would
    # stay full for good.
    with memory_dir_lock(memory_dir):
        expired = expire_pending(memory_dir, cl.proposal_max_age_days, _task_now(timestamp))
        queue_full = (
            cl.max_pending_proposals is not None
            and len(collect_pending_proposals(memory_dir, max_chars=_UNBOUNDED))
            >= cl.max_pending_proposals
        )
    prompt = build_prompt(
        project_name,
        cwd,
        session_id,
        timestamp,
        existing_decisions,
        existing_failures,
        existing_learnings,
        summary,
        rejected_proposals=collect_rejected_proposals(memory_dir),
        pending_proposals=collect_pending_proposals(memory_dir),
        recent_failures=collect_recent_failures(memory_dir),
        proposals_enabled=not queue_full,
    )

    result = run_inference(prompt, role="distill", cfg=cfg, timeout=cl.timeout_seconds)
    if not result.success:
        if cl.slim_handoff_enabled:
            write_slim_handoff(session_jsonl, memory_dir, cwd)
        kind = result.error.kind if result.error is not None else "unknown"
        backend_name = result.backend or "backend"
        return TaskOutcome(skipped=f"{backend_name} {kind} for {session_id[:8]}")
    raw_output = result.output

    data = parse_response(raw_output)
    if data is None:
        snippet = raw_output[:200].replace("\n", " ")
        return TaskOutcome(skipped=f"JSON parse failed for {session_id[:8]} — raw: {snippet}")

    _record_goal_verdict(data, session_id=session_id, cwd=cwd)
    if not cl.grading_enabled:
        data.pop("grade", None)

    wrote = persist_results(
        data,
        memory_dir,
        learnings_dir,
        project_name,
        timestamp,
        session_id=session_id,
        session_jsonl=session_jsonl,
        max_pending_proposals=cl.max_pending_proposals,
        proposal_max_age_days=cl.proposal_max_age_days,
        agent=agent,
    )

    if expired:
        wrote.insert(0, _expiry_line(len(expired), cl.proposal_max_age_days))
    if persisted_insights:
        wrote.append(f"insights: {len(persisted_insights)}")

    return TaskOutcome(wrote=wrote)


def move_to_done(queue_dir: Path, task_file: Path) -> bool:
    try:
        os.utime(task_file, None, follow_symlinks=False)
        done_dir = queue_dir / "done"
        done_dir.mkdir(parents=True, exist_ok=True)
        completed = done_dir / task_file.name
        shutil.move(str(task_file), str(completed))
    except OSError:
        return False
    return True
