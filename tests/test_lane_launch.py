"""Tests for scripts/lane_launch.py (WO-P1-806 deliverable 2)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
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
TOKEN = "f" * 32
GIT_REDIRECT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def _git_env() -> dict[str, str]:
    """Return the environment of the fixture's git calls, without redirections."""
    return {name: value for name, value in os.environ.items() if name not in GIT_REDIRECT}


def _git(worktree: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(worktree), *arguments],
        check=True,
        capture_output=True,
        text=True,
        env=_git_env(),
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
    processes: list[dict] = field(default_factory=list)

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
    if observed.get("created_epoch_ms") != entry.get("created_epoch_ms"):
        return False
    return observed.get("executable") == entry.get("executable")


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


def _await_state(repo: _Repo, state: str) -> dict:
    """Return the receipt once it has the given state; fail after 10 seconds."""
    deadline = time.monotonic() + 10.0
    while True:
        try:
            receipt = launch.read_receipt(repo.receipt)
        except ValueError:
            receipt = None
        if receipt is not None and receipt.get("state") == state:
            return receipt
        if time.monotonic() >= deadline:
            pytest.fail(f"the receipt never reached the state {state}")
        time.sleep(0.02)


def _gone(pid: int) -> bool:
    """Tell whether the wrapper has ended, collecting it when it is a child of this process."""
    if sys.platform != "win32":
        try:
            ended, _ = os.waitpid(pid, os.WNOHANG)
        except OSError:
            ended = 0
        if ended == pid:
            return True
    return launch.observe_identity(pid) is None


def _stop_processes(entries: list[dict]) -> None:
    """End processes a test registered by identity, when their receipt is gone."""
    if sys.platform == "win32":
        for entry in reversed(entries):
            if _is_recorded(entry):
                subprocess.run(
                    ["taskkill", "/PID", str(entry["pid"]), "/T", "/F"],
                    check=False,
                    capture_output=True,
                )
        return
    for entry in entries:
        if _is_recorded(entry):
            os.kill(entry["pid"], signal.SIGTERM)
        _reap(int(entry["pid"]))


@pytest.fixture
def repo(tmp_path: Path) -> Iterator[_Repo]:
    made = _make_repo(tmp_path)
    yield made
    for receipt in made.receipts:
        _stop(receipt)
    _stop_processes(made.processes)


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
    line = (
        f"LANE_START wrapper_pid={receipt['wrapper']['pid']} wrapper_observed=1"
        f' receipt="{repo.receipt}"'
    )
    assert out.strip() == line
    assert re.fullmatch(r"[0-9a-f]{32}", receipt["token"])
    assert isinstance(receipt["wrapper"]["executable"], str)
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


