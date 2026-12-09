"""Tests for scripts/lane_preflight.py (WO-P1-806 deliverable 1)."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "lane_preflight.py"
pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is required")


def _load_script():
    spec = importlib.util.spec_from_file_location("lane_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


preflight = _load_script()

NOTE = "docs/note.md"
NEW = "docs/new_note.md"


def _identity(root: Path) -> tuple[str, ...]:
    """Return the commit identity options; hooks are pointed at nothing."""
    return (
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.com",
        "-c",
        "commit.gpgsign=false",
        "-c",
        f"core.hooksPath={root / 'no-hooks'}",
    )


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


def _argv_for(attempt: Path, worktree: Path, head: str) -> list[str]:
    return ["--attempt-dir", str(attempt), "--worktree", str(worktree), "--expected-head", head]


def _argv(repo: _Repo, expected_head: str | None = None) -> list[str]:
    head = repo.head if expected_head is None else expected_head
    return _argv_for(repo.attempt, repo.worktree, head)


def _make_repo(root: Path, ignore_runs: bool = True) -> _Repo:
    """Create the small repository and the attempt directory under root."""
    root = root.resolve()
    worktree = root / "repo"
    attempt = root / "attempt"
    _write(worktree / NOTE, "note v1\n")
    if ignore_runs:
        _write(worktree / ".gitignore", "runs/\n")
    _git(worktree, "init", "-q")
    _git(worktree, "add", ".")
    _git(worktree, *_identity(root), "commit", "-q", "-m", "init")
    return _Repo(worktree, attempt, _git(worktree, "rev-parse", "HEAD"))


@pytest.fixture
def repo(tmp_path: Path) -> _Repo:
    return _make_repo(tmp_path)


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

    other = f"{repo.worktree.as_posix()}/docs/../docs/note.md"
    named = f"Working directory: {repo.worktree.as_posix()}\nREAD {twice}\nREAD {other}\n"
    named += f"EDIT {(repo.worktree / NEW).as_posix()}\n"
    expected = f"objective names {NOTE} 2 times (expected once)"
    assert failures_for(named) == [expected]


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
    assert len(note_blob) == len(repo.head)
    assert preflight.format_report(report).splitlines() == [
        f"worktree {repo.worktree.name} HEAD {repo.head[:12]} shallow=false",
        "manifest: 2 READ, 1 EDIT, objective names 3 paths",
        "  " + note_blob.ljust(42) + " " + NOTE,
        "  " + "(new file)".ljust(42) + " " + NEW,
        "PREFLIGHT PASS",
    ]


def test_fail_closed_paths(
    repo: _Repo, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def assert_fails_closed(argv: list[str], part: str) -> None:
        assert preflight.main(argv) == 1
        lines = capsys.readouterr().out.strip().splitlines()
        assert lines[-2] == "PREFLIGHT FAIL"
        assert lines[-1].startswith(f"  - {part}: ")
        assert "could not be checked" in lines[-1] or "could not run" in lines[-1]

    _write_packet(repo, [NOTE], [NEW])
    (repo.attempt / "scope.json").unlink()
    assert_fails_closed(_argv(repo), "scope.json could not be checked")

    _write(repo.attempt / "scope.json", "{")
    assert_fails_closed(_argv(repo), "scope.json could not be checked")

    _write(repo.attempt / "scope.json", "[]")
    assert_fails_closed(_argv(repo), "scope.json could not be checked")

    _write_packet(repo, [NOTE], [NEW])
    (repo.attempt / "objective.txt").unlink()
    assert_fails_closed(_argv(repo), "objective.txt could not be checked")

    _write_packet(repo, [NOTE], [NEW])
    empty = tmp_path / "empty"
    empty.mkdir()
    assert preflight.main(_argv_for(repo.attempt, empty, repo.head)) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert "PREFLIGHT FAIL" in lines
    assert any("repository identity could not be checked" in line for line in lines)


def test_preexisting_edit_path(repo: _Repo) -> None:
    objective = _objective(repo.worktree, [], [NOTE])
    _write_packet(repo, [NOTE], [NOTE], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert report.blobs == {NOTE: _note_blob(repo)}

    scratch = "docs/scratch.md"
    _write(repo.worktree / scratch, "scratch\n")
    _write_packet(repo, [NOTE], [scratch])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    read_failure = f"READ path is neither tracked nor an ignored runs/ input: {scratch}"
    edit_failure = f"EDIT path is neither tracked nor an ignored runs/ file: {scratch}"
    assert report.failures == [read_failure, edit_failure]


def test_unknown_permission_key_must_deny(repo: _Repo) -> None:
    scope = _scope([NOTE], [NEW])
    _perm(scope)["mcp"] = "allow"
    attempt = _write_packet(repo, [NOTE], [NEW], scope=scope)
    report = preflight.run_preflight(attempt, repo.worktree, repo.head)
    expected = "permission key not covered by the preflight is not denied: mcp"
    assert report.failures == [expected]

    scope = _scope([NOTE], [NEW])
    _perm(scope)["mcp"] = "deny"
    attempt = _write_packet(repo, [NOTE], [NEW], scope=scope)
    report = preflight.run_preflight(attempt, repo.worktree, repo.head)
    assert report.failures == []


def test_manifest_key_must_be_normalised(repo: _Repo) -> None:
    plain = _objective(repo.worktree, [NOTE], [NEW])
    bad_keys = (
        "",
        ".",
        "/abs/note.md",
        "C:/note.md",
        "docs\\note.md",
        "docs//note.md",
        "docs/./note.md",
        "docs/../note.md",
    )
    for key in bad_keys:
        attempt = _write_packet(repo, [NOTE, key], [NEW], objective=plain)
        report = preflight.run_preflight(attempt, repo.worktree, repo.head)
        expected = f"manifest path is not a normalised relative file path: {key}"
        assert expected in report.failures

    objective = _objective(repo.worktree, [NOTE, "docs"], [NEW])
    attempt = _write_packet(repo, [NOTE, "docs"], [NEW, "docs"], objective=objective)
    report = preflight.run_preflight(attempt, repo.worktree, repo.head)
    assert "EDIT path is not a regular file: docs" in report.failures


def test_manifest_key_rejects_glob_characters(repo: _Repo) -> None:
    plain = _objective(repo.worktree, [NOTE], [NEW])
    for key in ("src/?ain.py", "src/*.py", "docs/a[b.md", "docs/a]b.md"):
        attempt = _write_packet(repo, [NOTE, key], [NEW], objective=plain)
        report = preflight.run_preflight(attempt, repo.worktree, repo.head)
        expected = f"manifest path is not a normalised relative file path: {key}"
        assert expected in report.failures


def test_path_expression(repo: _Repo, tmp_path: Path) -> None:
    note = (repo.worktree / NOTE).as_posix()
    new = (repo.worktree / NEW).as_posix()
    objective = (
        f"Working directory: {repo.worktree.as_posix()}\n"
        f"Read {note}.\n"
        f"Create [{new}].\n"
    )
    _write_packet(repo, [NOTE], [NEW], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []

    spaced = _make_repo(tmp_path / "with space")
    _write_packet(spaced, [NOTE], [NEW])
    report = preflight.run_preflight(spaced.attempt, spaced.worktree, spaced.head)
    expected = f"working directory path contains whitespace: {spaced.worktree}"
    assert expected in report.failures


def test_punctuation_retry_needs_a_missing_path(repo: _Repo) -> None:
    def failures_for(objective: str) -> list[str]:
        attempt = _write_packet(repo, [NOTE], [NEW], objective=objective)
        return preflight.run_preflight(attempt, repo.worktree, repo.head).failures

    note = (repo.worktree / NOTE).as_posix()
    look_alike = f"{note}!"
    _write(repo.worktree / "docs" / "note.md!", "look-alike\n")
    assert failures_for(f"Read {look_alike}\n") == [
        f"objective names a non-manifest path: {look_alike}",
        f"manifest path not named in objective: {NEW}",
        f"manifest path not named in objective: {NOTE}",
    ]

    attempt = _write_packet(repo, [NOTE], [NEW], objective=f"Read {note}:\n")
    report = preflight.run_preflight(attempt, repo.worktree, repo.head)
    assert report.failures == [f"manifest path not named in objective: {NEW}"]
    assert report.named_counts == {note: 1}


def test_punctuation_retry_does_not_probe_outside_the_worktree(
    repo: _Repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    probed: list[str] = []

    def spy(raw: str) -> bool:
        probed.append(raw)
        return False

    monkeypatch.setattr(preflight, "_exact_name_exists", spy)
    token = "//host-unreachable.example/share/x.md"
    objective = _objective(repo.worktree, [NOTE], [NEW]) + f"See {token}\n"
    _write_packet(repo, [NOTE], [NEW], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == [f"objective names a non-manifest path: {token}"]
    assert probed == []


def test_runs_carve_out_needs_git_ignore(repo: _Repo, tmp_path: Path) -> None:
    _write(repo.worktree / "runs" / "input.md", "input\n")
    _write_packet(repo, [NOTE, "runs/input.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []

    bare = _make_repo(tmp_path / "bare", ignore_runs=False)
    _write(bare.worktree / "runs" / "input.md", "input\n")
    _write_packet(bare, [NOTE, "runs/input.md"], [NEW])
    report = preflight.run_preflight(bare.attempt, bare.worktree, bare.head)
    expected = "READ path under runs/ is not ignored by git: runs/input.md"
    assert report.failures == [expected]

    _write(repo.worktree / "runs" / "edit.md", "edit\n")
    _write_packet(repo, [NOTE], ["runs/edit.md"])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []

    _write(bare.worktree / "runs" / "edit.md", "edit\n")
    _write_packet(bare, [NOTE], ["runs/edit.md"])
    report = preflight.run_preflight(bare.attempt, bare.worktree, bare.head)
    expected = "EDIT path under runs/ is not ignored by git: runs/edit.md"
    assert expected in report.failures

    _write_packet(bare, [NOTE], ["runs/new.md"])
    report = preflight.run_preflight(bare.attempt, bare.worktree, bare.head)
    expected = "EDIT path under runs/ is not ignored by git: runs/new.md"
    assert report.failures == [expected]


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need privilege on Windows")
def test_runs_symbolic_links_are_rejected(repo: _Repo, tmp_path: Path) -> None:
    link = repo.worktree / "runs" / "link.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(repo.worktree / NOTE, link)
    _write_packet(repo, [NOTE, "runs/link.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "READ path is a symbolic link: runs/link.md"
    assert report.failures == [expected]
    assert "runs/link.md" not in report.blobs

    _write_packet(repo, [NOTE], ["runs/link.md"])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "EDIT path is a symbolic link: runs/link.md"
    assert expected in report.failures

    outside = tmp_path / "outside"
    _write(outside / "x.md", "x\n")
    os.symlink(outside, repo.worktree / "runs" / "data")
    _write_packet(repo, [NOTE, "runs/data/x.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "READ path escapes the worktree through a link: runs/data/x.md"
    assert report.failures == [expected]

    _write_packet(repo, [NOTE], ["runs/data/new.md"])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "EDIT path escapes the worktree through a link: runs/data/new.md"
    assert report.failures == [expected]
    assert "runs/data/new.md" not in report.blobs


@pytest.mark.skipif(os.name != "nt", reason="junctions exist only on Windows")
def test_runs_junction_is_rejected_on_windows(repo: _Repo, tmp_path: Path) -> None:
    import _winapi

    outside = tmp_path / "outside"
    _write(outside / "x.md", "x\n")
    (repo.worktree / "runs").mkdir(parents=True, exist_ok=True)
    _winapi.CreateJunction(str(outside), str(repo.worktree / "runs" / "data"))
    _write_packet(repo, [NOTE, "runs/data/x.md"], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    expected = "READ path escapes the worktree through a link: runs/data/x.md"
    assert report.failures == [expected]


def test_crlf_working_tree_matches_head(repo: _Repo) -> None:
    """The file is added so that git refreshes the index entry; the head is unchanged."""
    _git(repo.worktree, "config", "core.autocrlf", "true")
    _write(repo.worktree / NOTE, "note v1\r\n")
    _git(repo.worktree, "add", NOTE)
    _write_packet(repo, [NOTE], [NEW])
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []
    assert report.blobs[NOTE] == _note_blob(repo)
    assert b"\r\n" in (repo.worktree / NOTE).read_bytes()


@pytest.mark.skipif(os.name != "nt", reason="drive letters exist only on Windows")
def test_lowercase_drive_letter_passes(repo: _Repo) -> None:
    native = str(repo.worktree)
    lowered = native[0].lower() + native[1:]
    objective = _objective(repo.worktree, [NOTE], [NEW], native=True).replace(native, lowered)
    _write_packet(repo, [NOTE], [NEW], objective=objective)
    report = preflight.run_preflight(repo.attempt, repo.worktree, repo.head)
    assert report.failures == []


DENIED = (
    "bash",
    "task",
    "skill",
    "websearch",
    "webfetch",
    "external_directory",
    "kilo_local_recall",
)
ALLOWED = ("goal", "goal_report")


@pytest.mark.parametrize(
    "tool, value, expected",
    [(tool, "allow", f"{tool} is not denied") for tool in DENIED]
    + [(tool, "deny", f"{tool} is not allowed") for tool in ALLOWED],
)
def test_permission_tools_are_pinned(repo: _Repo, tool: str, value: str, expected: str) -> None:
    assert preflight.DENIED_TOOLS == DENIED
    assert preflight.ALLOWED_TOOLS == ALLOWED
    scope = _scope([NOTE], [NEW])
    _perm(scope)[tool] = value
    attempt = _write_packet(repo, [NOTE], [NEW], scope=scope)
    report = preflight.run_preflight(attempt, repo.worktree, repo.head)
    assert report.failures == [expected]
