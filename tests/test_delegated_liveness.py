"""WO-A1 (#795) acceptance tests for the agent-bridge liveness deriver.

Every test builds real files on disk under ``tmp_path`` and points the deriver at that root
either through an explicit ``root`` argument or, for test (9), through the
``A_CONDUCTOR_AGENT_BRIDGE_ROOT`` environment variable read by ``default_agent_bridge_root``.
No deriver function is mocked. No test asserts counts taken from the real machine; the only
real-root test checks no-crash + conservation and skips if no real root exists.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from a_conductor.codex_goal_idle_guard import DelegatedExecutionCensus
from a_conductor.delegated_liveness import (
    CHECKPOINT_FILENAME,
    RESULT_FILE_ALLOWLIST,
    RESULT_FILE_PATTERN,
    TASK_FILENAME,
    DelegatedLivenessResult,
    HarvestCandidate,
    derive_agent_bridge_liveness,
)

ENV_VAR = "A_CONDUCTOR_AGENT_BRIDGE_ROOT"
_ZERO_FIELDS = (
    "starting",
    "running",
    "waiting",
    "stalled",
    "terminal_unharvested",
    "interrupted",
    "terminal",
)
_ALL_FIELDS = _ZERO_FIELDS + ("unknown",)


def _packet(root: Path, lane: str, name: str, *files: str) -> Path:
    packet_dir = root / lane / "tasks" / name
    packet_dir.mkdir(parents=True)
    for file_name in files:
        (packet_dir / file_name).write_text("x\n", encoding="utf-8")
    return packet_dir


def _assert_only_unknown(census: DelegatedExecutionCensus, expected: int) -> None:
    assert isinstance(census, DelegatedExecutionCensus)
    assert census.unknown == expected
    for name in _ZERO_FIELDS:
        assert getattr(census, name) == 0, name


def _independent_packet_count(root: Path) -> int:
    total = 0
    for lane in sorted(p for p in root.iterdir() if p.is_dir()):
        tasks = lane / "tasks"
        if tasks.is_dir():
            total += sum(1 for p in tasks.iterdir() if p.is_dir())
    return total


def test_result_file_without_consume_marker_is_a_candidate_not_a_terminal_count(
    tmp_path: Path,
) -> None:
    # (i)
    _packet(tmp_path, "glm", "wo1", TASK_FILENAME, "result.md")
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert isinstance(result, DelegatedLivenessResult)
    assert result.census.terminal_unharvested == 0
    assert result.census.unknown == 1
    assert [(c.lane, c.packet_name) for c in result.harvest_candidates] == [("glm", "wo1")]


def test_non_grammar_directory_is_unknown_with_no_candidate(tmp_path: Path) -> None:
    # (ii)
    _packet(tmp_path, "gpt", "wo2", "apply_fix.py", "notes.txt")
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert result.harvest_candidates == ()
    _assert_only_unknown(result.census, 1)


def test_result_without_task_is_row2_candidate_not_non_grammar(tmp_path: Path) -> None:
    # (ii) second half: no task.md but an allowlisted result file is NOT non-grammar.
    _packet(tmp_path, "gpt", "wo3", "result.md")
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert [c.reason for c in result.harvest_candidates] == ["RESULT_WITHOUT_PACKET"]
    _assert_only_unknown(result.census, 1)


def test_task_plus_final_result_is_candidate_and_census_stays_unknown(tmp_path: Path) -> None:
    # (5)
    _packet(tmp_path, "glm", "wo4", TASK_FILENAME, "final-result.md")
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert [c.reason for c in result.harvest_candidates] == ["RESULT_CANDIDATE_PRESENT"]
    _assert_only_unknown(result.census, 1)


def test_census_unknown_equals_packet_count(tmp_path: Path) -> None:
    # (6)
    _packet(tmp_path, "glm", "a", TASK_FILENAME, "result.md")
    _packet(tmp_path, "glm", "b", TASK_FILENAME)
    _packet(tmp_path, "gpt", "c", "final-result.md")
    _packet(tmp_path, "gpt", "d", "apply.py")
    result = derive_agent_bridge_liveness(root=tmp_path)
    _assert_only_unknown(result.census, 4)
    assert sum(getattr(result.census, f) for f in _ALL_FIELDS) == 4


def test_loose_files_under_tasks_are_ignored_and_not_fatal(tmp_path: Path) -> None:
    # (7)
    tasks = tmp_path / "glm" / "tasks"
    tasks.mkdir(parents=True)
    (tasks / "wo132-glm-aip1-audit-001.md").write_text("loose\n", encoding="utf-8")
    (tasks / "stray.txt").write_text("loose\n", encoding="utf-8")
    _packet(tmp_path, "glm", "real-packet", TASK_FILENAME, "result.md")
    result = derive_agent_bridge_liveness(root=tmp_path)
    _assert_only_unknown(result.census, 1)
    assert [c.packet_name for c in result.harvest_candidates] == ["real-packet"]


def _real_root() -> Path | None:
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if not local:
        return None
    root = Path(local) / "A-Conductor" / "agent-bridge"
    return root if root.is_dir() else None


@pytest.mark.skipif(_real_root() is None, reason="no real agent-bridge root on this machine")
def test_real_root_does_not_crash_and_conserves() -> None:
    # (8) real-root, read-only: assert no-crash + conservation, never fixed counts.
    root = _real_root()
    assert root is not None
    result = derive_agent_bridge_liveness(root=root)
    independent = _independent_packet_count(root)
    _assert_only_unknown(result.census, independent)
    assert len(result.harvest_candidates) <= independent


def test_env_var_selects_root_without_mocking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # (9) — the deriver honours A_CONDUCTOR_AGENT_BRIDGE_ROOT; nothing is mocked.
    _packet(tmp_path, "glm", "wo9", TASK_FILENAME, "result.md")
    monkeypatch.setenv(ENV_VAR, str(tmp_path))
    result = derive_agent_bridge_liveness()
    _assert_only_unknown(result.census, 1)
    assert [c.packet_name for c in result.harvest_candidates] == ["wo9"]


def test_subdirectories_worktree_and_upstream_are_ignored(tmp_path: Path) -> None:
    # (9b) — two fixtures: one with worktree/, one with upstream/
    p1 = _packet(tmp_path, "glm", "with-worktree", TASK_FILENAME)
    (p1 / "worktree").mkdir()
    (p1 / "worktree" / "result.md").write_text("nested\n", encoding="utf-8")
    p2 = _packet(tmp_path, "glm", "with-upstream", TASK_FILENAME)
    (p2 / "upstream").mkdir()
    (p2 / "upstream" / "final-result.md").write_text("nested\n", encoding="utf-8")
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert result.harvest_candidates == ()
    _assert_only_unknown(result.census, 2)


def test_task_plus_checkpoint_without_result_is_unknown_not_interrupted(
    tmp_path: Path,
) -> None:
    # (9c)
    _packet(tmp_path, "glm", "wo147", TASK_FILENAME, CHECKPOINT_FILENAME)
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert result.census.interrupted == 0
    assert result.census.running == 0
    assert result.census.stalled == 0
    assert result.harvest_candidates == ()
    _assert_only_unknown(result.census, 1)


def test_two_runs_yield_identical_sorted_output(tmp_path: Path) -> None:
    # (9d)
    for name in ("zeta", "alpha", "mid"):
        _packet(tmp_path, "glm", name, TASK_FILENAME, "result.md")
    _packet(tmp_path, "gpt", "b", TASK_FILENAME, "result.md")
    first = derive_agent_bridge_liveness(root=tmp_path)
    second = derive_agent_bridge_liveness(root=tmp_path)
    assert first == second
    assert first.census == second.census
    assert [(c.lane, c.packet_name) for c in first.harvest_candidates] == [
        ("glm", "alpha"),
        ("glm", "mid"),
        ("glm", "zeta"),
        ("gpt", "b"),
    ]


def test_multi_result_packet_counts_once_and_lists_all_files(tmp_path: Path) -> None:
    # (9e)
    _packet(
        tmp_path,
        "glm",
        "batch",
        TASK_FILENAME,
        "final-result.md",
        "phase-a-result.md",
        "phase-b-result.md",
    )
    result = derive_agent_bridge_liveness(root=tmp_path)
    assert result.census.unknown == 1
    assert len(result.harvest_candidates) == 1
    assert result.harvest_candidates[0].result_files == (
        "final-result.md",
        "phase-a-result.md",
        "phase-b-result.md",
    )


def test_candidate_list_has_no_duplicates_and_never_exceeds_packet_count(
    tmp_path: Path,
) -> None:
    # (10)
    _packet(tmp_path, "glm", "x", TASK_FILENAME, "result.md")
    _packet(tmp_path, "gpt", "y", "final-result.md")
    result = derive_agent_bridge_liveness(root=tmp_path)
    keys = [(c.lane, c.packet_name) for c in result.harvest_candidates]
    assert len(keys) == len(set(keys))
    assert len(keys) <= result.census.unknown


def test_result_rejects_duplicate_candidates_and_oversized_candidate_list() -> None:
    # (10) — the frozen result type enforces the invariant itself.
    empty = DelegatedExecutionCensus(
        starting=0, running=0, waiting=0, stalled=0,
        terminal_unharvested=0, interrupted=0, terminal=0, unknown=1,
    )
    dup = HarvestCandidate("glm", "x", "RESULT_CANDIDATE_PRESENT", ("result.md",))
    with pytest.raises(ValueError, match="duplicate"):
        DelegatedLivenessResult(census=empty, harvest_candidates=(dup, dup))
    one_packet = DelegatedExecutionCensus(
        starting=0, running=0, waiting=0, stalled=0,
        terminal_unharvested=0, interrupted=0, terminal=0, unknown=1,
    )
    with pytest.raises(ValueError, match="exceed"):
        DelegatedLivenessResult(
            census=one_packet,
            harvest_candidates=(
                dup,
                HarvestCandidate("gpt", "y", "RESULT_WITHOUT_PACKET", ("final-result.md",)),
            ),
        )


def test_census_type_is_imported_not_subclassed_or_monkeypatched() -> None:
    # (11) — the deriver module imports the frozen type; it must not shadow or subclass it.
    import a_conductor.delegated_liveness as dl

    assert dl.DelegatedExecutionCensus is DelegatedExecutionCensus
    assert type(
        dl.DelegatedExecutionCensus(
            starting=0, running=0, waiting=0, stalled=0,
            terminal_unharvested=0, interrupted=0, terminal=0, unknown=0,
        )
    ) is DelegatedExecutionCensus
    assert not hasattr(dl, "GoalGuardAction")
    assert not hasattr(dl, "GoalIdleGuardVerdict")
    assert not hasattr(dl, "classify_goal_idle")


def test_guard_module_untouched_by_deriver_import() -> None:
    # (11) — importing the deriver must not change the guard module's exported types.
    import a_conductor.codex_goal_idle_guard as guard

    assert guard.DelegatedExecutionCensus is DelegatedExecutionCensus
    assert not hasattr(guard, "derive_agent_bridge_liveness")


def test_result_allowlist_constants_are_reviewable() -> None:
    assert RESULT_FILE_ALLOWLIST == ("result.md", "final-result.md")
    assert RESULT_FILE_PATTERN.match("phase-a-result.md")
    assert not RESULT_FILE_PATTERN.match("phase-1-result.md")
    assert not RESULT_FILE_PATTERN.match("phase-ab-result.md")
    assert not RESULT_FILE_PATTERN.match("result.md.bak")


def test_lane_without_tasks_dir_is_skipped_silently(tmp_path: Path) -> None:
    (tmp_path / "ultra").mkdir()
    (tmp_path / "ultra" / "task.md").write_text("lane-level file\n", encoding="utf-8")
    _packet(tmp_path, "glm", "p", TASK_FILENAME)
    result = derive_agent_bridge_liveness(root=tmp_path)
    _assert_only_unknown(result.census, 1)


def test_missing_root_yields_empty_result(tmp_path: Path) -> None:
    result = derive_agent_bridge_liveness(root=tmp_path / "does-not-exist")
    _assert_only_unknown(result.census, 0)
    assert result.harvest_candidates == ()


# ---------------------------------------------------------------------------
# Reparse-point (symlink / junction) rejection at lane, tasks, and packet levels.
# The target sits OUTSIDE the fixture root and contains a result.md, so a leak is
# observable as a non-empty census or a candidate.
# ---------------------------------------------------------------------------

_OUTSIDE_PACKET = "pkg_out"


def _outside_tree(tmp_path: Path) -> Path:
    outside = tmp_path / "outside"
    packet = outside / "tasks" / _OUTSIDE_PACKET
    packet.mkdir(parents=True)
    (packet / "result.md").write_text("x\n", encoding="utf-8")
    return outside


def _make_symlink(link: Path, target: Path) -> bool:
    try:
        os.symlink(str(target), str(link), target_is_directory=True)
    except (OSError, NotImplementedError, AttributeError):
        return False
    return os.path.lexists(link)


def _make_junction(link: Path, target: Path) -> bool:
    try:
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    except (ImportError, OSError, AttributeError):
        return False
    return os.path.lexists(link)


def _link_levels(root: Path, link_name: str) -> list[tuple[str, Path, Path]]:
    """Return (level, link_path, target) for the three places a link may sit."""
    outside = _outside_tree(root.parent)
    target_tasks = outside / "tasks"
    target_packet = target_tasks / _OUTSIDE_PACKET
    return [
        ("lane", root / link_name, outside),
        ("tasks", root / f"{link_name}-tasks" / "tasks", target_tasks),
        ("packet", root / f"{link_name}-packet" / "tasks" / "p", target_packet),
    ]


def _assert_no_leak(result: DelegatedLivenessResult) -> None:
    _assert_only_unknown(result.census, 0)
    assert result.harvest_candidates == ()
    assert all(c.packet_name != _OUTSIDE_PACKET for c in result.harvest_candidates)


@pytest.mark.parametrize("level", ["lane", "tasks", "packet"])
def test_symlink_outside_root_is_not_enumerated(tmp_path: Path, level: str) -> None:
    # Fix round 1 (QA SHA FAIL): a symlink at any level must not make the deriver read
    # outside the fixture root.
    root = tmp_path / "root"
    root.mkdir()
    cases = {(lvl): (link, target) for lvl, link, target in _link_levels(root, "sym")}
    link, target = cases[level]
    if level == "packet":
        (root / "sym-packet" / "tasks").mkdir(parents=True)
    else:
        link.parent.mkdir(parents=True, exist_ok=True)
    if not _make_symlink(link, target):
        pytest.skip("symlink setup failed: not confirmed on this platform")
    result = derive_agent_bridge_liveness(root=root)
    _assert_no_leak(result)


@pytest.mark.parametrize("level", ["lane", "tasks", "packet"])
def test_junction_outside_root_is_not_enumerated(tmp_path: Path, level: str) -> None:
    # Fix round 1 (QA SHA FAIL): on Windows + Python 3.11 a junction is NOT a symlink
    # (S_ISLNK is False) and DirEntry.is_dir(follow_symlinks=False) returns True, so the
    # deriver must consult st_reparse_tag. Target is outside the root and has result.md.
    root = tmp_path / "root"
    root.mkdir()
    cases = {(lvl): (link, target) for lvl, link, target in _link_levels(root, "jnc")}
    link, target = cases[level]
    if level == "packet":
        (root / "jnc-packet" / "tasks").mkdir(parents=True)
    else:
        link.parent.mkdir(parents=True, exist_ok=True)
    if not _make_junction(link, target):
        pytest.skip("junction setup failed: not confirmed on Windows")
    result = derive_agent_bridge_liveness(root=root)
    _assert_no_leak(result)


def test_junction_lane_alias_does_not_double_count(tmp_path: Path) -> None:
    # A junction at the lane level that points to a REAL lane directory inside the root
    # must not make packets appear twice (alias + real).
    root = tmp_path / "root"
    root.mkdir()
    real_lane = root / "glmreal"
    (real_lane / "tasks" / "p1").mkdir(parents=True)
    (real_lane / "tasks" / "p1" / "result.md").write_text("x\n", encoding="utf-8")
    alias = root / "glm"
    if not _make_junction(alias, real_lane):
        pytest.skip("junction setup failed: not confirmed on Windows")
    result = derive_agent_bridge_liveness(root=root)
    _assert_only_unknown(result.census, 1)
    assert [(c.lane, c.packet_name) for c in result.harvest_candidates] == [("glmreal", "p1")]


def test_unreadable_packet_dir_is_counted_once_without_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Architect decision (a): a packet directory that cannot be listed is still counted once
    # in unknown, yields no candidate, and nothing is inferred about it. Conservation is
    # against the packet dirs enumerated in this pass.
    _packet(tmp_path, "glm", "good", TASK_FILENAME, "result.md")
    bad = tmp_path / "glm" / "tasks" / "bad"
    bad.mkdir()
    original_scandir = os.scandir
    denied = os.path.normcase(str(bad))

    def fake_scandir(path="."):
        # Inject an OSError for exactly one packet directory; everything else is the real
        # scandir. This simulates a permission-denied / vanished packet mid-scan.
        if os.path.normcase(str(path)) == denied:
            raise PermissionError(13, "Permission denied")
        return original_scandir(path)

    monkeypatch.setattr(os, "scandir", fake_scandir)
    result = derive_agent_bridge_liveness(root=tmp_path)
    _assert_only_unknown(result.census, 2)
    assert [c.packet_name for c in result.harvest_candidates] == ["good"]
