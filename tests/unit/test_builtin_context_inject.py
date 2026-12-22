"""Tests for built-in context-inject hook."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from lazy_harness.core.config import ProfileEntry
from lazy_harness.hooks.builtins.context_inject import (
    _compose_banner,
    _profile_for_config_dir,
    _strip_intro_lines,
    _truncate_body,
    episodic_context,
    handoff_context,
    last_session_context,
    lazynorth_context,
    proposals_context,
    proposals_summary_line,
    repo_map_context,
)

#: The command the agent runs, not the module: `context-inject` is migrated, so
#: its `main()` takes an event and the file has no `__main__` block to reach.
#: `-c` rather than the `lh` console script, which the pinned PATH may not have.
_HOOK_COMMAND = [
    sys.executable,
    "-c",
    "from lazy_harness.cli.main import cli; cli()",
    "hook",
    "context-inject",
]


def test_context_inject_returns_json(tmp_path: Path) -> None:
    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
    )
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert "hookSpecificOutput" in output
    hso = output["hookSpecificOutput"]
    assert hso["hookEventName"] == "SessionStart"
    assert "additionalContext" in hso


def test_the_banner_is_emitted_where_claude_code_reads_it(tmp_path: Path) -> None:
    """`_compose_banner` was unit-tested, but nothing asserted where the banner
    landed in the payload — which is how it shipped nested inside
    `hookSpecificOutput`, parsed without error and discarded, for four releases.
    Testing a composer is not testing its wiring."""
    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
    )
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert output["systemMessage"], "the banner must be a top-level field"
    assert "systemMessage" not in output["hookSpecificOutput"], (
        "hookSpecificOutput accepts exactly additionalContext, permissionDecision, "
        "permissionDecisionReason and updatedInput; anything else is discarded"
    )


def test_context_inject_includes_git_info(tmp_path: Path) -> None:
    subprocess.run(["git", "init"], cwd=str(tmp_path), capture_output=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=str(tmp_path),
        capture_output=True,
        env={
            **__import__("os").environ,
            "GIT_AUTHOR_NAME": "test",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "test",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )

    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
    )
    assert result.returncode == 0
    output = json.loads(result.stdout)
    ctx = output["hookSpecificOutput"]["additionalContext"]
    assert "Branch:" in ctx or "branch" in ctx.lower()


def test_last_session_context_picks_most_recent(tmp_path: Path) -> None:
    sessions = tmp_path / "sessions"
    (sessions / "2026-03").mkdir(parents=True)
    (sessions / "2026-04").mkdir(parents=True)
    old = sessions / "2026-03" / "2026-03-01-aaaa.md"
    old.write_text(
        "---\nproject_key: github.com/team/my-proj\nsource_identity: work\n"
        "date: 2026-03-01 10:00\nmessages: 10\n---\n\n"
        "## User\n\nfirst task\n"
    )
    new = sessions / "2026-04" / "2026-04-10-bbbb.md"
    new.write_text(
        "---\nproject_key: github.com/team/my-proj\nsource_identity: work\n"
        "date: 2026-04-10 09:00\nmessages: 42\n---\n\n"
        "## User\n\ndebug the broken hook\n"
    )
    import os
    import time

    now = time.time()
    os.utime(old, (now - 3600, now - 3600))
    os.utime(new, (now, now))

    result = last_session_context(sessions, "github.com/team/my-proj", identity="work")
    assert "2026-04-10 09:00" in result
    assert "42 messages" in result
    assert "debug the broken hook" in result


def test_last_session_context_filters_by_project(tmp_path: Path) -> None:
    sessions = tmp_path / "sessions"
    (sessions / "2026-04").mkdir(parents=True)
    (sessions / "2026-04" / "a.md").write_text(
        "---\nproject: other-proj\ndate: 2026-04-10\nmessages: 1\n---\n\n## User\n\nhi\n"
    )
    assert last_session_context(sessions, "my-proj") == ""


def test_last_session_context_truncates_long_user_message(tmp_path: Path) -> None:
    sessions = tmp_path / "sessions"
    (sessions / "2026-04").mkdir(parents=True)
    long_msg = "a" * 120
    (sessions / "2026-04" / "a.md").write_text(
        "---\nproject_key: github.com/team/p\nsource_identity: work\n"
        f"date: 2026-04-10\nmessages: 5\n---\n\n## User\n\n{long_msg}\n"
    )
    result = last_session_context(sessions, "github.com/team/p", identity="work")
    assert '..."' in result


def test_strip_intro_lines_removes_frontmatter_and_h1() -> None:
    text = (
        "---\n"
        "title: test\n"
        "tags: [a]\n"
        "---\n"
        "\n"
        "# Big title\n"
        "Brújula estratégica overview\n"
        "\n"
        "## Principios\n"
        "Content line one\n"
        "Content line two\n"
    )
    out = _strip_intro_lines(text, extra_skip_prefixes=("Brújula estratégica",))
    assert "title: test" not in out
    assert "# Big title" not in "\n".join(out)
    assert any("Brújula estratégica" in line for line in out) is False
    assert "## Principios" in out
    assert "Content line one" in out


def test_lazynorth_context_combines_universal_and_profile(tmp_path: Path) -> None:
    root = tmp_path / "LazyNorth"
    root.mkdir()
    (root / "LazyNorth.md").write_text(
        "---\ntitle: x\n---\n\n# Top\n\n## Principios\n- no1\n- no2\n"
    )
    (root / "LazyNorth-Lazy.md").write_text(
        "---\ntitle: y\n---\n\n# Lazy\n\n## Goals\n- ship harness\n"
    )
    result = lazynorth_context(root, "LazyNorth.md", "LazyNorth-Lazy.md")
    assert "## Principios" in result
    assert "## Goals" in result
    assert "ship harness" in result


def test_lazynorth_context_handles_missing_profile_doc(tmp_path: Path) -> None:
    root = tmp_path / "LazyNorth"
    root.mkdir()
    (root / "LazyNorth.md").write_text("---\n---\n\n## Section\n- point\n")
    result = lazynorth_context(root, "LazyNorth.md", "")
    assert "## Section" in result


def test_lazynorth_context_missing_root(tmp_path: Path) -> None:
    assert lazynorth_context(tmp_path / "nope", "x.md", "") == ""


def test_profile_for_config_dir_matches(tmp_path: Path) -> None:
    lazy_dir = tmp_path / "claude-lazy"
    lazy_dir.mkdir()
    flex_dir = tmp_path / "claude-flex"
    flex_dir.mkdir()
    profiles = {
        "lazy": ProfileEntry(config_dir=str(lazy_dir), lazynorth_doc="LazyNorth-Lazy.md"),
        "flex": ProfileEntry(config_dir=str(flex_dir), lazynorth_doc="LazyNorth-Flex.md"),
    }
    name, doc = _profile_for_config_dir(str(lazy_dir), profiles)
    assert name == "lazy"
    assert doc == "LazyNorth-Lazy.md"

    name, doc = _profile_for_config_dir(str(flex_dir), profiles)
    assert name == "flex"
    assert doc == "LazyNorth-Flex.md"


def test_profile_for_config_dir_no_match() -> None:
    profiles: dict[str, ProfileEntry] = {
        "lazy": ProfileEntry(config_dir="/some/other/path"),
    }
    assert _profile_for_config_dir("/tmp/unknown", profiles) == ("", "")


def test_compose_banner_with_all_parts() -> None:
    git = "Branch: main\nLast commit: abc hello"
    session = 'Last session: 2026-04-10 (42 messages)\nWorking on: "fix bug"'
    handoff = "do stuff"
    banner = _compose_banner(git, session, handoff)
    assert "on main" in banner
    assert "Last session: 2026-04-10 (42 messages)" in banner
    assert "has handoff notes" in banner


def test_compose_banner_empty() -> None:
    assert _compose_banner("", "", "") == "Session context loaded (new project)"


def test_truncate_body_drops_episodic_first() -> None:
    git = "## Git\nbranch"
    north = "## LazyNorth\n" + "n" * 500
    session = "## Last session\nshort"
    handoff = "## Handoff\nh"
    episodic = "## Recent history\n" + "e" * 500

    full = _truncate_body(3000, git, north, session, handoff, episodic)
    assert "## Recent history" in full  # fits under 3000

    trimmed = _truncate_body(800, git, north, session, handoff, episodic)
    assert "## Recent history" not in trimmed
    assert "## LazyNorth" in trimmed


def test_truncate_body_extreme() -> None:
    git = "## Git\nbranch"
    big_north = "## LazyNorth\n" + "n" * 5000
    big_episodic = "## Recent history\n" + "e" * 5000
    result = _truncate_body(100, git, big_north, "", "", big_episodic)
    assert "## Git" in result
    assert "## LazyNorth" not in result


def test_truncate_body_emits_banner_when_episodic_dropped() -> None:
    git = "## Git\nbranch"
    north = "## LazyNorth\n" + "n" * 500
    session = "## Last session\nshort"
    handoff = "## Handoff from last session\nh"
    episodic = "## Recent history\n" + "e" * 500

    result = _truncate_body(800, git, north, session, handoff, episodic)

    first_line = result.splitlines()[0]
    assert first_line.startswith("[truncated:")
    assert "Recent history" in first_line
    assert "800-char budget" in first_line


def test_truncate_body_no_banner_when_body_fits() -> None:
    git = "## Git\nbranch"
    full = _truncate_body(3000, git, "", "", "", "")
    assert not full.startswith("[truncated:")


def test_context_inject_config_qmd_suggest_defaults() -> None:
    from lazy_harness.core.config import ContextInjectConfig

    cfg = ContextInjectConfig()
    assert cfg.qmd_suggest_enabled is True
    assert cfg.qmd_suggest_top_k == 3


def test_context_inject_config_graphify_surface_default_is_true() -> None:
    from lazy_harness.core.config import ContextInjectConfig

    cfg = ContextInjectConfig()
    assert cfg.graphify_surface_enabled is True


def test_context_inject_includes_graphify_summary_when_graph_is_fresh(
    tmp_path: Path,
) -> None:
    """Black-box: hook subprocess sees a fresh graph.json and emits the summary."""
    import os as _os
    import time as _time

    subprocess.run(["git", "init"], cwd=str(tmp_path), capture_output=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=str(tmp_path),
        capture_output=True,
        env={
            **_os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )
    out = tmp_path / "graphify-out"
    out.mkdir()
    (out / "graph.json").write_text(
        json.dumps(
            {
                "nodes": [
                    {"id": "x", "community": 0},
                    {"id": "y", "community": 0},
                    {"id": "z", "community": 1},
                ],
                "edges": [],
            }
        )
    )
    fresh_ts = _time.time() + 5
    _os.utime(out / "graph.json", (fresh_ts, fresh_ts))

    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
    )
    assert result.returncode == 0
    ctx = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "## Code structure" in ctx
    assert "3 nodes" in ctx


def test_qmd_suggest_context_returns_empty_when_no_hits(monkeypatch) -> None:
    from lazy_harness.hooks.builtins import context_inject as mod

    monkeypatch.setattr("lazy_harness.knowledge.qmd.query", lambda *a, **kw: [])
    assert mod.qmd_suggest_context("anything", top_k=3) == ""


def test_qmd_suggest_context_formats_hits_as_markdown(monkeypatch) -> None:
    from lazy_harness.hooks.builtins import context_inject as mod
    from lazy_harness.knowledge.qmd import QmdHit

    hits = [
        QmdHit(file="qmd://col/a.md", title="Auth notes", score=0.91),
        QmdHit(file="qmd://col/b.md", title="OAuth flow", score=0.87),
    ]
    monkeypatch.setattr("lazy_harness.knowledge.qmd.query", lambda *a, **kw: hits)
    out = mod.qmd_suggest_context("auth", top_k=3, collection="col")
    assert "Auth notes" in out
    assert "OAuth flow" in out
    assert "qmd://col/a.md" in out


def test_qmd_suggest_context_returns_empty_for_blank_query(monkeypatch) -> None:
    from lazy_harness.hooks.builtins import context_inject as mod

    called = {"n": 0}

    def fake_query(*a, **kw):
        called["n"] += 1
        return []

    monkeypatch.setattr("lazy_harness.knowledge.qmd.query", fake_query)
    assert mod.qmd_suggest_context("", top_k=3) == ""
    assert called["n"] == 0


def test_graphify_section_ignores_a_docs_only_head_newer_than_the_graph(tmp_path: Path) -> None:
    import os as _os

    from lazy_harness.hooks.builtins.context_inject import graphify_section

    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str, ts: int) -> None:
        env = {
            **_os.environ,
            "GIT_AUTHOR_DATE": f"@{ts} +0000",
            "GIT_COMMITTER_DATE": f"@{ts} +0000",
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        }
        subprocess.run(["git", *args], cwd=str(repo), capture_output=True, env=env, check=True)

    git("init", ts=1_700_000_000)
    (repo / "app.py").write_text("x = 1\n")
    git("add", "app.py", ts=1_700_000_000)
    git("commit", "-m", "code", ts=1_700_000_000)
    out = repo / "graphify-out"
    out.mkdir()
    graph = out / "graph.json"
    graph.write_text(json.dumps({"nodes": [], "edges": []}))
    _os.utime(graph, (1_700_000_010, 1_700_000_010))
    (repo / "NOTES.md").write_text("docs\n")
    git("add", "NOTES.md", ts=1_700_000_100)
    git("commit", "-m", "docs", ts=1_700_000_100)

    assert "stale" not in graphify_section(out, repo).lower()


def test_graphify_section_banner_names_the_last_code_commit(tmp_path: Path) -> None:
    import os as _os

    from lazy_harness.hooks.builtins.context_inject import graphify_section

    repo = tmp_path / "repo"
    repo.mkdir()
    code_ts = 1_700_000_000  # 2023-11-14
    docs_ts = 1_800_000_000  # 2027-01-15

    def git(*args: str, ts: int) -> None:
        env = {
            **_os.environ,
            "GIT_AUTHOR_DATE": f"@{ts} +0000",
            "GIT_COMMITTER_DATE": f"@{ts} +0000",
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        }
        subprocess.run(["git", *args], cwd=str(repo), capture_output=True, env=env, check=True)

    git("init", ts=code_ts)
    (repo / "app.py").write_text("x = 1\n")
    git("add", "app.py", ts=code_ts)
    git("commit", "-m", "code", ts=code_ts)
    (repo / "NOTES.md").write_text("docs\n")
    git("add", "NOTES.md", ts=docs_ts)
    git("commit", "-m", "docs", ts=docs_ts)
    out = repo / "graphify-out"
    out.mkdir()
    graph = out / "graph.json"
    graph.write_text(json.dumps({"nodes": [], "edges": []}))
    _os.utime(graph, (code_ts - 86400 * 30, code_ts - 86400 * 30))

    section = graphify_section(out, repo)

    assert "stale" in section.lower()
    assert "last code commit 2023-11-14" in section
    assert "2027" not in section


def test_graphify_section_returns_empty_when_graph_missing(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    assert graphify_section(tmp_path / "no-such-out", tmp_path) == ""


def test_graphify_section_emits_staleness_banner_when_graph_older_than_head(
    tmp_path: Path,
) -> None:
    import os as _os
    import time as _time

    from lazy_harness.hooks.builtins.context_inject import graphify_section

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=str(repo), capture_output=True)
    (repo / "app.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "app.py"], cwd=str(repo), capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=str(repo),
        capture_output=True,
        env={
            **_os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )
    out = repo / "graphify-out"
    out.mkdir()
    graph = out / "graph.json"
    graph.write_text(json.dumps({"nodes": [], "edges": []}))
    old_ts = _time.time() - 86400
    _os.utime(graph, (old_ts, old_ts))

    section = graphify_section(out, repo)
    assert "stale" in section.lower()
    assert "/graphify" in section


def _fresh_graph_repo(tmp_path: Path, graph: dict) -> tuple[Path, Path]:
    import os as _os
    import time as _time

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=str(repo), capture_output=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=str(repo),
        capture_output=True,
        env={
            **_os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )
    out = repo / "graphify-out"
    out.mkdir()
    graph_json = out / "graph.json"
    graph_json.write_text(json.dumps(graph))
    fresh_ts = _time.time() + 5
    _os.utime(graph_json, (fresh_ts, fresh_ts))
    return out, repo


def _code(nid: str, label: str, source_file: str, line: int) -> dict:
    return {
        "id": nid,
        "label": label,
        "source_file": source_file,
        "source_location": f"L{line}",
        "file_type": "code",
    }


def _hub_graph() -> dict:
    """sym{i} calls 6 - i leaves of its own, so sym0 is the top hub and sym5 falls
    off the top five. The file node `contains` every leaf and outranks them all
    on raw degree, which is exactly why structural edges do not count."""
    nodes = [_code("file", "a.py", "src/a.py", 1)]
    nodes += [_code(f"s{i}", f"sym{i}()", "src/a.py", 10 + i) for i in range(6)]
    links: list[dict] = []
    for i in range(6):
        for j in range(6 - i):
            leaf = f"leaf{i}_{j}"
            nodes.append(_code(leaf, f"{leaf}()", "src/b.py", 100 + 10 * i + j))
            links.append({"source": f"s{i}", "target": leaf, "relation": "calls"})
            links.append({"source": "file", "target": leaf, "relation": "contains"})
    return {"nodes": nodes, "links": links}


def test_graphify_section_names_the_top_hubs_with_their_locations(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    out, repo = _fresh_graph_repo(tmp_path, _hub_graph())

    section = graphify_section(out, repo)

    assert section.startswith("## Code structure")
    assert "sym0() — src/a.py:10" in section
    assert "sym4() — src/a.py:14" in section
    assert "sym5()" not in section
    assert "a.py — " not in section, "a file node is not a hub"


def test_graphify_section_gives_example_commands_and_when_to_use(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    out, repo = _fresh_graph_repo(tmp_path, _hub_graph())

    section = graphify_section(out, repo)

    assert 'graphify explain "sym0()"' in section
    assert 'graphify path "sym0()" "sym1()"' in section
    assert "who calls X" in section
    assert "MANDATORY" not in section


def test_graphify_section_without_code_symbols_falls_back_to_counts(tmp_path: Path) -> None:
    """graphify 0.9.67 writes `links`; reading `edges` printed `0 edges`."""
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    graph = {
        "nodes": [{"id": "x"}, {"id": "y"}],
        "links": [{"source": "x", "target": "y", "relation": "references"}],
    }
    out, repo = _fresh_graph_repo(tmp_path, graph)

    section = graphify_section(out, repo)

    assert section == "## Code structure\n- 2 nodes · 1 edges"


def test_graphify_section_replaces_the_count_line_when_it_has_hubs(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    out, repo = _fresh_graph_repo(tmp_path, _hub_graph())

    assert " nodes · " not in graphify_section(out, repo)


def test_truncate_body_includes_suggest_section_when_body_fits() -> None:
    git = "## Git\nbranch"
    suggest = "## Relevant vault notes\n- [a](qmd://a.md)"
    episodic = "## Recent history\nrecent"

    full = _truncate_body(3000, git, "", "", "", episodic, suggest_section=suggest)
    assert "## Relevant vault notes" in full
    assert "## Recent history" in full
    # Order: suggest before episodic per ADR-030 G3
    assert full.index("## Relevant vault notes") < full.index("## Recent history")


def test_context_inject_includes_qmd_suggest_section_when_qmd_returns_hits(
    tmp_path: Path,
) -> None:
    """Black-box: hook subprocess sees a fake qmd in PATH and surfaces results."""
    import os as _os

    subprocess.run(["git", "init"], cwd=str(tmp_path), capture_output=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=str(tmp_path),
        capture_output=True,
        env={
            **_os.environ,
            "GIT_AUTHOR_NAME": "test",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "test",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )

    bin_dir = tmp_path / "fake_bin"
    bin_dir.mkdir()
    fake_qmd = bin_dir / "qmd"
    fake_qmd.write_text(
        "#!/usr/bin/env bash\n"
        'echo \'[{"file": "qmd://col/a.md", "title": "Auth notes", "score": 0.9}]\'\n'
    )
    fake_qmd.chmod(0o755)

    # The suggest section is config-gated, so the subprocess needs a config of
    # its own — inheriting the developer's real one made this pass by accident.
    home = tmp_path / "home"
    home.mkdir()
    lh_config = tmp_path / "lh-config"
    lh_config.mkdir()
    (lh_config / "config.toml").write_text(
        '[harness]\nversion = "1"\n\n[context_inject]\nqmd_suggest_enabled = true\n'
        f'[profiles.work]\nconfig_dir = "{home / ".claude"}"\nqmd_collection = "col"\n'
    )

    env = {
        **_os.environ,
        "PATH": f"{bin_dir}:{_os.environ['PATH']}",
        "HOME": str(home),
        "LH_CONFIG_DIR": str(lh_config),
        "CLAUDE_CONFIG_DIR": str(home / ".claude"),
    }
    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
        env=env,
    )
    assert result.returncode == 0
    ctx = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "## Relevant vault notes" in ctx
    assert "Auth notes" in ctx


def test_truncate_body_drops_episodic_before_suggest() -> None:
    git = "## Git\nb"
    suggest = "## Relevant vault notes\n" + "v" * 100
    episodic = "## Recent history\n" + "e" * 1000

    trimmed = _truncate_body(300, git, "", "", "", episodic, suggest_section=suggest)
    assert "## Recent history" not in trimmed
    assert "## Relevant vault notes" in trimmed
    assert trimmed.startswith("[truncated:")


def test_truncate_body_banner_lists_all_dropped_sections() -> None:
    git = "## Git\nbranch"
    big_north = "## LazyNorth\n" + "n" * 5000
    big_handoff = "## Handoff from last session\n" + "h" * 5000
    big_episodic = "## Recent history\n" + "e" * 5000
    result = _truncate_body(100, git, big_north, "", big_handoff, big_episodic)

    first_line = result.splitlines()[0]
    assert first_line.startswith("[truncated:")
    assert "Recent history" in first_line
    assert "LazyNorth" in first_line
    assert "Handoff from last session" in first_line


def test_handoff_context_from_files(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "handoff.md").write_text("Pendiente:\n- thing 1\n")
    (memory / "pre-compact-summary.md").write_text("<!-- auto -->\n## Tasks\n- resumed work\n")
    result = handoff_context(memory)
    assert "thing 1" in result
    assert "Pre-compact context:" in result
    assert "resumed work" in result
    assert "<!-- auto -->" not in result


def _write_handoff_with_frontmatter(
    memory: Path, session_id: str, source_mtime: float, body_item: str
) -> None:
    memory.mkdir(parents=True, exist_ok=True)
    (memory / "handoff.md").write_text(
        "---\n"
        f"session_id: {session_id}\n"
        f"written_at: 2026-04-12T10:00:00-03:00\n"
        f"source_mtime: {source_mtime:.0f}\n"
        "---\n"
        f"Pendiente para próxima sesión:\n- {body_item}\n"
    )


def test_handoff_context_fresh_session(tmp_path: Path) -> None:
    import os

    encoded = tmp_path / "projects" / "-my-proj"
    memory = encoded / "memory"
    session = encoded / "abcd1234-aaaa-bbbb.jsonl"
    encoded.mkdir(parents=True)
    session.write_text("{}\n")
    os.utime(session, (10_000.0, 10_000.0))
    _write_handoff_with_frontmatter(memory, "abcd1234-aaaa-bbbb", 10_000.0, "do the thing")

    result = handoff_context(memory)
    assert "do the thing" in result
    assert "stale" not in result.lower()


def test_handoff_context_stale_session_id_mismatch(tmp_path: Path) -> None:
    import os

    encoded = tmp_path / "projects" / "-my-proj"
    memory = encoded / "memory"
    newer_session = encoded / "9999abcd-cccc-dddd.jsonl"
    encoded.mkdir(parents=True)
    newer_session.write_text("{}\n")
    os.utime(newer_session, (20_000.0, 20_000.0))
    _write_handoff_with_frontmatter(memory, "abcd1234-aaaa-bbbb", 10_000.0, "old stale item")

    result = handoff_context(memory)
    assert "stale" in result.lower()
    assert "old stale item" in result  # still shown under warning
    assert "9999abcd" in result
    assert "abcd1234" in result


def test_handoff_context_stale_session_grew_past_window(tmp_path: Path) -> None:
    import os

    encoded = tmp_path / "projects" / "-my-proj"
    memory = encoded / "memory"
    session = encoded / "abcd1234-aaaa-bbbb.jsonl"
    encoded.mkdir(parents=True)
    session.write_text("{}\n")
    os.utime(session, (20_000.0, 20_000.0))
    # handoff was written when session mtime was 10_000 — 10k seconds of growth
    _write_handoff_with_frontmatter(memory, "abcd1234-aaaa-bbbb", 10_000.0, "half-done item")

    result = handoff_context(memory)
    assert "stale" in result.lower()
    assert "half-done item" in result


def test_handoff_context_legacy_no_frontmatter(tmp_path: Path) -> None:
    encoded = tmp_path / "projects" / "-my-proj"
    memory = encoded / "memory"
    memory.mkdir(parents=True)
    (memory / "handoff.md").write_text("Pendiente:\n- legacy thing\n")

    result = handoff_context(memory)
    assert "legacy thing" in result
    assert "legacy" in result.lower()


def test_proposals_context_reads_file_stripping_html_comment(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** Always use os.replace for iCloud-synced paths\n"
        "  - **Rationale:** Non-atomic writes cause conflict copies\n"
    )

    result = proposals_context(memory)

    assert "Always use os.replace for iCloud-synced paths" in result
    assert "Non-atomic writes cause conflict copies" in result
    assert "claude-md proposals (append-only)" not in result


def test_proposals_context_no_file_returns_empty(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    assert proposals_context(memory) == ""


def test_context_inject_surfaces_proposals_section_in_stdout(tmp_path: Path) -> None:
    encoded = "-" + str(tmp_path).replace("/", "-").lstrip("-")
    claude_dir = tmp_path / ".claude"
    memory = claude_dir / "projects" / encoded / "memory"
    memory.mkdir(parents=True)
    (memory / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** Verify changelog before reading subagent claims\n"
        "  - **Rationale:** Subagent hallucinated worktree.bgIsolation as boolean\n"
    )

    import os

    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(tmp_path),
        "CLAUDE_CONFIG_DIR": str(claude_dir),
    }
    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=10,
        env=env,
    )
    assert result.returncode == 0
    ctx = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "## Proposals to review" in ctx
    assert "Verify changelog before reading subagent claims" in ctx


def test_proposals_summary_line_counts_entries_and_oldest_date(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** Always use os.replace for iCloud-synced paths\n"
        "\n"
        "## 2026-05-18T09:00:00-03:00\n"
        "\n"
        "- **Rule:** Verify changelog before reading subagent claims\n"
    )

    line = proposals_summary_line(memory)

    assert line == (
        "⚠ 2 claude-md proposal(s) pending (oldest 2026-05-18) — review: lh memory proposals"
    )


def test_proposals_summary_line_counts_rules_within_one_section(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** Always use os.replace for iCloud-synced paths\n"
        "- **Rule:** Verify changelog before reading subagent claims\n"
    )

    line = proposals_summary_line(memory)

    assert line == (
        "⚠ 2 claude-md proposal(s) pending (oldest 2026-05-20) — review: lh memory proposals"
    )


def test_proposals_summary_line_ignores_content_inside_html_comments(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "<!-- archived 2026-01-05\n"
        "## 2026-01-01T08:00:00-03:00\n"
        "\n"
        "- **Rule:** Archived rule that must not count\n"
        "-->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** Always use os.replace for iCloud-synced paths\n"
    )

    line = proposals_summary_line(memory)

    assert line == (
        "⚠ 1 claude-md proposal(s) pending (oldest 2026-05-20) — review: lh memory proposals"
    )


def test_proposals_summary_line_empty_when_no_pending_entries(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). Review and merge into CLAUDE.md or discard. -->\n"
        "\n"
        "Archived notes without any timestamped entry headings.\n"
    )

    assert proposals_summary_line(memory) == ""


def test_proposals_summary_line_reports_the_producer_halted_at_the_cap(
    tmp_path: Path,
) -> None:
    """At the cap the consequence is not \"review these\" but \"you stopped
    capturing\". The line has to say so, or the halt is invisible."""
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "\n".join(
            f"## 2026-05-2{i}T10:00:00-03:00\n\n- **Rule:** queued rule {i}\n" for i in range(3)
        )
    )

    line = proposals_summary_line(memory, max_pending=3)

    assert "3 claude-md proposal(s) pending" in line
    assert "new ones are held in proposals-held.jsonl, not queued" in line
    # Held proposals are recorded since #460; the banner must not say otherwise.
    assert "not being recorded" not in line
    assert "lh memory proposals" in line