def _refuse_spawn(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make any attempt to start the wrapper fail the test."""

    def refuse(wrapper_argv: list[str]) -> subprocess.Popen:
        raise AssertionError("spawn_wrapper must not be called")

    monkeypatch.setattr(launch, "spawn_wrapper", refuse)


def test_start_refuses_a_missing_attempt_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _refuse_spawn(monkeypatch)
    missing = tmp_path / "missing"
    code = launch.main(["start", "--attempt-dir", str(missing), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip() == "LANE_REFUSED attempt directory is missing or is not a directory"
    assert list(tmp_path.iterdir()) == []


def test_start_refuses_a_missing_work_tree(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _refuse_spawn(monkeypatch)
    attempt = tmp_path / "attempt"
    attempt.mkdir()
    missing = tmp_path / "missing-worktree"
    command = ["start", "--attempt-dir", str(attempt), "--worktree", str(missing)]
    code = launch.main([*command, "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip() == "LANE_REFUSED work tree is missing or is not a directory"
    assert list(attempt.iterdir()) == []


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


def _hand_receipt(
    attempt: Path,
    pid: int,
    created_epoch_ms: int | None,
    state: str = "RUNNING",
    worktree: Path | None = None,
    exit_code: int | None = None,
    token: str | None = None,
) -> None:
    """Write a receipt by hand whose wrapper has the given PID; running, by default."""
    attempt.mkdir(parents=True)
    receipt = {
        "schema": 1,
        "run_id": None,
        "worktree": str(attempt if worktree is None else worktree),
        "head": None,
        "argv": [],
        "argv_digest": "",
        "started_epoch_ms": 0,
        "token": token,
        "wrapper": {"pid": pid, "created_epoch_ms": created_epoch_ms, "executable": None},
        "child": None,
        "state": state,
        "exit_code": exit_code,
        "ended_epoch_ms": 0 if exit_code is not None else None,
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
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 3
    assert capsys.readouterr().out.strip() == "LANE_STATE state=UNKNOWN"
    (repo.attempt / RECEIPT).write_text("not json", encoding="utf-8")
    assert launch.main(repo.lane("status")) == 3
    assert capsys.readouterr().out.strip() == "LANE_STATE state=UNKNOWN"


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
    key = "Quota exceeded for the key"
    assert launch.error_labels(key + "\n") == [
        {"label": "QUOTA_EXHAUSTED_CANDIDATE", "line": 1, "text": key}
    ]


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
        "--token",
        "0" * 32,
        "--",
        *_child("pass"),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert result.returncode == 97
    assert result.stdout == ""
    assert result.stderr == ""
    assert list(empty.iterdir()) == []


def test_spawn_error_is_recorded(
    repo: _Repo, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "no-such-command"
    assert _launch(repo, str(missing)) == 0
    capsys.readouterr()
    assert launch.main(repo.wait()) == 1
    receipt = launch.read_receipt(repo.receipt)
    assert receipt["spawn_error"] is not None
    assert receipt["exit_code"] is None
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 1
    assert "state=EXITED exit_code=-" in capsys.readouterr().out


def test_start_runs_as_a_real_process(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    command = [sys.executable, str(SCRIPT), *repo.start(), "--", *_sleep(3)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    repo.receipts.append(repo.receipt)
    assert result.returncode == 0
    assert result.stdout.startswith("LANE_START wrapper_pid=")
    capsys.readouterr()
    assert launch.main(repo.lane("status")) == 2
    running = "LANE_STATE state=RUNNING exit_code=- wrapper_pid="
    assert capsys.readouterr().out.startswith(running)


def _restore_zone(previous: str | None) -> None:
    """Put the zone back as it was before a test changed it."""
    if previous is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = previous
    time.tzset()


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="the zone can be pinned only on POSIX")
def test_observe_identity_pins_the_zone(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str | None] = []

    def observe(pid: int) -> dict:
        """Record the zone at the moment of the call and return one fixed observation."""
        seen.append(os.environ.get("TZ"))
        return {"pid": pid, "created_epoch_ms": 1, "executable": "x", "parent_pid": 0}

    monkeypatch.setattr(launch, "observe_child_process", observe)
    previous = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "Asia/Bangkok"
        time.tzset()
        answer = launch.observe_identity(1)
        after = os.environ.get("TZ")
    finally:
        _restore_zone(previous)
    assert answer == {"pid": 1, "created_epoch_ms": 1, "executable": "x", "parent_pid": 0}
    assert seen == ["UTC0"]
    assert after == "Asia/Bangkok"


def test_wrapper_ignores_a_receipt_that_does_not_name_it(repo: _Repo, tmp_path: Path) -> None:
    attempt = tmp_path / "foreign"
    _hand_receipt(attempt, os.getpid(), None, state="STARTING", token=TOKEN)
    command = [
        sys.executable,
        str(SCRIPT),
        "__run",
        "--receipt",
        str(attempt / RECEIPT),
        "--worktree",
        str(repo.worktree),
        "--token",
        TOKEN,
        "--",
        *_sleep(1),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert result.returncode == 97
    assert result.stdout == ""
    assert result.stderr == ""
    names = sorted(path.name for path in attempt.iterdir())
    assert names == [RECEIPT]


def test_lane_state_rereads_the_receipt_before_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = subprocess.Popen(_child("pass"))
    pid = process.pid
    process.wait()
    del process
    attempt = tmp_path / "lane"
    _hand_receipt(attempt, pid, None)
    path = attempt / RECEIPT
    first = launch.read_receipt(path)
    second = {**first, "state": "EXITED", "exit_code": 5}
    asked: list[Path] = []

    def reread(receipt_file: Path) -> dict:
        """Answer with the copy the wrapper has written in the meantime."""
        asked.append(receipt_file)
        return second

    monkeypatch.setattr(launch, "read_receipt", reread)
    assert launch.lane_state(first, path) == ("EXITED", 5)
    assert asked == [path]


def test_wait_rejects_an_unbounded_timeout(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    for option in ("--timeout", "--poll"):
        for value in ("inf", "nan", "0", "-1"):
            with pytest.raises(SystemExit) as raised:
                launch.main(repo.lane("wait", option, value))
            assert raised.value.code == 2
    capsys.readouterr()
    assert not repo.receipt.exists()


def test_reconcile_reports_null_git_status_when_git_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    empty = tmp_path / "not-a-repository"
    empty.mkdir()
    attempt = tmp_path / "attempt"
    _hand_receipt(
        attempt, os.getpid(), None, state="EXITED", worktree=empty, exit_code=0
    )
    capsys.readouterr()
    assert launch.main(["reconcile", "--attempt-dir", str(attempt)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["git_status"] is None
    assert lines[1].startswith("LANE_STATE state=EXITED exit_code=0 ")


def test_second_start_cannot_claim_a_claimed_directory(
    repo: _Repo, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _refuse_spawn(monkeypatch)
    placeholder = json.dumps({"schema": 1, "state": "STARTING", "wrapper": None})
    repo.receipt.write_text(placeholder, encoding="utf-8")
    code = launch.main([*repo.start(), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip() == "LANE_REFUSED receipt exists"
    assert repo.receipt.read_text(encoding="utf-8") == placeholder


def test_start_removes_the_receipt_when_its_write_fails_after_the_spawn(
    repo: _Repo, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(path: Path, receipt: dict) -> None:
        raise OSError("the receipt cannot be written")

    def spawn(wrapper_argv: list[str]) -> SimpleNamespace:
        return SimpleNamespace(pid=os.getpid())

    monkeypatch.setattr(launch, "write_receipt", fail)
    monkeypatch.setattr(launch, "spawn_wrapper", spawn)
    code = launch.main([*repo.start(), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    expected = f"LANE_REFUSED receipt not written; wrapper {os.getpid()} exits on its own"
    assert out.strip() == expected
    assert not repo.receipt.exists()
    assert [path.name for path in repo.attempt.iterdir()] == ["pointer.md"]


def test_wrapper_stops_writing_when_the_receipt_no_longer_names_it(
    repo: _Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _launch(repo, *_sleep(3)) == 0
    capsys.readouterr()
    receipt = _await_state(repo, "RUNNING")
    wrapper = dict(receipt["wrapper"])
    child = dict(receipt["child"])
    repo.processes.append(child)
    repo.processes.append(wrapper)
    repo.receipt.unlink()
    deadline = time.monotonic() + 15.0
    while not _gone(wrapper["pid"]) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert _gone(wrapper["pid"])
    assert not repo.receipt.exists()
    assert (repo.attempt / "child-stdout.log").exists()
    assert (repo.attempt / "child-stderr.log").exists()


def test_null_creation_time_never_answers_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """None against none must not read as a match: the observation reports null too."""

    def observe(pid: int) -> dict:
        return {"pid": pid, "created_epoch_ms": None, "executable": "x", "parent_pid": 0}

    monkeypatch.setattr(launch, "observe_identity", observe)
    attempt = tmp_path / "null-created"
    _hand_receipt(attempt, os.getpid(), None)
    path = attempt / RECEIPT
    receipt = launch.read_receipt(path)
    assert launch.lane_state(receipt, None) == ("UNKNOWN", None)
    assert launch.lane_state(receipt, path) == ("UNKNOWN", None)


def test_still_owns_needs_pid_and_token(tmp_path: Path) -> None:
    token = "a" * 32
    attempt = tmp_path / "owned"
    _hand_receipt(attempt, os.getpid(), None, token=token)
    path = attempt / RECEIPT
    assert launch.still_owns(path, token) is True
    assert launch.still_owns(path, "b" * 32) is False
    other = {**launch.read_receipt(path), "wrapper": {"pid": os.getppid()}}
    path.write_text(json.dumps(other), encoding="utf-8")
    assert launch.still_owns(path, token) is False
    missing = tmp_path / "missing" / RECEIPT
    assert launch.still_owns(missing, token) is False


def test_wrapper_exits_when_its_placeholder_is_removed(repo: _Repo, tmp_path: Path) -> None:
    """The wrapper's half of a failed start: no receipt names it, so nothing starts."""
    attempt = tmp_path / "removed-placeholder"
    attempt.mkdir()
    path = attempt / RECEIPT
    placeholder = {
        "schema": 1,
        "run_id": None,
        "worktree": str(repo.worktree),
        "head": None,
        "argv": [],
        "argv_digest": "",
        "started_epoch_ms": 0,
        "token": TOKEN,
        "wrapper": None,
        "child": None,
        "state": "STARTING",
        "exit_code": None,
        "ended_epoch_ms": None,
        "spawn_error": None,
    }
    path.write_text(json.dumps(placeholder), encoding="utf-8")
    command = [
        sys.executable,
        str(SCRIPT),
        "__run",
        "--receipt",
        str(path),
        "--worktree",
        str(repo.worktree),
        "--token",
        TOKEN,
        "--",
        *_sleep(1),
    ]
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    time.sleep(1.0)
    path.unlink()
    out, err = process.communicate(timeout=60)
    assert process.returncode == 97
    assert out == ""
    assert err == ""
    assert [entry.name for entry in attempt.iterdir()] == []


def test_unreadable_receipt_is_asked_again_before_the_wrapper_gives_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One unreadable moment is not a lost receipt; a receipt that stays unreadable skips writes."""
    token = "a" * 32
    attempt = tmp_path / "unreadable"
    _hand_receipt(attempt, os.getpid(), None, token=token)
    path = attempt / RECEIPT
    good = launch.read_receipt(path)
    answers: list = [ValueError("mid-replace"), ValueError("mid-replace"), good]

    def flaky(target: Path) -> dict:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(launch, "read_receipt", flaky)
    assert launch.ownership(path, token) == launch.UNREADABLE
    assert launch.ownership(path, token) == launch.UNREADABLE
    assert launch.ownership(path, token) == launch.OWNED

    def always(target: Path) -> dict:
        raise ValueError("mid-replace")

    monkeypatch.setattr(launch, "read_receipt", always)
    monkeypatch.setattr(launch, "WRITE_RETRY_FOR_SECONDS", 0.3)
    begun = time.monotonic()
    assert launch._write_as_owner(path, good, token, True) == launch.UNREADABLE
    assert time.monotonic() - begun >= 0.3
    assert launch._write_as_owner(path, good, token, False) == launch.UNREADABLE


def test_wrapper_never_writes_again_once_the_receipt_names_another(
    tmp_path: Path,
) -> None:
    """The latch: once the receipt names another wrapper, no later write happens."""
    token = "a" * 32
    attempt = tmp_path / "latched"
    _hand_receipt(attempt, os.getpid(), None, token=token, state="STARTING")
    path = attempt / RECEIPT
    other = {**launch.read_receipt(path), "token": "b" * 32}

    def replace_once_running() -> None:
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            try:
                current = launch.read_receipt(path)
            except ValueError:
                current = None
            if current is not None and current.get("state") == "RUNNING":
                path.write_text(json.dumps(other), encoding="utf-8")
                return
            time.sleep(0.02)

    worker = threading.Thread(target=replace_once_running)
    worker.start()
    arguments = [
        "__run",
        "--receipt",
        str(path),
        "--worktree",
        str(tmp_path),
        "--token",
        token,
        "--",
        *_sleep(2),
    ]
    args = launch.build_parser().parse_args(arguments)
    try:
        code = launch.cmd_run(args)
    finally:
        worker.join()
    assert code == 0
    assert launch.read_receipt(path)["token"] == "b" * 32


def test_an_unreadable_write_is_not_the_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One unreadable answer skips one write; the final record is still written."""
    token = "a" * 32
    attempt = tmp_path / "not-final"
    _hand_receipt(attempt, os.getpid(), 1, state="STARTING", token=token)
    seen: list[tuple[bool, str]] = []
    outcomes = [launch.UNREADABLE, launch.OWNED]

    def fake(receipt_file: Path, receipt: dict, token_: str, retried: bool) -> str:
        outcome = outcomes.pop(0)
        seen.append((retried, outcome))
        if outcome == launch.OWNED:
            launch.write_receipt(receipt_file, receipt)
        return outcome

    monkeypatch.setattr(launch, "_write_as_owner", fake)
    command = [
        "__run",
        "--receipt",
        str(attempt / RECEIPT),
        "--worktree",
        str(attempt),
        "--token",
        token,
        "--",
        *_child("pass"),
    ]
    assert launch.main(command) == 0
    assert seen == [(False, launch.UNREADABLE), (True, launch.OWNED)]
    assert launch.read_receipt(attempt / RECEIPT)["exit_code"] == 0


def test_ownership_and_removal_survive_an_erroring_file_system(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A presence that cannot be established is not a missing receipt, and not a removal."""

    def refuse(self: Path) -> bool:
        raise OSError("the file system does not answer")

    def never_remove(target: Path) -> None:
        raise PermissionError("open elsewhere")

    token = "a" * 32
    attempt = tmp_path / "erroring"
    _hand_receipt(attempt, os.getpid(), None, token=token)
    path = attempt / RECEIPT
    with monkeypatch.context() as patched:
        patched.setattr(Path, "exists", refuse)
        assert launch.ownership(path, token) == launch.UNREADABLE
        patched.setattr(launch.os, "remove", never_remove)
        monkeypatch.setattr(launch, "WRITE_RETRY_FOR_SECONDS", 0.3)
        assert launch._remove_with_retry(path) is False
    assert path.exists()


def test_start_retries_the_removal_of_a_claimed_receipt(
    repo: _Repo, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A refused removal is tried again; one that keeps failing is reported, not hidden."""
    real_remove = os.remove

    def fail(path: Path, receipt: dict) -> None:
        raise OSError("the receipt cannot be written")

    def spawn(wrapper_argv: list[str]) -> SimpleNamespace:
        return SimpleNamespace(pid=os.getpid())

    refusals = [PermissionError("open elsewhere")]

    def flaky_remove(target: Path) -> None:
        if refusals:
            raise refusals.pop(0)
        real_remove(target)

    def always_refuse(target: Path) -> None:
        raise PermissionError("open elsewhere")

    monkeypatch.setattr(launch, "write_receipt", fail)
    monkeypatch.setattr(launch, "spawn_wrapper", spawn)
    monkeypatch.setattr(launch.os, "remove", flaky_remove)
    code = launch.main([*repo.start(), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    expected = f"LANE_REFUSED receipt not written; wrapper {os.getpid()} exits on its own"
    assert out.strip() == expected
    assert not repo.receipt.exists()

    monkeypatch.setattr(launch.os, "remove", always_refuse)
    monkeypatch.setattr(launch, "WRITE_RETRY_FOR_SECONDS", 0.3)
    code = launch.main([*repo.start(), "--", *_child("pass")])
    out = capsys.readouterr().out
    assert code == 3
    assert out.strip() == "LANE_REFUSED receipt not written and not removed; remove it by hand"
    assert repo.receipt.exists()
