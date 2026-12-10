"""One helper for the memory directory, used by every hook.

Each hook computed a project dir and appended `/ "memory"` itself. That put
distilled memory inside the agent's own project directory — which is named
after the absolute path of the checkout, so the same repository on two machines
wrote to two places.
"""

from __future__ import annotations

from pathlib import Path


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    (root / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:o/x.git\n')
    return root


def _store(tmp_path: Path) -> Path:
    root = tmp_path / "knowledge"
    root.mkdir()
    (root / "knowledge.toml").write_text(
        '[knowledge]\nversion   = 1\nsessions  = "sessions"\n'
        'learnings = "learnings"\nmemory    = "memory"\n'
    )
    return root


def test_the_helper_resolves_into_the_knowledge_store(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = _store(tmp_path)

    resolved = memory_dir(
        None,
        agent_dir=tmp_path / "agent",
        sessions_subdir="projects",
        cwd=_repo(tmp_path),
        knowledge_root=store,
    )

    assert resolved == store / "memory" / "github.com" / "o" / "x"


def test_without_a_store_it_keeps_writing_where_it_always_did(tmp_path: Path) -> None:
    """A machine with no knowledge store keeps working, unshared. Losing sight
    of memory it already wrote would be worse than not sharing it."""
    from lazy_harness.hooks.builtins._shared import memory_dir

    agent_dir = tmp_path / "agent"
    cwd = _repo(tmp_path)

    resolved = memory_dir(
        None,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=cwd,
        knowledge_root=None,
    )

    assert resolved.name == "memory"
    assert agent_dir in resolved.parents


def test_a_worktree_and_its_main_checkout_agree(tmp_path: Path) -> None:
    """Distilled memory outlives any one worktree."""
    from lazy_harness.hooks.builtins._shared import memory_dir

    root = _repo(tmp_path)
    store = _store(tmp_path)
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {root}/.git/worktrees/wt\n")

    kwargs = {
        "agent_dir": tmp_path / "agent",
        "sessions_subdir": "projects",
        "knowledge_root": store,
    }
    assert memory_dir(None, cwd=wt, **kwargs) == memory_dir(None, cwd=root, **kwargs)


def test_a_broken_store_degrades_instead_of_raising(tmp_path: Path) -> None:
    """This runs on the Stop path. A malformed marker must not take the session
    down with it."""
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = tmp_path / "knowledge"
    store.mkdir()
    (store / "knowledge.toml").write_text("not toml [[[")

    resolved = memory_dir(
        None,
        agent_dir=tmp_path / "agent",
        sessions_subdir="projects",
        cwd=_repo(tmp_path),
        knowledge_root=store,
    )

    assert (tmp_path / "agent") in resolved.parents


def _transcript(agent_dir: Path, launch_cwd: Path, *later_cwds: Path) -> Path:
    """A Claude transcript that started in `launch_cwd` and then moved on."""
    import json

    encoded = "-" + str(launch_cwd).replace("/", "-").lstrip("-")
    path = agent_dir / "projects" / encoded / "s1.jsonl"
    path.parent.mkdir(parents=True)
    lines = [{"type": "user", "cwd": str(c)} for c in (launch_cwd, *later_cwds)]
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))
    return path


def _remote_less_clone(parent: Path, name: str) -> Path:
    clone = parent / name
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    return clone


def test_a_session_that_drifted_into_a_remote_less_clone_keeps_its_projects_memory(
    tmp_path: Path,
) -> None:
    """A session started in `x` that ends with its cwd inside a scratch clone
    with no remote used to resolve `local/<clone>`, fall back to the agent's
    legacy dir for `x`, and write there instead of the store every reader
    uses."""
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = _store(tmp_path)
    agent_dir = tmp_path / "agent"
    repo = _repo(tmp_path)
    clone = _remote_less_clone(repo / ".tmp" / "scratch", "v901")
    transcript = _transcript(agent_dir, repo, clone)

    resolved = memory_dir(
        transcript,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=clone,
        knowledge_root=store,
    )

    assert resolved == store / "memory" / "github.com" / "o" / "x"


def test_a_session_that_drifted_out_of_any_repo_keeps_its_projects_memory(
    tmp_path: Path,
) -> None:
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = _store(tmp_path)
    agent_dir = tmp_path / "agent"
    repo = _repo(tmp_path)
    outside = tmp_path / "plain"
    outside.mkdir()
    transcript = _transcript(agent_dir, repo, outside)

    resolved = memory_dir(
        transcript,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=outside,
        knowledge_root=store,
    )

    assert resolved == store / "memory" / "github.com" / "o" / "x"


def test_a_session_that_moved_into_another_shared_repo_follows_the_cwd(
    tmp_path: Path,
) -> None:
    """Only a cwd with no identity of its own defers to the session's start.
    A cwd in another repository with a remote is a real project."""
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = _store(tmp_path)
    agent_dir = tmp_path / "agent"
    launch = tmp_path / "first"
    (launch / ".git").mkdir(parents=True)
    (launch / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = git@github.com:o/first.git\n'
    )
    other = _repo(tmp_path)
    transcript = _transcript(agent_dir, launch, other)

    resolved = memory_dir(
        transcript,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=other,
        knowledge_root=store,
    )

    assert resolved == store / "memory" / "github.com" / "o" / "x"


def test_a_session_with_no_shared_identity_anywhere_stays_unshared(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins._shared import memory_dir

    store = _store(tmp_path)
    agent_dir = tmp_path / "agent"
    launch = tmp_path / "plain"
    launch.mkdir()
    clone = _remote_less_clone(launch, "v901")
    transcript = _transcript(agent_dir, launch, clone)

    resolved = memory_dir(
        transcript,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=clone,
        knowledge_root=store,
    )

    assert store not in resolved.parents
    assert agent_dir in resolved.parents


def test_a_session_whose_start_is_gone_keeps_the_hooks_cwd(tmp_path: Path) -> None:
    """A removed worktree or scratch dir has no identity left to read; the
    hook's cwd is the only directory that still says anything."""
    import shutil

    from lazy_harness.hooks.builtins._shared import session_identity_cwd

    gone = _repo(tmp_path)
    clone = _remote_less_clone(tmp_path / "elsewhere", "v901")
    transcript = _transcript(tmp_path / "agent", gone, clone)
    shutil.rmtree(gone)

    assert session_identity_cwd(transcript, clone) == clone


def test_a_transcript_that_records_no_cwd_keeps_the_hooks_cwd(tmp_path: Path) -> None:
    from lazy_harness.hooks.builtins._shared import session_identity_cwd

    clone = _remote_less_clone(tmp_path, "v901")
    transcript = tmp_path / "s1.jsonl"
    transcript.write_text('{"type": "user"}\n')

    assert session_identity_cwd(transcript, clone) == clone
    assert session_identity_cwd(tmp_path / "missing.jsonl", clone) == clone


def test_a_session_started_in_a_worktree_keeps_the_main_repos_memory_when_it_drifts(
    tmp_path: Path,
) -> None:
    from lazy_harness.hooks.builtins._shared import memory_dir

    root = _repo(tmp_path)
    store = _store(tmp_path)
    agent_dir = tmp_path / "agent"
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {root}/.git/worktrees/wt\n")
    outside = tmp_path / "plain"
    outside.mkdir()
    transcript = _transcript(agent_dir, wt, outside)

    resolved = memory_dir(
        transcript,
        agent_dir=agent_dir,
        sessions_subdir="projects",
        cwd=outside,
        knowledge_root=store,
    )

    assert resolved == store / "memory" / "github.com" / "o" / "x"