def test_proposals_summary_line_below_the_cap_does_not_claim_a_halt(
    tmp_path: Path,
) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "claude-md.proposal.md").write_text(
        "## 2026-05-20T10:00:00-03:00\n\n- **Rule:** queued rule\n"
    )

    line = proposals_summary_line(memory, max_pending=3)

    assert "1 claude-md proposal(s) pending" in line
    assert "held in proposals-held.jsonl" not in line


def test_proposals_summary_line_empty_when_no_file(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    assert proposals_summary_line(memory) == ""


def test_truncate_body_emits_proposals_summary_when_section_dropped() -> None:
    git = "## Git\nBranch: main"
    proposals = "## Proposals to review\n" + ("p" * 600)
    summary = "⚠ 1 claude-md proposal(s) pending (oldest 2026-05-20) — review: lh memory proposals"

    result = _truncate_body(
        200, git, "", "", "", "", proposals_section=proposals, proposals_summary=summary
    )

    assert "## Proposals to review" not in result
    assert summary in result


def test_truncate_body_omits_summary_when_proposals_section_shown() -> None:
    git = "## Git\nBranch: main"
    proposals = "## Proposals to review\n- a pending rule"
    summary = "⚠ 1 claude-md proposal(s) pending (oldest 2026-05-20) — review: lh memory proposals"

    result = _truncate_body(
        3000, git, "", "", "", "", proposals_section=proposals, proposals_summary=summary
    )

    assert "## Proposals to review" in result
    assert summary not in result


def test_truncate_body_proposals_summary_survives_extreme_truncation() -> None:
    git = "## Git\nBranch: main"
    big_north = "## LazyNorth\n" + ("n" * 500)
    big_handoff = "## Handoff from last session\n" + ("h" * 500)
    big_episodic = "## Recent history\n" + ("e" * 500)
    proposals = "## Proposals to review\n" + ("p" * 500)
    summary = "⚠ 3 claude-md proposal(s) pending (oldest 2026-05-01) — review: lh memory proposals"

    result = _truncate_body(
        50,
        git,
        big_north,
        "",
        big_handoff,
        big_episodic,
        proposals_section=proposals,
        proposals_summary=summary,
    )

    assert "## Proposals to review" not in result
    assert summary in result


def _decide(monkeypatch, cwd: Path, cfg_file: Path, payload: dict[str, object] | None = None):  # noqa: ANN202
    """Payload -> adapter -> hook, in process. Returns the `HookDecision`."""
    from lazy_harness.agents.claude_code import ClaudeCodeAdapter
    from lazy_harness.core import paths as paths_mod
    from lazy_harness.hooks.builtins import context_inject as hook_mod

    monkeypatch.setattr(paths_mod, "config_file", lambda: cfg_file)
    monkeypatch.chdir(cwd)
    event = ClaudeCodeAdapter().parse_hook_input("session_start", payload or {}, profile="")
    return hook_mod.main(event)


def _run_hook_in_process(
    monkeypatch, capsys, cwd: Path, cfg_file: Path, stdin_payload: str = "{}"
) -> str:
    import json as _json

    return str(_decide(monkeypatch, cwd, cfg_file, _json.loads(stdin_payload)).additional_context)


def test_context_inject_reads_memory_from_agent_declared_project_dir(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A cwd the naive encoder mangles must still find its memory dir."""
    import json as _json

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    claude_dir = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    # cwd holds a space and a `~`; the agent rewrites both to `-`.
    cwd = tmp_path / "Mobile Documents" / "iCloud~md~obsidian" / "LazyMind"
    cwd.mkdir(parents=True)

    project_dir = claude_dir / "projects" / "-tmp-Mobile-Documents-iCloud-md-obsidian-LazyMind"
    memory_dir = project_dir / "memory"
    memory_dir.mkdir(parents=True)
    (memory_dir / "handoff.md").write_text("Vault indexing left half-done.\n")

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text('[harness]\nversion = "1"\n')

    # SessionStart: the transcript is announced but not yet written to disk.
    payload = _json.dumps({"transcript_path": str(project_dir / "new-session.jsonl")})
    body = _run_hook_in_process(monkeypatch, capsys, cwd, cfg_file, payload)

    assert "Vault indexing left half-done." in body


def test_context_inject_reports_the_halt_using_the_configured_cap(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """The cap is useless if the hook never reads it out of config."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    claude_dir = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    cwd = tmp_path / "proj"
    cwd.mkdir()
    encoded = "-" + str(cwd).replace("/", "-").lstrip("-")
    memory_dir = claude_dir / "projects" / encoded / "memory"
    memory_dir.mkdir(parents=True)
    (memory_dir / "claude-md.proposal.md").write_text(
        "## 2026-05-20T10:00:00-03:00\n\n- **Rule:** first\n"
        "\n## 2026-05-21T10:00:00-03:00\n\n- **Rule:** second\n"
    )

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text('[harness]\nversion = "1"\n\n[compound_loop]\nmax_pending_proposals = 2\n')

    body = _run_hook_in_process(monkeypatch, capsys, cwd, cfg_file)

    assert "new ones are held in proposals-held.jsonl, not queued" in body


def test_context_inject_emits_proposals_summary_under_budget_pressure(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    claude_dir = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    cwd = tmp_path / "proj"
    cwd.mkdir()
    encoded = "-" + str(cwd).replace("/", "-").lstrip("-")
    memory_dir = claude_dir / "projects" / encoded / "memory"
    memory_dir.mkdir(parents=True)
    (memory_dir / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** " + ("x" * 400) + "\n"
        "\n"
        "## 2026-05-18T09:00:00-03:00\n"
        "\n"
        "- **Rule:** " + ("y" * 400) + "\n"
    )

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text('[harness]\nversion = "1"\n\n[context_inject]\nmax_body_chars = 200\n')

    body = _run_hook_in_process(monkeypatch, capsys, cwd, cfg_file)

    assert "## Proposals to review" not in body
    assert (
        "⚠ 2 claude-md proposal(s) pending (oldest 2026-05-18) — review: lh memory proposals"
    ) in body


def test_context_inject_proposals_summary_knob_false_restores_old_behavior(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    claude_dir = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    cwd = tmp_path / "proj"
    cwd.mkdir()
    encoded = "-" + str(cwd).replace("/", "-").lstrip("-")
    memory_dir = claude_dir / "projects" / encoded / "memory"
    memory_dir.mkdir(parents=True)
    (memory_dir / "claude-md.proposal.md").write_text(
        "<!-- claude-md proposals (append-only). -->\n"
        "\n"
        "## 2026-05-20T10:00:00-03:00\n"
        "\n"
        "- **Rule:** " + ("x" * 400) + "\n"
    )

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(
        '[harness]\nversion = "1"\n\n'
        "[context_inject]\nmax_body_chars = 200\nproposals_summary = false\n"
    )

    body = _run_hook_in_process(monkeypatch, capsys, cwd, cfg_file)

    assert "## Proposals to review" not in body
    assert "claude-md proposal(s) pending" not in body


def test_handoff_context_no_file_returns_empty(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    assert handoff_context(memory) == ""


def test_episodic_context_tail(tmp_path: Path) -> None:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "decisions.jsonl").write_text(
        json.dumps({"summary": "d1"}) + "\n" + json.dumps({"summary": "d2"}) + "\n"
    )
    (memory / "failures.jsonl").write_text(json.dumps({"summary": "f1", "prevention": "x"}) + "\n")
    result = episodic_context(memory)
    assert "Recent decisions" in result
    assert "- d1" in result
    assert "- d2" in result
    assert "Recent failures" in result
    assert "- f1 → x" in result


def test_context_inject_routes_memory_dir_through_agent_adapter(
    tmp_path: Path, monkeypatch, capsys, declared_null_sessions: None
) -> None:
    """ADR-032 L3/L4: the memory dir must come from the configured agent
    adapter. With agent.type = "null" the handoff must be read from under
    ~/.null even when CLAUDE_CONFIG_DIR points elsewhere."""
    from lazy_harness.agents.claude_code import ClaudeCodeAdapter

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "decoy-claude"))

    cwd = tmp_path / "proj"
    cwd.mkdir()
    encoded = "-" + str(cwd).replace("/", "-").lstrip("-")
    memory_dir = home / ".null" / "projects" / encoded / "memory"
    memory_dir.mkdir(parents=True)
    (memory_dir / "handoff.md").write_text("resume the adapter-routing work\n")

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text('[harness]\nversion = "1"\n\n[agent]\ntype = "null"\n')
    from lazy_harness.core import paths as paths_mod
    from lazy_harness.hooks.builtins import context_inject as hook_mod

    monkeypatch.setattr(paths_mod, "config_file", lambda: cfg_file)
    monkeypatch.chdir(cwd)
    event = ClaudeCodeAdapter().parse_hook_input("session_start", {}, profile="")

    assert "resume the adapter-routing work" in hook_mod.main(event).additional_context


def test_truncate_body_keeps_code_structure_under_budget_pressure() -> None:
    """The repo's structural map is the point of surfacing graphify at all."""
    git = "## Git\nbranch"
    north = "## LazyNorth\n" + "n" * 500
    session = "## Last session\nshort"
    handoff = "## Handoff from last session\nh"
    episodic = "## Recent history\n" + "e" * 500
    graphify = "## Code structure\n" + "g" * 200
    vault = "## Relevant vault notes\n" + "v" * 500

    trimmed = _truncate_body(
        700,
        git,
        north,
        session,
        handoff,
        episodic,
        suggest_section=vault,
        graphify_section_text=graphify,
    )

    assert "## Code structure" in trimmed
    assert "## Relevant vault notes" not in trimmed


def test_truncate_body_names_code_structure_when_it_is_finally_dropped() -> None:
    """The banner must not report a graphify drop as a vault-notes drop."""
    git = "## Git\nbranch"
    graphify = "## Code structure\n" + "g" * 900

    trimmed = _truncate_body(
        60,
        git,
        "",
        "## Last session\ns",
        "## Handoff from last session\nh",
        "",
        graphify_section_text=graphify,
    )

    assert "Code structure" in trimmed, "dropping graphify must be named in the banner"


def test_repo_map_returns_doc_when_cwd_inside_scope(tmp_path: Path) -> None:
    scope = tmp_path / "repos" / "lazy"
    project = scope / "lazy-ansible"
    project.mkdir(parents=True)
    doc = tmp_path / "docs" / "repos.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("# Arquitectura de repos\n\nlazy-ansible -> github\n")

    assert "Arquitectura de repos" in repo_map_context(project, doc, scope)


def test_repo_map_skips_cwd_outside_scope(tmp_path: Path) -> None:
    """A session in an unrelated tree must not pay for the map."""
    scope = tmp_path / "repos" / "lazy"
    scope.mkdir(parents=True)
    outside = tmp_path / "repos" / "flex" / "mngt"
    outside.mkdir(parents=True)
    doc = tmp_path / "docs" / "repos.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("# Arquitectura de repos\n")

    assert repo_map_context(outside, doc, scope) == ""


def test_repo_map_skips_sibling_path_with_shared_prefix(tmp_path: Path) -> None:
    """`~/repos/lazy-other` is not inside `~/repos/lazy`, despite the prefix."""
    scope = tmp_path / "repos" / "lazy"
    scope.mkdir(parents=True)
    sibling = tmp_path / "repos" / "lazy-other"
    sibling.mkdir(parents=True)
    doc = tmp_path / "docs" / "repos.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("# Arquitectura de repos\n")

    assert repo_map_context(sibling, doc, scope) == ""


def test_repo_map_returns_empty_when_scope_unset(tmp_path: Path) -> None:
    doc = tmp_path / "repos.md"
    doc.write_text("# Arquitectura de repos\n")

    assert repo_map_context(tmp_path, doc, None) == ""


def test_repo_map_returns_empty_when_doc_missing(tmp_path: Path) -> None:
    scope = tmp_path / "lazy"
    scope.mkdir()

    assert repo_map_context(scope, tmp_path / "nope.md", scope) == ""


def test_repo_map_returns_empty_when_doc_is_a_directory(tmp_path: Path) -> None:
    """Reading a directory raises OSError; the hook must degrade, not crash."""
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "adir"
    doc.mkdir()

    assert repo_map_context(scope, doc, scope) == ""


def test_repo_map_follows_symlinked_scope(tmp_path: Path) -> None:
    """cwd reached through a symlink still resolves inside the scope."""
    scope = tmp_path / "repos" / "lazy"
    project = scope / "lazy-ansible"
    project.mkdir(parents=True)
    link = tmp_path / "shortcut"
    link.symlink_to(project)
    doc = tmp_path / "repos.md"
    doc.write_text("# Arquitectura de repos\n")

    assert "Arquitectura de repos" in repo_map_context(link, doc, scope)


def test_repo_map_truncates_a_doc_over_the_char_budget(tmp_path: Path) -> None:
    """The map is the largest section by far; uncapped it starves every other one."""
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "repos.md"
    doc.write_text("\n".join(f"line {i:03d} " + "x" * 40 for i in range(200)))

    out = repo_map_context(scope, doc, scope, max_chars=300)

    assert len(out) < 500, "a 10KB doc must not reach the body whole"
    assert "line 000" in out, "truncation keeps the head of the map"
    assert "line 199" not in out


def test_repo_map_truncation_is_announced_in_the_body(tmp_path: Path) -> None:
    """Silent truncation reads as a complete map; name the lever that widens it."""
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "repos.md"
    doc.write_text("\n".join(f"line {i}" for i in range(500)))

    out = repo_map_context(scope, doc, scope, max_chars=100)

    assert "truncated" in out
    assert "repo_map_max_chars" in out, "the banner names the config key that widens it"


def test_repo_map_truncates_on_a_line_boundary(tmp_path: Path) -> None:
    """A map cut mid-line invents a repo name that does not exist."""
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "repos.md"
    doc.write_text("\n".join(f"repo-{i:02d} -> git@host:org/repo-{i:02d}.git" for i in range(40)))

    out = repo_map_context(scope, doc, scope, max_chars=100)

    body = [ln for ln in out.splitlines() if ln.startswith("repo-")]
    assert body, "some map lines survive"
    for line in body:
        assert line.endswith(".git"), f"line cut mid-way: {line!r}"


def test_repo_map_leaves_a_doc_under_the_budget_untouched(tmp_path: Path) -> None:
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "repos.md"
    doc.write_text("# Arquitectura de repos\n\nlazy-ansible -> github\n")

    out = repo_map_context(scope, doc, scope, max_chars=1200)

    assert out == "# Arquitectura de repos\n\nlazy-ansible -> github"
    assert "truncated" not in out


def test_repo_map_returns_empty_for_a_non_utf8_doc(tmp_path: Path) -> None:
    """UnicodeDecodeError is a ValueError, not an OSError: the hook must not crash."""
    scope = tmp_path / "lazy"
    scope.mkdir()
    doc = tmp_path / "repos.md"
    doc.write_bytes(b"# Arquitectura\n\xff\xfe not utf-8\n")

    assert repo_map_context(scope, doc, scope) == ""


def test_truncate_body_drops_repo_map_before_handoff() -> None:
    """The map is orientation, the handoff is pending work: handoff outlives it."""
    git = "## Git\nbranch"
    repo_map = "## Repo map\n" + "r" * 900
    handoff = "## Handoff from last session\nh"

    trimmed = _truncate_body(
        60,
        git,
        "",
        "",
        handoff,
        "",
        repo_map_section=repo_map,
    )

    assert "## Handoff from last session" in trimmed
    assert "## Repo map" not in trimmed
    assert "Repo map" in trimmed, "dropping the map must be named in the banner"


def _run_hook(cwd: Path, env_extra: dict[str, str]) -> dict:
    import os

    env = {**os.environ, **env_extra}
    result = subprocess.run(
        _HOOK_COMMAND,
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(cwd),
        timeout=15,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _repo_map_fixture(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """Build an agent dir with docs/repos.md and a config declaring the scope."""
    agent_dir = tmp_path / "agent"
    (agent_dir / "docs").mkdir(parents=True)
    (agent_dir / "docs" / "repos.md").write_text("# Arquitectura de repos\n\nmapa completo\n")

    lh_dir = tmp_path / "lh"
    lh_dir.mkdir()
    scope = tmp_path / "repos" / "lazy"
    (lh_dir / "config.toml").write_text(f"""
[harness]
version = "1"

[context_inject]
repo_map_scope = "{scope}"
""")
    return scope, {"CLAUDE_CONFIG_DIR": str(agent_dir), "LH_CONFIG_DIR": str(lh_dir)}


def test_hook_injects_repo_map_for_session_inside_scope(tmp_path: Path) -> None:
    scope, env = _repo_map_fixture(tmp_path)
    project = scope / "lazy-ansible"
    project.mkdir(parents=True)

    body = _run_hook(project, env)["hookSpecificOutput"]["additionalContext"]

    assert "## Repo map" in body
    assert "mapa completo" in body


def test_hook_omits_repo_map_for_session_outside_scope(tmp_path: Path) -> None:
    scope, env = _repo_map_fixture(tmp_path)
    scope.mkdir(parents=True)
    outside = tmp_path / "repos" / "flex"
    outside.mkdir(parents=True)

    body = _run_hook(outside, env)["hookSpecificOutput"]["additionalContext"]

    assert "## Repo map" not in body


def _big_repo_map_fixture(tmp_path: Path, extra_config: str = "") -> tuple[Path, dict[str, str]]:
    """Same as `_repo_map_fixture` but with a map far larger than any body budget."""
    agent_dir = tmp_path / "agent"
    (agent_dir / "docs").mkdir(parents=True)
    (agent_dir / "docs" / "repos.md").write_text(
        "\n".join(f"repo-{i:03d} -> git@host:org/repo-{i:03d}.git" for i in range(300))
    )

    lh_dir = tmp_path / "lh"
    lh_dir.mkdir()
    scope = tmp_path / "repos" / "lazy"
    (lh_dir / "config.toml").write_text(f"""
[harness]
version = "1"

[context_inject]
max_body_chars = 12000
repo_map_scope = "{scope}"
{extra_config}
""")
    return scope, {"CLAUDE_CONFIG_DIR": str(agent_dir), "LH_CONFIG_DIR": str(lh_dir)}


def test_hook_caps_repo_map_at_the_configured_budget(tmp_path: Path) -> None:
    """The cap must be wired from config through main(), not just live in the helper."""
    scope, env = _big_repo_map_fixture(tmp_path, "repo_map_max_chars = 200")
    project = scope / "lazy-ansible"
    project.mkdir(parents=True)

    body = _run_hook(project, env)["hookSpecificOutput"]["additionalContext"]

    assert "## Repo map" in body
    assert "repo-000" in body
    assert "repo-299" not in body
    assert len(body) < 1000, "a 12KB map must not fill a 12000-char body"


def test_hook_caps_repo_map_without_an_explicit_budget(tmp_path: Path) -> None:
    """Smoke test for default resolution: an unset cap must still cap."""
    scope, env = _big_repo_map_fixture(tmp_path)
    project = scope / "lazy-ansible"
    project.mkdir(parents=True)

    body = _run_hook(project, env)["hookSpecificOutput"]["additionalContext"]

    assert "## Repo map" in body, "the default cap keeps the map inside the budget"
    assert "repo-299" not in body


def test_hook_omits_repo_map_when_scope_unconfigured(tmp_path: Path) -> None:
    """Default config must not inject the map anywhere."""
    agent_dir = tmp_path / "agent"
    (agent_dir / "docs").mkdir(parents=True)
    (agent_dir / "docs" / "repos.md").write_text("# Arquitectura de repos\n")
    lh_dir = tmp_path / "lh"
    lh_dir.mkdir()
    (lh_dir / "config.toml").write_text('[harness]\nversion = "1"\n')
    work = tmp_path / "work"
    work.mkdir()

    body = _run_hook(work, {"CLAUDE_CONFIG_DIR": str(agent_dir), "LH_CONFIG_DIR": str(lh_dir)})[
        "hookSpecificOutput"
    ]["additionalContext"]

    assert "## Repo map" not in body


def test_the_hook_logs_under_the_profile_it_was_invoked_with(tmp_path: Path) -> None:
    """The step 4 contract gate's F4, run end to end.

    `context-inject` deployed to a Codex profile wrote its log into the user's
    real `~/.codex`: `CODEX_HOME` is not in a hook subprocess's environment,
    `CodexAdapter.global_config_link()` returns `None` to keep a throwaway
    profile from reaching a daily one, and resolution fell through to
    `~/.<agent name>` — the directory that `None` was protecting.
    """
    import os as _os

    home = tmp_path / "home"
    home.mkdir()
    lh_config = tmp_path / "lh-config"
    lh_config.mkdir()
    codex_home = tmp_path / "codex-home"
    (lh_config / "config.toml").write_text(
        '[harness]\nversion = "1"\n\n[agent]\ntype = "claude-code"\n\n'
        '[profiles]\ndefault = "daily"\n\n'
        f'[profiles.daily]\nconfig_dir = "{tmp_path / "claude-daily"}"\n\n'
        f'[profiles.gate]\nconfig_dir = "{codex_home}"\nagent = "codex"\n'
    )

    env = {
        **_os.environ,
        "HOME": str(home),
        "LH_CONFIG_DIR": str(lh_config),
    }
    env.pop("CLAUDE_CONFIG_DIR", None)
    env.pop("CODEX_HOME", None)

    result = subprocess.run(
        [*_HOOK_COMMAND, "--profile", "gate"],
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        timeout=30,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    real_codex = home / ".codex"
    strays = sorted(str(p) for p in real_codex.rglob("*")) if real_codex.exists() else []
    assert not strays, f"the hook wrote outside the profile: {strays}"
    assert (codex_home / "logs" / "hooks.log").is_file(), (
        f"no log under the profile's own config_dir; home holds "
        f"{sorted(p.name for p in home.iterdir())}"
    )


def test_graphify_section_fallback_also_counts_a_legacy_edges_key(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins.context_inject import graphify_section

    graph = {"nodes": [{"id": "x"}, {"id": "y"}], "edges": [{"source": "x", "target": "y"}]}
    out, repo = _fresh_graph_repo(tmp_path, graph)

    assert graphify_section(out, repo) == "## Code structure\n- 2 nodes · 1 edges"


_CODEX_SID = "rollout-2026-09-29T19-23-30-01a0ef44-11f2-7bd2-8f3f-3893d9e89d25"


def _write_handoff_meta(memory: Path, **meta: str) -> None:
    memory.mkdir(parents=True, exist_ok=True)
    fields = "".join(f"{key}: {value}\n" for key, value in meta.items())
    (memory / "handoff.md").write_text(f"---\n{fields}---\nPendiente:\n- carry on\n")


def _jsonl(path: Path, mtime: float) -> Path:
    import os

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}\n")
    os.utime(path, (mtime, mtime))
    return path


def test_handoff_context_reads_sessions_from_the_given_dir_not_the_memory_parent(
    tmp_path: Path,
) -> None:
    """Memory in a knowledge store has no session JSONL beside it."""
    memory = tmp_path / "store" / "memory" / "github.com" / "team" / "api"
    sessions = tmp_path / "claude" / "projects" / "-repos-api"
    _jsonl(sessions / "abcd1234-aaaa-bbbb.jsonl", 10_000.0)
    _write_handoff_meta(memory, session_id="abcd1234-aaaa-bbbb", source_mtime="10000")

    result = handoff_context(memory, sessions_dir=sessions)

    assert "may be stale" not in result
    assert "carry on" in result


def test_handoff_from_another_agent_is_fresh_when_its_own_jsonl_is_unchanged(
    tmp_path: Path,
) -> None:
    rollout = _jsonl(tmp_path / "codex" / "sessions" / "2026" / f"{_CODEX_SID}.jsonl", 10_000.0)
    sessions = tmp_path / "claude" / "projects" / "-repos-api"
    _jsonl(sessions / "abcd1234-older.jsonl", 9_000.0)
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id=_CODEX_SID, source_mtime="10000", source_jsonl=str(rollout)
    )

    result = handoff_context(memory, sessions_dir=sessions)

    assert "may be stale" not in result
    assert "carry on" in result


def test_handoff_from_another_agent_is_fresh_after_its_rollout_is_compressed(
    tmp_path: Path,
) -> None:
    from tests.zstd_files import compress_in_place

    rollout = _jsonl(tmp_path / "codex" / "sessions" / f"{_CODEX_SID}.jsonl", 10_000.0)
    sessions = tmp_path / "claude" / "projects" / "-repos-api"
    _jsonl(sessions / "abcd1234-older.jsonl", 9_000.0)
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id=_CODEX_SID, source_mtime="10000", source_jsonl=str(rollout)
    )
    compress_in_place(rollout)

    result = handoff_context(memory, sessions_dir=sessions)

    assert "may be stale" not in result
    assert "carry on" in result


def test_handoff_staleness_reads_the_plain_rollout_when_both_forms_exist(
    tmp_path: Path,
) -> None:
    """A resumed session writes the plain file again; the old `.zst` must not hide it."""
    from tests.zstd_files import compress_in_place

    rollout = _jsonl(tmp_path / "codex" / "sessions" / f"{_CODEX_SID}.jsonl", 10_000.0)
    compress_in_place(rollout)
    _jsonl(rollout, 20_000.0)
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id=_CODEX_SID, source_mtime="10000", source_jsonl=str(rollout)
    )

    result = handoff_context(memory, sessions_dir=tmp_path / "claude" / "projects" / "-x")

    assert f"Session {_CODEX_SID} grew" in result


def test_handoff_from_another_agent_is_stale_when_its_own_jsonl_grew(tmp_path: Path) -> None:
    rollout = _jsonl(tmp_path / "codex" / "sessions" / f"{_CODEX_SID}.jsonl", 20_000.0)
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id=_CODEX_SID, source_mtime="10000", source_jsonl=str(rollout)
    )

    result = handoff_context(memory, sessions_dir=tmp_path / "claude" / "projects" / "-x")

    assert "may be stale" in result
    assert f"Session {_CODEX_SID} grew" in result


def test_handoff_from_another_agent_is_stale_when_a_newer_local_session_exists(
    tmp_path: Path,
) -> None:
    rollout = _jsonl(tmp_path / "codex" / "sessions" / f"{_CODEX_SID}.jsonl", 10_000.0)
    sessions = tmp_path / "claude" / "projects" / "-repos-api"
    _jsonl(sessions / "9999abcd-cccc-4ddd-8eee-ffff00001111.jsonl", 20_000.0)
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id=_CODEX_SID, source_mtime="10000", source_jsonl=str(rollout)
    )

    result = handoff_context(memory, sessions_dir=sessions)

    assert "may be stale" in result
    assert f"Last written for session {_CODEX_SID}." in result
    assert "Most recent session on disk: 9999abcd." in result


def test_missing_jsonl_diagnostic_names_a_non_uuid_session_in_full(tmp_path: Path) -> None:
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(memory, session_id=_CODEX_SID, source_mtime="10000")

    result = handoff_context(memory, sessions_dir=tmp_path / "nowhere")

    assert f"No session JSONL found on disk for handoff {_CODEX_SID}." in result


def test_missing_jsonl_diagnostic_keeps_the_short_form_for_a_uuid_session(
    tmp_path: Path,
) -> None:
    memory = tmp_path / "store" / "memory"
    _write_handoff_meta(
        memory, session_id="1d279476-ef51-4d34-8495-5bd96c646582", source_mtime="10000"
    )

    result = handoff_context(memory, sessions_dir=tmp_path / "nowhere")

    assert "No session JSONL found on disk for handoff 1d279476." in result
