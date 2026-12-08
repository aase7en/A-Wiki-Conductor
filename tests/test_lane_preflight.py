"""Tests for scripts/lane_preflight.py (WO-P1-806 deliverable 1)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "lane_preflight.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("lane_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


preflight = _load_script()

NOTE = "docs/note.md"
NEW = "docs/new_note.md"
IDENTITY = ("-c", "user.name=test", "-c", "user.email=test@example.com")


def _git(worktree: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(worktree), *args], check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _perm(scope: dict) -> dict:
    return scope["agent"]["code"]["permission"]


def _scope(read_paths: list[str], edit_paths: list[str]) -> dict:
    """Build a passing permission manifest; every EDIT path is readable too."""
    return {
        "agent": {
            "code": {
                "permission": {
                    "read": {"*": "deny", **dict.fromkeys([*read_paths, *edit_paths], "allow")},
                    "edit": {"*": "deny", **dict.fromkeys(edit_paths, "allow")},
                    "bash": "deny",
                    "task": "deny",
                    "skill": "deny",
                    "websearch": "deny",
                    "webfetch": "deny",
                    "external_directory": "deny",
                    "kilo_local_recall": "deny",
                    "goal": "allow",
                    "goal_report": "allow",
                }
            }
        }
    }


def _objective(
    worktree: Path, read_paths: list[str], edit_paths: list[str], native: bool = False
) -> str:
    """Name the working directory once, every READ path once and every EDIT path once."""

    def show(path: Path) -> str:
        return str(path) if native else path.as_posix()

    lines = [f"Working directory: {show(worktree)}"]
    lines += [f"READ {show(worktree / rel)}" for rel in read_paths]
    lines += [f"EDIT {show(worktree / rel)}" for rel in edit_paths]
    return "\n".join(lines) + "\n"


@dataclass
class _Repo:
    worktree: Path
    attempt: Path
    head: str


def _note_blob(repo: _Repo) -> str:
    return _git(repo.worktree, "rev-parse", f"HEAD:{NOTE}")


def _write_packet(
    repo: _Repo,
    read_paths: list[str],
    edit_paths: list[str],
    objective: str | None = None,
    scope: dict | None = None,
) -> Path:
    """Write scope.json and objective.txt into the attempt directory; return it."""
    if scope is None:
        scope = _scope(read_paths, edit_paths)
    if objective is None:
        objective = _objective(repo.worktree, read_paths, edit_paths)
    _write(repo.attempt / "scope.json", json.dumps(scope, indent=2) + "\n")
    _write(repo.attempt / "objective.txt", objective)
    return repo.attempt


def _argv(repo: _Repo, expected_head: str | None = None) -> list[str]:
    head = repo.head if expected_head is None else expected_head
    return [
        "--attempt-dir",
        str(repo.attempt),
        "--worktree",
        str(repo.worktree),
        "--expected-head",
        head,
    ]


@pytest.fixture
def repo(tmp_path: Path) -> _Repo:
    root = tmp_path.resolve()
    worktree = root / "repo"
    attempt = root / "attempt"
    _write(worktree / NOTE, "note v1\n")
    _git(worktree, "init", "-q")
    _git(worktree, "add", ".")
    _git(worktree, *IDENTITY, "commit", "-q", "-m", "init")
    return _Repo(worktree, attempt, _git(worktree, "rev-parse", "HEAD"))


def test_default_packet_passes(repo: _Repo, capsys: pytest.CaptureFixture[str]) -> None:
    _write_packet(repo, [NOTE], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert report.passed() is True
    assert report.read_paths == [NOTE, NEW]
    assert report.edit_paths == [NEW]
    assert report.blobs == {NOTE: _note_blob(repo), NEW: "(new file)"}
    assert preflight.main(_argv(repo)) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == "PREFLIGHT PASS"


def test_wrong_expected_head_fails(repo: _Repo, capsys: pytest.CaptureFixture[str]) -> None:
    _write_packet(repo, [NOTE], [NEW])
    wrong = "0" * 40
    report = preflight.run_preflight(repo.attempt, repo.worktree, wrong)
    assert report.failures == [f"HEAD {repo.head} != expected {wrong}"]
    assert preflight.main(_argv(repo, wrong)) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-2:] == ["PREFLIGHT FAIL", f"  - HEAD {repo.head} != expected {wrong}"]


def test_modified_tracked_file_fails(repo: _Repo) -> None:
    _write_packet(repo, [NOTE], [NEW])
    _write(repo.worktree / NOTE, "note v2\n")
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert any(
        item.startswith("tracked changes in lane worktree: ") and NOTE in item
        for item in report.failures
    )
    assert preflight.main(_argv(repo)) == 1


def test_read_path_differing_from_head_fails(repo: _Repo) -> None:
    _write_packet(repo, [NOTE], [NEW])
    _write(repo.worktree / NOTE, "note v2\n")
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    on_disk = _git(repo.worktree, "hash-object", NOTE)
    at_head = _git(repo.worktree, "rev-parse", f"HEAD:{NOTE}")
    assert on_disk != at_head
    expected = f"READ path differs from HEAD: {NOTE} ({on_disk[:8]} vs {at_head[:8]})"
    assert expected in report.failures


def test_read_path_missing_on_disk_fails(repo: _Repo) -> None:
    _write_packet(repo, [NOTE, "docs/missing.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == ["READ path missing on disk: docs/missing.md"]


def test_untracked_read_path_needs_runs_prefix(repo: _Repo) -> None:
    _write(repo.worktree / "docs" / "scratch.md", "scratch\n")
    _write_packet(repo, [NOTE, "docs/scratch.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "READ path is neither tracked nor an ignored runs/ input: docs/scratch.md"
    assert expected in report.failures

    _write(repo.worktree / "runs" / "input.md", "input\n")
    _write_packet(repo, [NOTE, "runs/input.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert report.blobs["runs/input.md"] == _git(repo.worktree, "hash-object", "runs/input.md")


def test_new_edit_path_and_missing_parent(repo: _Repo) -> None:
    _write_packet(repo, [NOTE], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert report.blobs == {NOTE: _note_blob(repo), NEW: "(new file)"}

    orphan = "docs/missing_dir/new_note.md"
    _write_packet(repo, [NOTE], [orphan])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == [f"EDIT path parent directory missing: {orphan}"]


def test_objective_paths_must_match_manifest(repo: _Repo) -> None:
    base = _objective(repo.worktree, [NOTE], [NEW])

    def failures_for(objective: str) -> list[str]:
        attempt = _write_packet(repo, [NOTE], [NEW], objective=objective)
        return preflight.run_preflight(attempt, repo.worktree, repo.head).failures

    outside = (repo.worktree / "docs" / "other.md").as_posix()
    named = base + f"READ {outside}\n"
    assert f"objective names a non-manifest path: {outside}" in failures_for(named)
    stray = (repo.attempt / "stray.md").as_posix()
    named = base + f"READ {stray}\n"
    assert f"objective names a non-manifest path: {stray}" in failures_for(named)

    twice = (repo.worktree / NOTE).as_posix()
    named = base + f"READ {twice}\n"
    assert f"objective names {NOTE} 2 times (expected once)" in failures_for(named)

    without_note = _objective(repo.worktree, [], [NEW])
    assert failures_for(without_note) == [f"manifest path not named in objective: {NOTE}"]

    twice_dir = base + f"Working directory: {repo.worktree.as_posix()}\n"
    expected = "objective names the working directory 2 times (expected once)"
    assert failures_for(twice_dir) == [expected]


def test_scope_shape_failures(repo: _Repo) -> None:
    def failures_for(scope: dict) -> list[str]:
        attempt = _write_packet(repo, [NOTE], [NEW], scope=scope)
        return preflight.run_preflight(attempt, repo.worktree, repo.head).failures

    scope = _scope([NOTE], [NEW])
    read = _perm(scope)["read"]
    _perm(scope)["read"] = {key: value for key, value in read.items() if key != "*"} | {"*": "deny"}
    expected = f"read: first rule is not the catch-all: ['{NOTE}', '{NEW}', '*']"
    assert failures_for(scope) == [expected]

    scope = _scope([NOTE], [NEW])
    _perm(scope)["edit"]["*"] = "allow"
    assert failures_for(scope) == ["edit: catch-all is not deny"]

    scope = _scope([NOTE], [NEW])
    del _perm(scope)["read"]["*"]
    assert "read: catch-all appears 0 times" in failures_for(scope)

    scope = _scope([NOTE], [NEW])
    _perm(scope)["read"][NOTE] = "deny"
    assert failures_for(scope) == [f"read: non-catch-all rule is not an allow: {NOTE}"]

    scope = _scope([NOTE], [NEW])
    _perm(scope)["bash"] = "allow"
    assert failures_for(scope) == ["bash is not denied"]

    scope = _scope([NOTE], [NEW])
    _perm(scope)["goal"] = "deny"
    assert failures_for(scope) == ["goal is not allowed"]

    scope = _scope([NOTE], [NEW])
    del _perm(scope)["read"][NEW]
    assert failures_for(scope) == [f"EDIT path is not readable: {NEW}"]


def test_platform_native_paths_pass(repo: _Repo) -> None:
    objective = _objective(repo.worktree, [NOTE], [NEW], native=True)
    assert str(repo.worktree / NOTE) in objective
    _write_packet(repo, [NOTE], [NEW], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    named = [repo.worktree, repo.worktree / NOTE, repo.worktree / NEW]
    assert report.named_counts == {str(path): 1 for path in named}


def test_url_in_objective_is_not_a_path(repo: _Repo) -> None:
    url = "https://github.com/aase7en/A-Wiki-Conductor/issues/806"
    objective = _objective(repo.worktree, [NOTE], [NEW]) + f"Reference: {url}\n"
    _write_packet(repo, [NOTE], [NEW], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert len(report.named_counts) == 3


def test_format_report_layout(repo: _Repo) -> None:
    _write_packet(repo, [NOTE], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    note_blob = _git(repo.worktree, "rev-parse", f"HEAD:{NOTE}")
    assert len(note_blob) == 40
    assert preflight.format_report(report).splitlines() == [
        f"worktree {repo.worktree.name} HEAD {repo.head[:12]} shallow=false",
        "manifest: 2 READ, 1 EDIT, objective names 3 paths",
        "  " + note_blob.ljust(42) + " " + NOTE,
        "  " + "(new file)".ljust(42) + " " + NEW,
        "PREFLIGHT PASS",
    ]
