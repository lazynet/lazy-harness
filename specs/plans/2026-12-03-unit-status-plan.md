# `lh unit status` (stage 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A deterministic `lh unit status` that measures one orchestrated unit (worktree + PR + Herdr pane + report) and returns a JSON receipt with a verdict, then wire it into the `orchestrate` skill in shadow mode.

**Architecture:** A new `src/lazy_harness/units/` package splits measurement (subprocess calls to `git`, `gh`, `herdr`, each returning a frozen facts dataclass) from judgement (one pure `decide()` over those facts). The CLI composes them. Measurement never decides; `decide()` never spawns a process.

**Tech Stack:** Python 3.11+, Click, pytest, `git`, `gh`, `herdr` 0.9.5.

**Spec:** `specs/designs/2026-12-03-unit-receipt-and-supervisor-design.md` — stage 1 only. Section names below refer to it.

## Global Constraints

- Strict TDD; the four-check gate of `.claude/commands/tdd-check.md` before every commit.
- All code work in one worktree created per `.claude/commands/new-worktree.md`, branch `feat/unit-status`.
- Conventional commits, no AI trailers, never `--no-verify`.
- Read-only command: it never writes to the worktree, the PR, or the pane.
- Verdict values, exactly: `blocked`, `running`, `cut`, `finished`, `incomplete`. Precedence in that order (§Verdict).
- `--expect` values, exactly: `report`, `commit`, `pr`. `--report` is required.
- An unchecked or failed signal is never read as clean: any `git`/`gh`/`herdr` error, a missing `--pane`, or a PR with zero checks yields a reason and never `finished`.
- Checks rule: required checks if `gh pr checks <n> --required` returns any, else all checks on the PR; a check passes only with `bucket == "pass"`; `pending` is not a pass. (`gh pr checks --json bucket,name,state` measured 2026-12-03 on PR #601.)
- A claim about `herdr`'s behaviour is probed first into `specs/designs/herdr-evidence.md` (Task 1) before any test that depends on it.
- Never hand-bump versions; release-please owns them.

## Review Focus

1. **Unit resumed after a cut.** The old banner is still in scrollback above a newer prompt → not `cut`. Test in Task 4.
2. **Report names a path that was not changed** (the worker claims a file it never touched) → `incomplete` with the path in `reasons`. Test in Task 2.
3. **Branch pushed, no PR** (the easy miss of 2026-09-16) with `--expect pr` → `incomplete`, reason names the missing PR. Test in Task 2.
4. **`gh` not authenticated or absent** → no traceback, receipt with the error as reason, verdict `incomplete`. Test in Task 3.
5. **Worktree path that is not a git repo** → CLI exits non-zero with one clear line, no traceback. Test in Task 5.

---

### Task 1: Probe Herdr into `herdr-evidence.md`

**Files:**
- Create: `specs/designs/herdr-evidence.md`

No production code. This fixes the facts Tasks 4–5 test against.

- [ ] **Step 1: Record `herdr agent get <target>`** — the full JSON envelope for one live agent, the path to `agent_status`, and every status value seen (`working`, `idle`, `done`, `blocked`, `unknown`). Note `herdr --version`.
- [ ] **Step 2: Record `herdr agent read <target> --source recent --lines N`** output shape (text, newest last?) and what an unreachable target returns (exit code + stderr).
- [ ] **Step 3: Record the session-limit banner verbatim.** Source it from a real cut: `grep -rl "hit your session limit" ~/.claude-*/projects/*/*.jsonl | head`, or the 2026-09-16 units. Record the exact line and the marker that separates a newer submitted prompt from it in pane text (the Claude Code input prompt line). If no real sample is found, say so in the file; Task 4 then ships only the "no banner" path and the banner rule stays `not_checked`.
- [ ] **Step 4: Record `gh pr checks <n> --json bucket,name,state`** with and without `--required` for a PR of this repo, and the exit code when `--required` matches nothing.
- [ ] **Step 5: Commit**

```bash
git add specs/designs/herdr-evidence.md
git commit -m "docs(specs): record herdr and gh shapes for unit status"
```

---

### Task 2: Receipt model and `decide()`

**Files:**
- Create: `src/lazy_harness/units/__init__.py`, `src/lazy_harness/units/receipt.py`
- Test: `tests/unit/units/test_receipt.py`

**Interfaces:**
- Produces, in `units/receipt.py`:
  - `class Expect(StrEnum)`: `REPORT="report"`, `COMMIT="commit"`, `PR="pr"`.
  - `class Verdict(StrEnum)`: `BLOCKED`, `RUNNING`, `CUT`, `FINISHED`, `INCOMPLETE` (lowercase values).
  - `@dataclass(frozen=True) GitFacts`: `branch: str`, `commits: int`, `changed_paths: frozenset[str]`, `uncommitted: int`, `pushed: bool`, `error: str | None`.
  - `@dataclass(frozen=True) Check`: `name: str`, `bucket: str`.
  - `@dataclass(frozen=True) PrFacts`: `number: int | None`, `state: str | None`, `url: str | None`, `checks: tuple[Check, ...]`, `checks_scope: Literal["required", "all"]`, `error: str | None`.
  - `@dataclass(frozen=True) PaneFacts`: `agent_status: str | None`, `limit_banner_latest: bool | None`, `error: str | None`. `PaneFacts.not_checked()` classmethod → all `None`, `error=None`.
  - `@dataclass(frozen=True) ReportFacts`: `exists: bool`, `claimed_paths: frozenset[str]`.
  - `def decide(expect: Expect, git: GitFacts, pr: PrFacts | None, pane: PaneFacts, report: ReportFacts) -> tuple[Verdict, tuple[str, ...]]` — `pr` is `None` when `expect != PR`.

- [ ] **Step 1: Write the failing tests** (one per rule; a `_facts(**overrides)` helper builds an all-green `pr` baseline):

```python
def test_all_green_pr_is_finished(): assert decide(*_facts())[0] is Verdict.FINISHED
def test_blocked_wins_over_banner(): v, _ = decide(*_facts(agent_status="blocked", banner=True)); assert v is Verdict.BLOCKED
def test_working_is_running_and_not_judged(): v, r = decide(*_facts(agent_status="working", commits=0)); assert v is Verdict.RUNNING and r == ()
def test_latest_banner_is_cut_even_with_pr(): assert decide(*_facts(banner=True))[0] is Verdict.CUT
def test_pane_not_checked_is_never_finished(): v, r = decide(*_facts(pane=PaneFacts.not_checked())); assert v is Verdict.INCOMPLETE and "pane not checked" in r
def test_pushed_without_pr_is_incomplete(): v, r = decide(*_facts(pr_number=None)); assert v is Verdict.INCOMPLETE and "no PR for branch" in r
def test_pending_check_is_incomplete(): assert decide(*_facts(checks=[("ci", "pending")]))[0] is Verdict.INCOMPLETE
def test_zero_checks_is_incomplete(): v, r = decide(*_facts(checks=[])); assert "PR has no checks" in r
def test_uncommitted_blocks_finished(): assert "uncommitted: 2" in decide(*_facts(uncommitted=2))[1]
def test_claimed_path_missing_from_diff(): assert "report claims unchanged path: src/x.py" in decide(*_facts(claimed={"src/x.py"}))[1]
def test_missing_report_is_incomplete(): assert "report missing" in decide(*_facts(report_exists=False))[1]
def test_report_expect_needs_no_commits(): assert decide(*_facts(expect=Expect.REPORT, commits=0, pr=None))[0] is Verdict.FINISHED
def test_commit_expect_needs_commits(): assert "no commits on branch" in decide(*_facts(expect=Expect.COMMIT, commits=0, pr=None))[1]
def test_git_error_is_reason_never_finished(): v, r = decide(*_facts(git_error="not a git repository")); assert v is Verdict.INCOMPLETE and "git: not a git repository" in r
def test_reasons_list_every_failed_rule(): assert len(decide(*_facts(uncommitted=1, checks=[]))[1]) == 2
```

`_facts` maps the short keyword names onto the five facts objects; keep it in the test module.

- [ ] **Step 2: Run** `uv run --frozen pytest tests/unit/units/test_receipt.py -q` — Expected: FAIL (`ModuleNotFoundError: lazy_harness.units`).
- [ ] **Step 3: Implement the dataclasses and `decide()`** in `units/receipt.py`. Reason strings exactly as the tests spell them, plus `"not pushed"`, `"PR <state>"` for a closed-unmerged PR, `"check <name>: <bucket>"` per non-pass check, `"gh: <error>"`, `"herdr: <error>"`. Precedence from §Verdict; rules 4's sub-bullets accumulate into `reasons`.
- [ ] **Step 4: Run** the same command — Expected: PASS. Then delete the `agent_status == "blocked"` branch, watch `test_blocked_wins_over_banner` fail, restore by hand (`PYTHONDONTWRITEBYTECODE=1`).
- [ ] **Step 5: Commit** `feat(units): add receipt model and verdict rules`

---

### Task 3: Git and GitHub measurement

**Files:**
- Create: `src/lazy_harness/units/measure.py`
- Test: `tests/unit/units/test_measure.py`

**Interfaces:**
- Consumes: `GitFacts`, `PrFacts`, `Check` from Task 2.
- Produces:
  - `def measure_git(worktree: Path, base: str = "main") -> GitFacts`
  - `def measure_pr(worktree: Path, branch: str) -> PrFacts`

- [ ] **Step 1: Write failing tests.** `measure_git` against real temporary repos (an `origin` bare repo + clone, as existing core tests do):
  - two commits on a branch, one untracked file → `commits == 2`, `uncommitted == 1`, `changed_paths` = the two committed paths (three-dot diff against the merge base).
  - branch with no upstream and `origin/<branch>` absent → `pushed is False`; after `git push -u` → `True`; one more local commit → `False`.
  - path that is not a repo → `error` set, no exception.

  `measure_pr` with `subprocess.run` patched to return the JSON recorded in Task 1:
  - `--required` returns checks → `checks_scope == "required"`, only those.
  - `--required` returns `[]` → second call without it, `checks_scope == "all"`.
  - `gh pr list` returns `[]` → `number is None`, no error.
  - two PRs for the branch → the one with the highest `number`.
  - `FileNotFoundError` (no `gh`) and non-zero exit with stderr `not logged in` → `error` set, no exception.
- [ ] **Step 2: Run** `uv run --frozen pytest tests/unit/units/test_measure.py -q` — Expected: FAIL (import error).
- [ ] **Step 3: Implement.** `gh` runs with `cwd=worktree`. PR lookup: `gh pr list --head <branch> --state all --json number,state,url`. Checks: `gh pr checks <n> --required --json bucket,name,state`, falling back to the same without `--required` when the list is empty; the empty-match exit code recorded in Task 1 is not an error. `pushed`: compare `HEAD` against `@{upstream}`, else against `origin/<branch>`, else `False`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(units): measure git and PR state of a unit`

---

### Task 4: Pane and report measurement

**Files:**
- Modify: `src/lazy_harness/units/measure.py`
- Test: `tests/unit/units/test_measure.py`

**Interfaces:**
- Consumes: `PaneFacts`, `ReportFacts` from Task 2; `herdr-evidence.md` from Task 1.
- Produces:
  - `def banner_is_latest(pane_text: str) -> bool`
  - `def measure_pane(target: str) -> PaneFacts`
  - `def claimed_paths(report_text: str) -> frozenset[str]`
  - `def measure_report(path: Path) -> ReportFacts`
  - `LIMIT_BANNER: str` and `PROMPT_MARKER: str` — constants copied from the evidence file, with a comment naming `herdr` version and the date.

- [ ] **Step 1: Write failing tests.**
  - `banner_is_latest`: banner as last meaningful block → `True`; banner followed by a `PROMPT_MARKER` line and newer output → `False` (Review Focus 1); no banner → `False`.
  - `measure_pane` with patched `subprocess.run`: `agent get` JSON from the evidence file → `agent_status` read from its recorded path; unreachable target → `error`, no exception.
  - `claimed_paths`: picks `src/a.py` and `tests/unit/test_a.py` from prose and backticks; ignores URLs and `e.g.`-style tokens; a path with a trailing `:123` is stripped to the path. False negatives are acceptable; a non-path token is a failure.
  - `measure_report`: missing file → `exists=False`, empty paths.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.** Pane text from `herdr agent read <target> --source recent --lines <N>` with `N` from the evidence file. If Task 1 recorded no real banner sample, `measure_pane` returns `limit_banner_latest=None` and `decide()` treats `None` as "pane not checked" — add that case to Task 2's tests before implementing it.
- [ ] **Step 4: Run** — Expected: PASS. Mutation: make `banner_is_latest` ignore `PROMPT_MARKER`, watch Review Focus 1 fail, restore by hand.
- [ ] **Step 5: Commit** `feat(units): measure pane state and report claims`

---

### Task 5: `lh unit status` CLI

**Files:**
- Create: `src/lazy_harness/cli/unit_cmd.py`
- Modify: `src/lazy_harness/cli/main.py` (register `unit` group in `register_commands`)
- Modify: `docs/reference/cli.md` (one entry, following its existing shape)
- Test: `tests/unit/cli/test_unit_cmd.py`

**Interfaces:**
- Consumes: everything from Tasks 2–4.
- Produces: `lh unit status --worktree PATH --expect [report|commit|pr] --report PATH [--base TEXT] [--pane TEXT] [--json]`.

- [ ] **Step 1: Write failing tests** with `CliRunner`, measurement functions patched:
  - `--json` prints one object with keys `verdict`, `reasons`, `expect`, `git`, `pr`, `pane`, `report`; `pr` is `null` when `--expect` is not `pr`.
  - Without `--pane`, `measure_pane` is not called and `pane` is `{"checked": false}`.
  - Exit codes: `0` for `finished`, `1` for `incomplete`/`cut`/`blocked`/`running`, `2` for usage errors (Click's default).
  - Human output (no `--json`): first line `verdict: <value>`, then one `- <reason>` per reason.
  - Worktree that is not a git repo → exit 1, one line naming the path, no traceback (Review Focus 5).
  - Parameter-less smoke: `lh unit status` with no options exits 2 and the usage names `--worktree`, `--expect`, `--report`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** the Click group `unit` with command `status`; compose `measure_*` then `decide()`; serialise dataclasses with `dataclasses.asdict`.
- [ ] **Step 4: Run** the full gate (four checks of `tdd-check.md`) — Expected: all pass, output pristine.
- [ ] **Step 5: Real-path check.** From the worktree: `uv run lh unit status --worktree . --expect commit --report /nonexistent --json` → verdict `incomplete`, reasons include `report missing` and `pane not checked`. Paste the output into the PR body.
- [ ] **Step 6: Commit** `feat(cli): add lh unit status`

---

### Task 6: PR, release, install

Each step that writes to GitHub or the machine needs the operator's ok in the executing session.

- [ ] **Step 1:** Push `feat/unit-status`, open the PR (body via the `pr` skill), wait for every check: `gh pr checks <n>` all `pass`.
- [ ] **Step 2:** Merge, then merge the release-please PR after `/coherence-audit` has run and its result is visible.
- [ ] **Step 3:** `uv tool install --reinstall` at the released tag; verify: `lh unit status --help` lists the options, and `grep -rl "def decide" $(uv tool dir)/lazy-harness/lib/python*/site-packages/lazy_harness/units/`.
- [ ] **Step 4:** `/cleanup-worktree`.

---

### Task 7: Shadow mode in `orchestrate` (dotfiles)

**Files:**
- Modify: `home/dot_config/lazy-harness/profiles/lazy/shared/skills/orchestrate/SKILL.md` in the dotfiles repo, §5 and §6.

Only after Task 6 Step 3 shows the binary installed. Read `~/.config/lazy-harness/profiles/_common/docs/chezmoi.md` before editing.

- [ ] **Step 1:** In §5, after the measurement block, add: run `lh unit status --worktree <wt> --expect <report|commit|pr> --report <scratch>/report-<slug>.md --pane <slug> --json` per unit; the manual measurement still decides.
- [ ] **Step 2:** In §6, add to the per-unit close line: `manual: <verdict> | receipt: <verdict>`, and when they differ, the receipt's `reasons`.
- [ ] **Step 3:** Verify the deployed skill text matches the source (`chezmoi diff` empty for that file after apply), commit in dotfiles `feat(orchestrate): run lh unit status in shadow`.

---

### Task 8: Record the shadow window

**Files:**
- Modify: `specs/backlog.md` (short-path, `docs(backlog): ...`)

- [ ] **Step 1:** Add an open entry: shadow window started `<date of Task 7>`, switch condition (10 units, zero disagreement on `finished`), adoption check 4 weeks after the switch at ≥ 80% (denominator and numerator as §Kill criteria defines), removal action if either fails. Link the design.
- [ ] **Step 2:** Commit and push per `specs/workflow/doc-short-path.md`.
