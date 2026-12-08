"""One-shot detached lane launcher with a receipt (WO-P1-806 deliverable 2).

Usage:
  python3 scripts/lane_launch.py start     --attempt-dir DIR [--worktree DIR] -- ARGV...
  python3 scripts/lane_launch.py status    --attempt-dir DIR
  python3 scripts/lane_launch.py wait      --attempt-dir DIR [--timeout SECONDS] [--poll SECONDS]
  python3 scripts/lane_launch.py reconcile --attempt-dir DIR [--stream PATH]
  python3 scripts/lane_launch.py __run     --receipt PATH --worktree DIR -- ARGV...  (internal)

start launches exactly the command it is given, once, detached from the tool call
that started it, and returns at once. The receipt <attempt-dir>/launch-receipt.json
is the record later commands read; an existing receipt is never overwritten. The
child's output is appended to <attempt-dir>/child-stdout.log and child-stderr.log.
The script writes only inside the attempt directory and never in the work tree.

status answers RUNNING, EXITED or UNKNOWN from the receipt and the operating system.
The creation time observed for the wrapper's PID must equal the recorded one, so a
reused PID is never taken for the wrapper. That time is observed with the zone pinned
to UTC, because the package's observation depends on the zone on POSIX. wait is
bounded: a timeout is reported as recovery required and nothing is killed. reconcile
prints one JSON object, then the status line. The labels it reports are candidates for
the orchestrator and never evidence of anything.

status returns 0 when the lane exited with code 0, 1 when it exited with another code
or with a spawn error, 2 while it runs, 3 when its state is unknown and 4 when the
receipt is missing or malformed. start returns 3 when it refuses. wait returns 5 on a
timeout; wait and reconcile return the value status would return. The wrapper exits
with 97 when no receipt appears, with 98 when the child cannot be started, otherwise
with the child's return code.

This launcher never relaunches, schedules, retries, queues, claims or leases anything,
and it never kills anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SOURCE))

from a_conductor.delegated_run_artifacts import read_pointer_run_id
from a_conductor.zcode_process_truth import observe_child_process


def observe_identity(pid: int) -> dict | None:
    """Observe one process with the zone pinned, so the creation time does not depend on TZ."""
    if not hasattr(time, "tzset"):
        return observe_child_process(pid)
    previous = os.environ.get("TZ")
    os.environ["TZ"] = "UTC0"
    time.tzset()
    try:
        return observe_child_process(pid)
    finally:
        if previous is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = previous
        time.tzset()


RECEIPT_NAME = "launch-receipt.json"
STDOUT_NAME = "child-stdout.log"
STDERR_NAME = "child-stderr.log"
SCHEMA = 1
STARTING = "STARTING"
RUNNING = "RUNNING"
EXITED = "EXITED"
UNKNOWN = "UNKNOWN"
NO_RECEIPT = "NO_RECEIPT"
NO_RECEIPT_LINE = f"LANE_STATE state={NO_RECEIPT}"
REFUSED_CODE = 3
RUNNING_CODE = 2
UNKNOWN_CODE = 3
NO_RECEIPT_CODE = 4
WAIT_TIMEOUT_CODE = 5
WRAPPER_NO_RECEIPT_CODE = 97
WRAPPER_SPAWN_FAILED_CODE = 98
GIT_TIMEOUT_SECONDS = 30
RECEIPT_POLL_SECONDS = 0.05
RECEIPT_WAIT_SECONDS = 10.0
REPLACE_ATTEMPTS = 40
REPLACE_RETRY_SECONDS = 0.025
LABEL_TEXT_LIMIT = 200
GIT_REDIRECT_VARIABLES = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)


def _git_env() -> dict[str, str]:
    """Return the caller's environment without the variables that can redirect git."""
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_REDIRECT_VARIABLES
    }
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    return environment


