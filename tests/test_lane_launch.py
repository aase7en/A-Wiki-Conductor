"""Tests for scripts/lane_launch.py (WO-P1-806 deliverable 2)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "lane_launch.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("lane_launch", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


launch = _load_script()

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is required")

RUN_ID = "run:WO-P1-806:impl-02:1:a1:abcdef012345"
RECEIPT = "launch-receipt.json"


def _git(worktree: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(worktree), *arguments], check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _identity(tmp_path: Path) -> tuple[str, ...]:
    """Return the commit identity options; hooks are pointed at nothing."""
    return (
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.com",
        "-c",
        "commit.gpgsign=false",
        "-c",
        f"core.hooksPath={tmp_path / 'no-hooks'}",
    )


def _child(code: str) -> list[str]:
    """Return the dummy child: the test interpreter running the given code."""
    return [sys.executable, "-c", code]


def _sleep(seconds: int) -> list[str]:
    """Return a dummy child that sleeps for the given number of seconds."""
    return _child(f"import time; time.sleep({seconds})")


@dataclass
class _Repo:
    worktree: Path
    attempt: Path
    head: str
    receipts: list[Path] = field(default_factory=list)

    @property
    def receipt(self) -> Path:
        return self.attempt / RECEIPT

    def start(self) -> list[str]:
        """Return the command line that starts the child on this attempt directory."""
        return ["start", "--attempt-dir", str(self.attempt), "--worktree", str(self.worktree)]

    def wait(self) -> list[str]:
        """Return the command line of a short wait on this attempt directory."""
        return self.lane("wait", "--timeout", "30", "--poll", "0.2")

    def lane(self, command: str, *options: str) -> list[str]:
        """Return the command line of one launcher command on this attempt directory."""
        return [command, "--attempt-dir", str(self.attempt), *options]


def _make_repo(tmp_path: Path) -> _Repo:
    """Make an attempt directory with a pointer, and a clean git repository beside it."""
    worktree = tmp_path / "worktree"
    worktree.mkdir()
    (worktree / "note.txt").write_text("lane launch\n", encoding="utf-8")
    _git(worktree, "init", "-q")
    _git(worktree, "add", "note.txt")
    _git(worktree, *_identity(tmp_path), "commit", "-q", "-m", "init")
    attempt = tmp_path / "attempt"
    attempt.mkdir()
    (attempt / "pointer.md").write_text(f"delegated_run_id: {RUN_ID}\n", encoding="utf-8")
    head = _git(worktree, "rev-parse", "HEAD")
    return _Repo(worktree=worktree, attempt=attempt, head=head)


def _launch(repo: _Repo, *child: str) -> int:
    """Start the child through the launcher; the fixture stops it afterwards."""
    code = launch.main([*repo.start(), "--", *child])
    if code == 0:
        repo.receipts.append(repo.receipt)
    return code


def _is_recorded(entry: dict) -> bool:
    """Tell whether the PID of a receipt entry is still the process it recorded."""
    observed = launch.observe_identity(entry.get("pid"))
    if observed is None:
        return False
    return observed.get("created_epoch_ms") == entry.get("created_epoch_ms")


def _reap(pid: int) -> None:
    """Collect the wrapper, a child of the test process, so that no zombie is left."""
    deadline = time.monotonic() + 5.0
    while True:
        try:
            finished, _ = os.waitpid(pid, os.WNOHANG)
        except OSError:
            return
        if finished == pid or time.monotonic() >= deadline:
            return
        time.sleep(0.02)


def _stop(receipt: Path) -> None:
    """End a lane a test started; a PID is signalled only while it is the recorded one."""
    try:
        recorded = launch.read_receipt(receipt)
    except ValueError:
        return
    if recorded.get("state") == "EXITED":
        return
    wrapper = recorded.get("wrapper") or {}
    child = recorded.get("child") or {}
    if sys.platform == "win32":
        if _is_recorded(wrapper):
            subprocess.run(
                ["taskkill", "/PID", str(wrapper["pid"]), "/T", "/F"],
                check=False,
                capture_output=True,
            )
        return
    for entry in (child, wrapper):
        if _is_recorded(entry):
            os.kill(entry["pid"], signal.SIGTERM)
    if wrapper.get("pid"):
        _reap(int(wrapper["pid"]))


@pytest.fixture
def repo(tmp_path: Path) -> Iterator[_Repo]:
    made = _make_repo(tmp_path)
    yield made
    for receipt in made.receipts:
        _stop(receipt)


def test_start_returns_promptly_and_writes_the_receipt(
    repo: _Repo, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    written: list[dict] = []
    write_receipt = launch.write_receipt

    def record(path: Path, receipt: dict) -> None:
        """Keep a copy of each receipt this process writes, before it can change."""
        write_receipt(path, receipt)
        written.append(json.loads(json.dumps(receipt)))

    monkeypatch.setattr(launch, "write_receipt", record)
    begun = time.monotonic()
    code = _launch(repo, *_sleep(3))
    elapsed = time.monotonic() - begun
    out = capsys.readouterr().out
    assert code == 0
    assert elapsed < 2
    receipt = written[0]
    line = f"LANE_START wrapper_pid={receipt['wrapper']['pid']} receipt={repo.receipt}"
    assert out.strip() == line
    assert receipt["state"] == "STARTING"
    assert receipt["argv"] == _sleep(3)
    assert len(receipt["argv_digest"]) == 64
    assert receipt["run_id"] == RUN_ID
    assert receipt["head"] == repo.head
    assert receipt["exit_code"] is None
    assert receipt["ended_epoch_ms"] is None
    assert receipt["spawn_error"] is None
    assert launch.read_receipt(repo.receipt)["argv"] == receipt["argv"]


def test_start_refuses_an_existing_receipt(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _launch(repo, *_child("pass")) == 0
    assert launch.main(repo.wait()) == 0
    before = repo.receipt.read_bytes()
    capsys.readouterr()
    code = launch.main([*repo.start(), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip() == "LANE_REFUSED receipt exists"
    assert repo.receipt.read_bytes() == before


def test_start_refuses_a_missing_attempt_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing"
    code = launch.main(["start", "--attempt-dir", str(missing), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip().startswith("LANE_REFUSED")
    assert list(tmp_path.iterdir()) == []


def test_wait_reports_the_exit_code(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    code = "import sys\nprint('out')\nprint('err', file=sys.stderr)\nraise SystemExit(3)"
    assert _launch(repo, *_child(code)) == 0
    capsys.readouterr()
    assert launch.main(repo.wait()) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("LANE_STATE state=EXITED exit_code=3 wrapper_pid=")
    stdout_log = (repo.attempt / "child-stdout.log").read_text(encoding="utf-8")
    stderr_log = (repo.attempt / "child-stderr.log").read_text(encoding="utf-8")
    assert stdout_log.splitlines()[-1] == "out"
    assert stderr_log.splitlines()[-1] == "err"


def test_status_transitions(repo: _Repo, capsys: pytest.CaptureFixture[str]) -> None:
    assert _launch(repo, *_sleep(3)) == 0
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 2
    assert "state=RUNNING" in capsys.readouterr().out
    assert launch.main(repo.wait()) == 0
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 0
    assert "state=EXITED" in capsys.readouterr().out


def test_wait_timeout_is_recovery_required_and_kills_nothing(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _launch(repo, *_sleep(8)) == 0
    capsys.readouterr()
    begun = time.monotonic()
    assert launch.main(repo.lane("wait", "--timeout", "1")) == 5
    elapsed = time.monotonic() - begun
    lines = capsys.readouterr().out.splitlines()
    assert elapsed < 7
    assert len(lines) == 2
    assert lines[0].startswith("LANE_STATE state=RUNNING exit_code=- wrapper_pid=")
    assert lines[1] == "LANE_WAIT timeout=1 RECOVERY_REQUIRED"
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 2
    assert "state=RUNNING" in capsys.readouterr().out


def _hand_receipt(attempt: Path, pid: int, created_epoch_ms: int | None) -> None:
    """Write a receipt by hand whose wrapper has the given PID and creation time."""
    attempt.mkdir(parents=True)
    receipt = {
        "schema": 1,
        "run_id": None,
        "worktree": str(attempt),
        "head": None,
        "argv": [],
        "argv_digest": "",
        "started_epoch_ms": 0,
        "wrapper": {"pid": pid, "created_epoch_ms": created_epoch_ms},
        "child": None,
        "state": "RUNNING",
        "exit_code": None,
        "ended_epoch_ms": None,
        "spawn_error": None,
    }
    (attempt / RECEIPT).write_text(json.dumps(receipt), encoding="utf-8")


def test_unknown_when_the_wrapper_is_gone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    process = subprocess.Popen(_child("pass"))
    pid = process.pid
    observed = launch.observe_identity(pid)
    process.wait()
    del process
    created = observed["created_epoch_ms"] if observed else None
    attempt = tmp_path / "gone"
    _hand_receipt(attempt, pid, created)
    assert launch.main(["status", "--attempt-dir", str(attempt)]) == 3
    expected = f"LANE_STATE state=UNKNOWN exit_code=- wrapper_pid={pid} child_pid=-"
    assert capsys.readouterr().out.splitlines() == [expected]


def test_unknown_when_the_pid_was_reused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    real = launch.observe_identity(os.getpid())
    assert real is not None
    attempt = tmp_path / "reused"
    _hand_receipt(attempt, os.getpid(), real["created_epoch_ms"] + 1)
    assert launch.main(["status", "--attempt-dir", str(attempt)]) == 3
    assert "state=UNKNOWN" in capsys.readouterr().out


def test_no_receipt(repo: _Repo, capsys: pytest.CaptureFixture[str]) -> None:
    assert launch.main(repo.lane("status")) == 4
    assert capsys.readouterr().out.strip() == "LANE_STATE state=NO_RECEIPT"
    with pytest.raises(ValueError):
        launch.read_receipt(repo.receipt)
    (repo.attempt / RECEIPT).write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        launch.read_receipt(repo.receipt)
    (repo.attempt / RECEIPT).write_text("not json", encoding="utf-8")
    assert launch.main(repo.lane("status")) == 4
    assert capsys.readouterr().out.strip() == "LANE_STATE state=NO_RECEIPT"


def test_error_labels() -> None:
    text = (
        "nothing to see\n"
        "message=\"stream error\" in the stream\n"
        "[1302] retrying\n"
        "Rate limit reached for the model\n"
        "โควตาของคุณหมดแล้ว\n"
        "the QUOTA is gone\n"
    )
    assert launch.error_labels(text) == [
        {
            "label": "PROVIDER_STREAM_ERROR",
            "line": 2,
            "text": "message=\"stream error\" in the stream",
        },
        {"label": "RATE_LIMITED_CANDIDATE", "line": 3, "text": "[1302] retrying"},
        {
            "label": "RATE_LIMITED_CANDIDATE",
            "line": 4,
            "text": "Rate limit reached for the model",
        },
        {"label": "QUOTA_EXHAUSTED_CANDIDATE", "line": 5, "text": "โควตาของคุณหมดแล้ว"},
        {"label": "QUOTA_EXHAUSTED_CANDIDATE", "line": 6, "text": "the QUOTA is gone"},
    ]
    both = '[1302] message="stream error"\n'
    assert [label["label"] for label in launch.error_labels(both)] == [
        "PROVIDER_STREAM_ERROR",
        "RATE_LIMITED_CANDIDATE",
    ]
    assert launch.error_labels("a plain line\n") == []
    assert launch.error_labels("") == []
    long = "quota " + "x" * 300
    labels = launch.error_labels(long)
    assert len(labels) == 1
    assert labels[0]["text"] == long[:200]
    assert len(labels[0]["text"]) == 200


def test_reconcile_reports_stream_labels_and_git_status(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    stream = repo.attempt / "events.jsonl"
    stream.write_text('{"n": 1}\n{"n": 2}\n{"n": 3}\n', encoding="utf-8")
    code = (
        "import sys\n"
        "print('message=\"stream error\"', file=sys.stderr)\n"
        "raise SystemExit(1)"
    )
    assert _launch(repo, *_child(code)) == 0
    assert launch.main(repo.wait()) == 1
    capsys.readouterr()
    assert launch.main(repo.lane("reconcile", "--stream", str(stream))) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    report = json.loads(lines[0])
    assert lines[1].startswith("LANE_STATE state=EXITED exit_code=1 wrapper_pid=")
    assert report["state"] == "EXITED"
    assert report["exit_code"] == 1
    assert report["labels"] == [
        {"label": "PROVIDER_STREAM_ERROR", "line": 1, "text": 'message="stream error"'}
    ]
    assert report["stream"]["exists"] is True
    assert report["stream"]["lines"] == 3
    assert report["stream"]["size"] == stream.stat().st_size
    assert report["run_id"] == RUN_ID
    assert report["head"] == repo.head
    assert report["git_status"] == []
    assert _git(repo.worktree, "status", "--porcelain") == ""


def test_argv_digest_is_deterministic() -> None:
    argv = ["python3", "-c", "print('สวัสดี')"]
    compact = json.dumps(argv, ensure_ascii=False, separators=(",", ":"))
    expected = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    assert launch.argv_digest(argv) == expected
    assert launch.argv_digest(list(argv)) == expected
    assert launch.argv_digest([*argv, "--flag"]) != expected


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="the zone can be pinned only on POSIX")
def test_identity_observation_does_not_depend_on_the_zone() -> None:
    previous = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "Asia/Bangkok"
        time.tzset()
        bangkok = launch.observe_identity(os.getpid())
        os.environ["TZ"] = "UTC0"
        time.tzset()
        utc = launch.observe_identity(os.getpid())
    finally:
        if previous is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = previous
        time.tzset()
    assert bangkok is not None and utc is not None
    assert bangkok["created_epoch_ms"] == utc["created_epoch_ms"]


def test_wrapper_without_receipt_starts_nothing(repo: _Repo, tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    command = [
        sys.executable,
        str(SCRIPT),
        "__run",
        "--receipt",
        str(empty / RECEIPT),
        "--worktree",
        str(repo.worktree),
        "--",
        *_child("pass"),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert result.returncode == 97
    assert result.stdout == ""
    assert result.stderr == ""
    assert list(empty.iterdir()) == []