def _git(worktree: Path, *arguments: str) -> str | None:
    """Run one read-only git command in the work tree; None when git fails."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(worktree), *arguments],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
            env=_git_env(),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.decode("utf-8", errors="replace")


def git_head(worktree: Path) -> str | None:
    """Return the commit id at HEAD of the work tree, or None when git fails."""
    output = _git(worktree, "rev-parse", "HEAD")
    if output is None:
        return None
    head = output.strip()
    return head or None


def recover_run_id(attempt_dir: Path) -> str | None:
    """Return the run id recovered from the attempt directory, or None when that fails."""
    try:
        identity = read_pointer_run_id(attempt_dir)
    except Exception:
        return None
    run_id = getattr(identity, "run_id", None)
    return run_id if isinstance(run_id, str) and run_id else None


def receipt_path(attempt_dir: Path) -> Path:
    """Return the receipt file of an attempt directory."""
    return Path(attempt_dir) / RECEIPT_NAME


def argv_digest(argv: list[str]) -> str:
    """Return the SHA-256 hex digest of the argv as compact JSON text."""
    text = json.dumps(list(argv), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def read_receipt(path: Path) -> dict:
    """Return the receipt; ValueError when it is missing or is not a JSON object."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="surrogatepass")
    except (OSError, ValueError) as error:
        raise ValueError(f"receipt is unreadable: {type(error).__name__}") from error
    try:
        receipt = json.loads(text)
    except ValueError as error:
        raise ValueError("receipt is not JSON") from error
    if not isinstance(receipt, dict):
        raise ValueError("receipt is not a JSON object")
    return receipt


def write_receipt(path: Path, receipt: dict) -> None:
    """Write the receipt whole and atomically: a temporary file, then os.replace.

    The replace is retried for a short while because Windows refuses it while
    another process has the receipt open for reading.
    """
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    payload = (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode(
        "utf-8", "surrogatepass"
    )
    with open(temporary, "wb") as handle:
        handle.write(payload)
        handle.flush()
        try:
            os.fsync(handle.fileno())
        except OSError:
            pass
    for attempt in range(REPLACE_ATTEMPTS):
        try:
            os.replace(temporary, path)
            return
        except OSError:
            if attempt == REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(REPLACE_RETRY_SECONDS)


def _now_ms() -> int:
    """Return the current time in milliseconds since the epoch."""
    return time.time_ns() // 1_000_000


def _child_argv(args: argparse.Namespace) -> list[str]:
    """Return the child's argv; the option separator is not part of it."""
    argv = [str(item) for item in args.argv]
    if argv and argv[0] == "--":
        argv.pop(0)
    return argv


def spawn_wrapper(wrapper_argv: list[str]) -> subprocess.Popen:
    """Start the wrapper detached, so that it outlives the process that called it."""
    options: dict = {}
    if sys.platform == "win32":
        options["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
    else:
        options["start_new_session"] = True
    return subprocess.Popen(
        list(wrapper_argv),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        shell=False,
        **options,
    )


def cmd_start(args: argparse.Namespace) -> int:
    """Launch the wrapper once, write the first receipt and return at once."""
    attempt_dir = Path(args.attempt_dir)
    if not attempt_dir.is_dir():
        print("LANE_REFUSED attempt directory is missing or is not a directory")
        return REFUSED_CODE
    receipt_file = receipt_path(attempt_dir)
    if receipt_file.exists():
        print("LANE_REFUSED receipt exists")
        return REFUSED_CODE
    argv = _child_argv(args)
    if not argv:
        print("LANE_REFUSED no command was given")
        return REFUSED_CODE
    worktree = Path(os.path.abspath(str(args.worktree)))
    wrapper_argv = [
        sys.executable,
        str(Path(__file__).resolve()),
        "__run",
        "--receipt",
        str(receipt_file),
        "--worktree",
        str(worktree),
        "--",
        *argv,
    ]
    receipt = {
        "schema": SCHEMA,
        "run_id": recover_run_id(attempt_dir),
        "worktree": str(worktree),
        "head": git_head(worktree),
        "argv": argv,
        "argv_digest": argv_digest(argv),
        "started_epoch_ms": _now_ms(),
        "wrapper": {"pid": 0, "created_epoch_ms": None},
        "child": None,
        "state": STARTING,
        "exit_code": None,
        "ended_epoch_ms": None,
        "spawn_error": None,
    }
    try:
        wrapper = spawn_wrapper(wrapper_argv)
    except (OSError, ValueError) as error:
        print(f"LANE_REFUSED {type(error).__name__}")
        return REFUSED_CODE
    observed = observe_identity(wrapper.pid)
    created = observed.get("created_epoch_ms") if observed else None
    receipt["wrapper"] = {"pid": wrapper.pid, "created_epoch_ms": created}
    try:
        write_receipt(receipt_file, receipt)
    except (OSError, ValueError) as error:
        print(f"LANE_REFUSED {type(error).__name__}")
        return REFUSED_CODE
    print(f"LANE_START wrapper_pid={wrapper.pid} receipt={receipt_file}")
    return 0


def _await_receipt(receipt_file: Path) -> dict | None:
    """Return the receipt once it exists and parses; None after the time limit."""
    deadline = time.monotonic() + RECEIPT_WAIT_SECONDS
    while True:
        try:
            return read_receipt(receipt_file)
        except ValueError:
            pass
        if time.monotonic() >= deadline:
            return None
        time.sleep(RECEIPT_POLL_SECONDS)


def _record_spawn_error(receipt: dict, receipt_file: Path, error: Exception) -> int:
    """Record that the child could not be started; the wrapper exits with 98."""
    receipt["state"] = EXITED
    receipt["exit_code"] = None
    receipt["spawn_error"] = type(error).__name__
    receipt["ended_epoch_ms"] = _now_ms()
    write_receipt(receipt_file, receipt)
    return WRAPPER_SPAWN_FAILED_CODE


def cmd_run(args: argparse.Namespace) -> int:
    """The wrapper: wait for the receipt, start the child once, record its exit."""
    receipt_file = Path(args.receipt)
    receipt = _await_receipt(receipt_file)
    if receipt is None:
        return WRAPPER_NO_RECEIPT_CODE
    argv = _child_argv(args)
    try:
        stdout_log = open(receipt_file.parent / STDOUT_NAME, "ab")
        stderr_log = open(receipt_file.parent / STDERR_NAME, "ab")
    except OSError as error:
        return _record_spawn_error(receipt, receipt_file, error)
    try:
        try:
            child = subprocess.Popen(
                argv,
                cwd=str(args.worktree),
                stdin=subprocess.DEVNULL,
                stdout=stdout_log,
                stderr=stderr_log,
            )
        except Exception as error:
            return _record_spawn_error(receipt, receipt_file, error)
        observed = observe_identity(child.pid)
        created = observed.get("created_epoch_ms") if observed else None
        receipt["child"] = {"pid": child.pid, "created_epoch_ms": created}
        receipt["state"] = RUNNING
        write_receipt(receipt_file, receipt)
        return_code = child.wait()
    finally:
        stdout_log.close()
        stderr_log.close()
    receipt["state"] = EXITED
    receipt["exit_code"] = return_code
    receipt["ended_epoch_ms"] = _now_ms()
    write_receipt(receipt_file, receipt)
    return return_code & 0xFF


LABEL_STREAM_ERROR = "PROVIDER_STREAM_ERROR"
LABEL_RATE_LIMITED = "RATE_LIMITED_CANDIDATE"
LABEL_QUOTA = "QUOTA_EXHAUSTED_CANDIDATE"


def error_labels(text: str) -> list[dict]:
    """Return one label per error pattern per line; every label is only a candidate."""
    labels: list[dict] = []
    for number, line in enumerate(text.splitlines(), start=1):
        found: list[str] = []
        if 'message="stream error"' in line:
            found.append(LABEL_STREAM_ERROR)
        if "[1302]" in line or "Rate limit reached" in line:
            found.append(LABEL_RATE_LIMITED)
        if "โควตา" in line or "quota" in line.lower():
            found.append(LABEL_QUOTA)
        for name in found:
            labels.append(
                {"label": name, "line": number, "text": line[:LABEL_TEXT_LIMIT]}
            )
    return labels


def _int_or_none(value: object) -> int | None:
    """Return the value when it is an integer, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _show(value: int | None) -> str:
    """Return a number for the status line, or a dash when there is none."""
    return "-" if value is None else str(value)


def lane_state(receipt: dict) -> tuple[str, int | None]:
    """Return the lane's state and its exit code, from the receipt and the system."""
    exit_code = _int_or_none(receipt.get("exit_code"))
    if exit_code is not None or receipt.get("spawn_error") is not None:
        return EXITED, exit_code
    wrapper = receipt.get("wrapper")
    wrapper = wrapper if isinstance(wrapper, dict) else {}
    observed = observe_identity(wrapper.get("pid"))
    created = observed.get("created_epoch_ms") if observed else None
    if observed is None or created != wrapper.get("created_epoch_ms"):
        return UNKNOWN, None
    return RUNNING, None


def format_state(receipt: dict, state: str) -> str:
    """Return the one-line state report of a receipt."""
    wrapper = receipt.get("wrapper")
    wrapper = wrapper if isinstance(wrapper, dict) else {}
    child = receipt.get("child")
    child = child if isinstance(child, dict) else {}
    return (
        f"LANE_STATE state={state}"
        f" exit_code={_show(_int_or_none(receipt.get('exit_code')))}"
        f" wrapper_pid={_show(_int_or_none(wrapper.get('pid')))}"
        f" child_pid={_show(_int_or_none(child.get('pid')))}"
    )


def _return_code(receipt: dict, state: str, exit_code: int | None) -> int:
    """Return the exit status that a state and an exit code call for."""
    if state == EXITED:
        if exit_code == 0 and receipt.get("spawn_error") is None:
            return 0
        return 1
    if state == RUNNING:
        return RUNNING_CODE
    return UNKNOWN_CODE


def _status_line(receipt: dict) -> tuple[str, int]:
    """Return the status line of a receipt and the exit status it calls for."""
    state, exit_code = lane_state(receipt)
    return format_state(receipt, state), _return_code(receipt, state, exit_code)


def _polled_status(attempt_dir: Path) -> tuple[str, int]:
    """Return the status line and exit status; a missing receipt is reported as such."""
    try:
        receipt = read_receipt(receipt_path(attempt_dir))
    except ValueError:
        return NO_RECEIPT_LINE, NO_RECEIPT_CODE
    return _status_line(receipt)


def cmd_status(args: argparse.Namespace) -> int:
    """Print the state of the lane, or that there is no receipt."""
    line, code = _polled_status(args.attempt_dir)
    print(line)
    return code


def _seconds_text(value: float) -> str:
    """Return a number of seconds as it was given: 1, not 1.0."""
    number = float(value)
    return str(int(number)) if number.is_integer() else str(number)


def cmd_wait(args: argparse.Namespace) -> int:
    """Poll the status until the lane is EXITED or UNKNOWN, or the timeout passes."""
    deadline = time.monotonic() + args.timeout
    poll = max(float(args.poll), RECEIPT_POLL_SECONDS)
    while True:
        line, code = _polled_status(args.attempt_dir)
        if code != RUNNING_CODE:
            print(line)
            return code
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print(line)
            print(f"LANE_WAIT timeout={_seconds_text(args.timeout)} RECOVERY_REQUIRED")
            return WAIT_TIMEOUT_CODE
        time.sleep(min(poll, remaining))


def _stream_report(path: Path | None) -> dict | None:
    """Return the size, the line count and the modification time of the stream."""
    if path is None:
        return None
    report: dict = {
        "path": str(path),
        "exists": False,
        "size": None,
        "lines": None,
        "last_modified_epoch_ms": None,
    }
    try:
        data = Path(path).read_bytes()
        report["last_modified_epoch_ms"] = os.stat(path).st_mtime_ns // 1_000_000
    except OSError:
        return report
    report.update(exists=True, size=len(data), lines=len(data.splitlines()))
    return report


def _stderr_labels(attempt_dir: Path) -> list[dict]:
    """Return the labels of the child's stderr log; none when there is no log."""
    log = Path(attempt_dir) / STDERR_NAME
    try:
        data = log.read_bytes()
    except OSError:
        return []
    return error_labels(data.decode("utf-8", errors="replace"))


def _git_status_lines(worktree: Path) -> list[str]:
    """Return the lines of git status --porcelain, or none when git fails."""
    output = _git(worktree, "status", "--porcelain")
    if output is None:
        return []
    return [line for line in output.splitlines() if line]


def cmd_reconcile(args: argparse.Namespace) -> int:
    """Print the lane's summary as one JSON object, then the status line.

    The state in the object is the state that status derives, so the object and
    the line that follows it always agree.
    """
    try:
        receipt = read_receipt(receipt_path(args.attempt_dir))
    except ValueError:
        print(NO_RECEIPT_LINE)
        return NO_RECEIPT_CODE
    state, exit_code = lane_state(receipt)
    line = format_state(receipt, state)
    code = _return_code(receipt, state, exit_code)
    wrapper = receipt.get("wrapper")
    wrapper = wrapper if isinstance(wrapper, dict) else {}
    child = receipt.get("child")
    child = child if isinstance(child, dict) else {}
    started = _int_or_none(receipt.get("started_epoch_ms"))
    ended = _int_or_none(receipt.get("ended_epoch_ms"))
    duration = ended - started if started is not None and ended is not None else None
    worktree = receipt.get("worktree")
    git_status: list[str] = []
    if isinstance(worktree, str) and worktree:
        git_status = _git_status_lines(Path(worktree))
    report = {
        "state": state,
        "exit_code": exit_code,
        "spawn_error": receipt.get("spawn_error"),
        "wrapper_pid": _int_or_none(wrapper.get("pid")),
        "child_pid": _int_or_none(child.get("pid")),
        "started_epoch_ms": started,
        "ended_epoch_ms": ended,
        "duration_ms": duration,
        "run_id": receipt.get("run_id"),
        "head": receipt.get("head"),
        "argv_digest": receipt.get("argv_digest"),
        "stream": _stream_report(args.stream),
        "labels": _stderr_labels(args.attempt_dir),
        "git_status": git_status,
    }
    print(json.dumps(report))
    print(line)
    return code


def build_parser() -> argparse.ArgumentParser:
    """Return the command line parser of the launcher."""
    parser = argparse.ArgumentParser(
        prog="lane_launch.py",
        description="One-shot detached lane launcher with a receipt.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    start = commands.add_parser("start", help="launch the child once and return")
    start.add_argument("--attempt-dir", type=Path, required=True)
    start.add_argument("--worktree", type=Path, default=Path.cwd())
    start.add_argument("argv", nargs=argparse.REMAINDER)
    start.set_defaults(run=cmd_start)

    status = commands.add_parser("status", help="print the state of the lane")
    status.add_argument("--attempt-dir", type=Path, required=True)
    status.set_defaults(run=cmd_status)

    wait = commands.add_parser("wait", help="wait, bounded, until the lane exited")
    wait.add_argument("--attempt-dir", type=Path, required=True)
    wait.add_argument("--timeout", type=float, default=3600.0)
    wait.add_argument("--poll", type=float, default=2.0)
    wait.set_defaults(run=cmd_wait)

    reconcile = commands.add_parser("reconcile", help="print the summary and the state")
    reconcile.add_argument("--attempt-dir", type=Path, required=True)
    reconcile.add_argument("--stream", type=Path, default=None)
    reconcile.set_defaults(run=cmd_reconcile)

    run = commands.add_parser("__run", help="the wrapper; not for callers")
    run.add_argument("--receipt", type=Path, required=True)
    run.add_argument("--worktree", type=Path, required=True)
    run.add_argument("argv", nargs=argparse.REMAINDER)
    run.set_defaults(run=cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one command of the launcher and return its exit status."""
    arguments = build_parser().parse_args(argv)
    return int(arguments.run(arguments))


if __name__ == "__main__":
    sys.exit(main())
