"""One-shot detached lane launcher with a receipt (WO-P1-806 deliverable 2).

Usage:
  python3 scripts/lane_launch.py start     --attempt-dir DIR [--worktree DIR] -- ARGV...
  python3 scripts/lane_launch.py status    --attempt-dir DIR
  python3 scripts/lane_launch.py wait      --attempt-dir DIR [--timeout SECONDS] [--poll SECONDS]
  python3 scripts/lane_launch.py reconcile --attempt-dir DIR [--stream PATH]
  python3 scripts/lane_launch.py __run     --receipt PATH --worktree DIR --token TOKEN -- ARGV...

The last command is the wrapper; callers do not run it themselves.

start launches exactly the command it is given, once, detached from the tool call
that started it, and returns at once. It claims the receipt path
<attempt-dir>/launch-receipt.json before any process exists (a file, not a lane
claim), so a second start on the same attempt directory is refused. The wrapper
acts only on a receipt that names it: its own PID and the token that start made.
Before every write it checks that the receipt on disk still names it. A receipt
that cannot be read at that moment is asked again for as long as a write is
retried; one that is missing, names another wrapper or carries another token is
lost at once. Once the receipt is lost, the wrapper writes the receipt no more
for the rest of its life (the child's output keeps appending to the two logs): it
still waits for its child and exits with the child's return code. The receipt is
the record later commands read. The child's output is appended to
<attempt-dir>/child-stdout.log and child-stderr.log. The script writes only
inside the attempt directory and never in the work tree.

The state field of the receipt is descriptive. The state answers come from the
exit code and the spawn error in the receipt and from what the operating system
reports about the wrapper. The creation time observed for the wrapper's PID must
equal the recorded one, so a reused PID is never taken for the wrapper; a
recorded time of null answers UNKNOWN. That time is observed with the zone
pinned to UTC, because the package's observation depends on the zone on POSIX.

status answers RUNNING, EXITED or UNKNOWN. wait is bounded: a timeout is reported
as recovery required and nothing is killed. reconcile prints one JSON object,
then the status line. The labels it reports are candidates for the orchestrator
and never evidence of anything: all three are candidates, and only
PROVIDER_STREAM_ERROR is named without the ending.

status returns 0 when the lane exited with code 0, 1 when it exited with another
code or with a spawn error, 2 while it runs, 3 when its state is unknown or the
receipt exists but cannot be read, and 4 when there is no receipt. start returns
3 when it refuses. wait returns 5 on a timeout; wait and reconcile return the
value status would return. The wrapper exits with 97 when no receipt names it,
with 98 when the child cannot be started, otherwise with the child's return code.

Three limits are recorded here. On Windows the wrapper is not detached from a job
object that ends with its host, so a host that ends the job of each command takes
the wrapper with it. Between the ownership check and the replace of one write
there is a window of milliseconds that no lock closes. The token travels on the
wrapper's command line and is stored in the receipt in clear text, under runs/,
like the command's arguments.

This launcher never relaunches, schedules, retries, queues, claims a lane or
leases anything, and it never signals the wrapper or the child.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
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
RECEIPT_READ_RETRY_SECONDS = 0.05
REPLACE_ATTEMPTS = 40
REPLACE_RETRY_SECONDS = 0.025
WRITE_RETRY_SECONDS = 0.1
WRITE_RETRY_FOR_SECONDS = 5.0
STREAM_CHUNK_BYTES = 1 << 20
TOKEN_BYTES = 16
LABEL_TEXT_LIMIT = 200
UNKNOWN_LINE = f"LANE_STATE state={UNKNOWN}"
QUOTA_WORD = re.compile(r"\bquota\b", re.IGNORECASE)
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


def _read_receipt_once(path: Path) -> dict:
    """Read and parse the receipt once; ValueError when that is not possible."""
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


def read_receipt(path: Path) -> dict:
    """Return the receipt; ValueError when it is missing or is not a JSON object.

    A file that exists but cannot be read or parsed at that moment is read once
    more after a short pause, because it may be in the middle of being replaced.
    """
    path = Path(path)
    try:
        return _read_receipt_once(path)
    except ValueError:
        if not path.exists():
            raise
    time.sleep(RECEIPT_READ_RETRY_SECONDS)
    return _read_receipt_once(path)


def _receipt_bytes(receipt: dict) -> bytes:
    """Return the receipt as the bytes that are written to disk."""
    text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8", "surrogatepass")


def _fsync_directory(directory: Path) -> None:
    """Flush the directory entry of the receipt on POSIX; every error is ignored."""
    if os.name != "posix":
        return
    try:
        descriptor = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _fill_temporary(descriptor: int, receipt: dict) -> None:
    """Write and flush the receipt into the open temporary file."""
    try:
        handle = os.fdopen(descriptor, "wb")
    except BaseException:
        os.close(descriptor)
        raise
    with handle:
        handle.write(_receipt_bytes(receipt))
        handle.flush()
        try:
            os.fsync(handle.fileno())
        except OSError:
            pass


def _replace_with_retry(temporary: Path, path: Path) -> None:
    """Move the temporary file onto the receipt, retrying while Windows refuses."""
    for attempt in range(REPLACE_ATTEMPTS):
        try:
            os.replace(temporary, path)
        except OSError:
            if attempt == REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(REPLACE_RETRY_SECONDS)
        else:
            _fsync_directory(path.parent)
            return


def write_receipt(path: Path, receipt: dict) -> None:
    """Write the receipt whole and atomically: a temporary file, then os.replace.

    Every write uses a temporary file of its own, so two writers never share
    one. The replace is retried for a short while because Windows refuses it
    while another process has the receipt open for reading. A write that is
    interrupted can leave a temporary file launch-receipt.json.<random>.tmp
    beside the receipt; nothing reads it.
    """
    path = Path(path)
    descriptor, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        _fill_temporary(descriptor, receipt)
        _replace_with_retry(temporary, path)
    except BaseException:
        _remove_quietly(temporary)
        raise


def _now_ms() -> int:
    """Return the current time in milliseconds since the epoch."""
    return time.time_ns() // 1_000_000


def _remove_quietly(path: Path) -> None:
    """Remove a file, ignoring every error."""
    try:
        os.remove(path)
    except OSError:
        pass


def _remove_with_retry(path: Path) -> bool:
    """Remove a file, retrying for as long as a write is retried.

    The answer is False when the file is still there or when that cannot be seen.
    """
    deadline = time.monotonic() + WRITE_RETRY_FOR_SECONDS
    while True:
        try:
            os.remove(path)
        except FileNotFoundError:
            return True
        except OSError:
            pass
        try:
            present = Path(path).exists()
        except OSError:
            present = True
        if not present:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(WRITE_RETRY_SECONDS)


def _claim_receipt(path: Path, receipt: dict) -> None:
    """Create the receipt exclusively and write the placeholder into it at once.

    FileExistsError means that a receipt is already there. When the file cannot
    be created or written, nothing is left behind and the error is raised.
    """
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags, 0o644)
    try:
        handle = os.fdopen(descriptor, "wb")
        with handle:
            handle.write(_receipt_bytes(receipt))
    except BaseException:
        _remove_quietly(path)
        raise


def _identity_fields(pid: int) -> dict:
    """Return the recorded identity of a process; nulls when it cannot be seen."""
    try:
        observed = observe_identity(pid)
    except Exception:
        observed = None
    created = observed.get("created_epoch_ms") if observed else None
    executable = observed.get("executable") if observed else None
    if isinstance(created, bool) or not isinstance(created, int):
        created = None
    if not isinstance(executable, str) or not executable:
        executable = None
    return {"pid": pid, "created_epoch_ms": created, "executable": executable}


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
    """Claim the attempt directory, launch the wrapper once and return at once."""
    attempt_dir = Path(args.attempt_dir).resolve()
    if not attempt_dir.is_dir():
        print("LANE_REFUSED attempt directory is missing or is not a directory")
        return REFUSED_CODE
    worktree = Path(args.worktree).resolve()
    if not worktree.is_dir():
        print("LANE_REFUSED work tree is missing or is not a directory")
        return REFUSED_CODE
    argv = _child_argv(args)
    if not argv:
        print("LANE_REFUSED no command was given")
        return REFUSED_CODE
    token = secrets.token_hex(TOKEN_BYTES)
    receipt = {
        "schema": SCHEMA,
        "run_id": recover_run_id(attempt_dir),
        "worktree": str(worktree),
        "head": git_head(worktree),
        "argv": argv,
        "argv_digest": argv_digest(argv),
        "started_epoch_ms": _now_ms(),
        "token": token,
        "wrapper": None,
        "child": None,
        "state": STARTING,
        "exit_code": None,
        "ended_epoch_ms": None,
        "spawn_error": None,
    }
    receipt_file = receipt_path(attempt_dir)
    try:
        _claim_receipt(receipt_file, receipt)
    except FileExistsError:
        print("LANE_REFUSED receipt exists")
        return REFUSED_CODE
    except OSError as error:
        print(f"LANE_REFUSED receipt not claimed: {type(error).__name__}")
        return REFUSED_CODE
    wrapper_argv = [
        sys.executable,
        str(Path(__file__).resolve()),
        "__run",
        "--receipt",
        str(receipt_file),
        "--worktree",
        str(worktree),
        "--token",
        token,
        "--",
        *argv,
    ]
    try:
        wrapper = spawn_wrapper(wrapper_argv)
    except (OSError, ValueError) as error:
        _remove_quietly(receipt_file)
        print(f"LANE_REFUSED {type(error).__name__}")
        return REFUSED_CODE
    identity = _identity_fields(wrapper.pid)
    observed = identity["created_epoch_ms"] is not None
    receipt["wrapper"] = identity
    try:
        write_receipt(receipt_file, receipt)
    except (OSError, ValueError):
        removed = _remove_with_retry(receipt_file)
        shown = f"receipt not written; wrapper {wrapper.pid} exits on its own"
        if not removed:
            shown = "receipt not written and not removed; remove it by hand"
        print(f"LANE_REFUSED {shown}")
        return REFUSED_CODE
    seen = 1 if observed else 0
    print(
        f"LANE_START wrapper_pid={wrapper.pid} wrapper_observed={seen}"
        f' receipt="{receipt_file}"'
    )
    return 0


def _names_this_wrapper(receipt: dict, token: str) -> bool:
    """Tell whether the receipt names this process as its wrapper and carries the token."""
    wrapper = receipt.get("wrapper")
    if not isinstance(wrapper, dict) or wrapper.get("pid") != os.getpid():
        return False
    return receipt.get("token") == token


OWNED = "owned"
LOST = "lost"
UNREADABLE = "unreadable"


def ownership(receipt_path: Path, token: str) -> str:
    """Tell whether the receipt is this wrapper's, is no longer its own, or cannot be read.

    A receipt that is missing, names another wrapper or carries another token is
    lost at once. One that exists but cannot be read at that moment is only
    unreadable: it is asked again before anything is decided. A presence that
    cannot be established counts as unreadable, never as missing.
    """
    try:
        present = Path(receipt_path).exists()
    except OSError:
        return UNREADABLE
    if not present:
        return LOST
    try:
        receipt = read_receipt(receipt_path)
    except Exception:
        return UNREADABLE
    return OWNED if _names_this_wrapper(receipt, token) else LOST


def still_owns(receipt_path: Path, token: str) -> bool:
    """Tell whether the receipt on disk names this wrapper and carries the token."""
    return ownership(receipt_path, token) == OWNED


def _await_receipt(receipt_file: Path, token: str) -> dict | None:
    """Return the receipt once it names this wrapper; None after the time limit.

    A file that is there but does not yet name this wrapper counts as not there
    yet; only the time limit ends the wait.
    """
    deadline = time.monotonic() + RECEIPT_WAIT_SECONDS
    while True:
        try:
            receipt = read_receipt(receipt_file)
        except ValueError:
            receipt = None
        if receipt is not None and _names_this_wrapper(receipt, token):
            return receipt
        if time.monotonic() >= deadline:
            return None
        time.sleep(RECEIPT_POLL_SECONDS)


def _write_as_owner(receipt_file: Path, receipt: dict, token: str, retried: bool) -> str:
    """Write the receipt while it still names this wrapper.

    The answer is LOST when the receipt is no longer this wrapper's, and nothing
    may be written again. It is UNREADABLE when the receipt could not be read in
    time: that write is skipped and a later one may still succeed.
    """
    deadline = time.monotonic() + WRITE_RETRY_FOR_SECONDS
    while True:
        state = ownership(receipt_file, token)
        if state == LOST:
            return LOST
        if state == UNREADABLE:
            if not retried or time.monotonic() >= deadline:
                return UNREADABLE
            time.sleep(WRITE_RETRY_SECONDS)
            continue
        try:
            write_receipt(receipt_file, receipt)
        except (OSError, ValueError):
            if not retried or time.monotonic() >= deadline:
                return OWNED
            time.sleep(WRITE_RETRY_SECONDS)
            continue
        return OWNED


def _record_spawn_error(
    receipt: dict, write: Callable[[dict, bool], None], error: Exception
) -> int:
    """Record that the child could not be started; the wrapper exits with 98."""
    receipt["state"] = EXITED
    receipt["exit_code"] = None
    receipt["spawn_error"] = type(error).__name__
    receipt["ended_epoch_ms"] = _now_ms()
    write(receipt, True)
    return WRAPPER_SPAWN_FAILED_CODE


def _record_own_identity(receipt: dict, write: Callable[[dict, bool], None]) -> None:
    """Record the wrapper's own identity when start could not observe it."""
    wrapper = receipt.get("wrapper")
    if not isinstance(wrapper, dict) or wrapper.get("created_epoch_ms") is not None:
        return
    identity = _identity_fields(os.getpid())
    if identity["created_epoch_ms"] is None:
        return
    receipt["wrapper"] = {**wrapper, **identity}
    write(receipt, False)


def cmd_run(args: argparse.Namespace) -> int:
    """The wrapper: wait for a receipt that names it, start the child once, record."""
    receipt_file = Path(args.receipt)
    receipt = _await_receipt(receipt_file, args.token)
    if receipt is None:
        return WRAPPER_NO_RECEIPT_CODE
    argv = _child_argv(args)
    owner = True

    def write(receipt_dict: dict, retried: bool) -> None:
        """Write while the receipt still names this wrapper; never again once it is lost."""
        nonlocal owner
        if owner:
            outcome = _write_as_owner(receipt_file, receipt_dict, args.token, retried)
            if outcome == LOST:
                owner = False

    _record_own_identity(receipt, write)
    try:
        stdout_log = open(receipt_file.parent / STDOUT_NAME, "ab")
    except OSError as error:
        return _record_spawn_error(receipt, write, error)
    try:
        stderr_log = open(receipt_file.parent / STDERR_NAME, "ab")
    except OSError as error:
        stdout_log.close()
        return _record_spawn_error(receipt, write, error)
    options: dict = {}
    if sys.platform == "win32":
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        if ownership(receipt_file, args.token) == LOST:
            return WRAPPER_NO_RECEIPT_CODE
        try:
            child = subprocess.Popen(
                argv,
                cwd=str(args.worktree),
                stdin=subprocess.DEVNULL,
                stdout=stdout_log,
                stderr=stderr_log,
                **options,
            )
        except Exception as error:
            return _record_spawn_error(receipt, write, error)
        receipt["child"] = _identity_fields(child.pid)
        receipt["state"] = RUNNING
        write(receipt, False)
        return_code = child.wait()
    finally:
        stdout_log.close()
        stderr_log.close()
    receipt["state"] = EXITED
    receipt["exit_code"] = return_code
    receipt["ended_epoch_ms"] = _now_ms()
    write(receipt, True)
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
        if "โควตา" in line or QUOTA_WORD.search(line):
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


def _after_loss(receipt: dict, receipt_path: Path | None) -> tuple[dict, str, int | None]:
    """Read the receipt once more after the wrapper seems gone; only an exit changes it."""
    if receipt_path is None:
        return receipt, UNKNOWN, None
    try:
        fresh = read_receipt(receipt_path)
    except ValueError:
        return receipt, UNKNOWN, None
    exit_code = _int_or_none(fresh.get("exit_code"))
    if exit_code is not None or fresh.get("spawn_error") is not None:
        return fresh, EXITED, exit_code
    return receipt, UNKNOWN, None


def _decide(receipt: dict, receipt_path: Path | None) -> tuple[dict, str, int | None]:
    """Return the receipt to report from, the lane's state and its exit code.

    A recorded creation time of null answers UNKNOWN, whatever the operating
    system reports: a time that was never recorded cannot be equalled.
    """
    exit_code = _int_or_none(receipt.get("exit_code"))
    if exit_code is not None or receipt.get("spawn_error") is not None:
        return receipt, EXITED, exit_code
    wrapper = receipt.get("wrapper")
    wrapper = wrapper if isinstance(wrapper, dict) else {}
    created = wrapper.get("created_epoch_ms")
    if created is not None:
        observed = observe_identity(wrapper.get("pid"))
        if observed is not None and observed.get("created_epoch_ms") == created:
            return receipt, RUNNING, None
    return _after_loss(receipt, receipt_path)


def lane_state(receipt: dict, receipt_path: Path | None = None) -> tuple[str, int | None]:
    """Return the lane's state and its exit code, from the receipt and the system.

    When the operating system says that the wrapper is gone, or that its PID is
    another process now, the receipt is read once more before the answer UNKNOWN:
    the wrapper may have recorded its exit after the first read.
    """
    _, state, exit_code = _decide(receipt, receipt_path)
    return state, exit_code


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


def _report(receipt: dict, receipt_file: Path) -> tuple[str, int, dict, str]:
    """Return the status line, its exit status, the receipt and the state."""
    receipt, state, exit_code = _decide(receipt, receipt_file)
    line = format_state(receipt, state)
    return line, _return_code(receipt, state, exit_code), receipt, state


def _judge(receipt_file: Path) -> tuple[str, int, dict | None, str | None]:
    """Return the status line, its exit status, the receipt and the state.

    NO_RECEIPT is answered only when the file does not exist; a file that exists
    but cannot be read is answered as UNKNOWN. The receipt and the state are None
    in both cases.
    """
    try:
        receipt = read_receipt(receipt_file)
    except ValueError:
        if not receipt_file.exists():
            return NO_RECEIPT_LINE, NO_RECEIPT_CODE, None, None
        return UNKNOWN_LINE, UNKNOWN_CODE, None, None
    return _report(receipt, receipt_file)


def _polled_status(receipt_file: Path) -> tuple[str, int]:
    """Return the status line and exit status of one attempt directory."""
    line, code, _, _ = _judge(receipt_file)
    return line, code


def cmd_status(args: argparse.Namespace) -> int:
    """Print the state of the lane, or that there is no receipt."""
    line, code = _polled_status(receipt_path(args.attempt_dir))
    print(line)
    return code


def _seconds(text: str) -> float:
    """Convert a number of seconds for argparse; only a finite number above zero passes."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number of seconds") from None
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError(f"{text!r} is not a finite number above zero")
    return value


def _seconds_text(value: float) -> str:
    """Return a number of seconds as it was given: 1, not 1.0."""
    number = float(value)
    return str(int(number)) if number.is_integer() else str(number)


def cmd_wait(args: argparse.Namespace) -> int:
    """Poll the status until the lane is EXITED or UNKNOWN, or the timeout passes."""
    receipt_file = receipt_path(args.attempt_dir)
    deadline = time.monotonic() + args.timeout
    poll = max(args.poll, RECEIPT_POLL_SECONDS)
    while True:
        line, code = _polled_status(receipt_file)
        if code != RUNNING_CODE:
            print(line)
            return code
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print(line)
            print(f"LANE_WAIT timeout={_seconds_text(args.timeout)} RECOVERY_REQUIRED")
            return WAIT_TIMEOUT_CODE
        time.sleep(min(poll, remaining))


def _count_lines(path: Path) -> int:
    """Count the lines of a file in chunks; a last line without a newline counts."""
    lines = 0
    ended = True
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(STREAM_CHUNK_BYTES)
            if not chunk:
                break
            lines += chunk.count(b"\n")
            ended = chunk.endswith(b"\n")
    return lines + (0 if ended else 1)


def _stream_report(path: Path | None) -> dict | None:
    """Return the size, the line count and the modification time of the stream.

    Size and modification time come from one stat of the file, and the lines are
    counted in chunks, so a large event stream is never held in memory whole.
    """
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
        status = os.stat(path)
        lines = _count_lines(path)
    except OSError:
        return report
    report.update(
        exists=True,
        size=status.st_size,
        lines=lines,
        last_modified_epoch_ms=status.st_mtime_ns // 1_000_000,
    )
    return report


def _stderr_labels(attempt_dir: Path) -> list[dict]:
    """Return the labels of the child's stderr log; none when there is no log."""
    log = Path(attempt_dir) / STDERR_NAME
    try:
        data = log.read_bytes()
    except OSError:
        return []
    return error_labels(data.decode("utf-8", errors="replace"))


def _git_status_lines(worktree: Path) -> list[str] | None:
    """Return the lines of git status --porcelain; None when git fails."""
    output = _git(worktree, "status", "--porcelain")
    if output is None:
        return None
    return [line for line in output.splitlines() if line]


def cmd_reconcile(args: argparse.Namespace) -> int:
    """Print the lane's summary as one JSON object, then the status line.

    The state in the object is the state that status derives, so the object and
    the line that follows it always agree. Without a receipt, or with one that
    cannot be read, only the status line is printed.
    """
    line, code, receipt, state = _judge(receipt_path(args.attempt_dir))
    if receipt is None:
        print(line)
        return code
    exit_code = _int_or_none(receipt.get("exit_code"))
    wrapper = receipt.get("wrapper")
    wrapper = wrapper if isinstance(wrapper, dict) else {}
    child = receipt.get("child")
    child = child if isinstance(child, dict) else {}
    started = _int_or_none(receipt.get("started_epoch_ms"))
    ended = _int_or_none(receipt.get("ended_epoch_ms"))
    duration = ended - started if started is not None and ended is not None else None
    worktree = receipt.get("worktree")
    git_status: list[str] | None = None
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
    wait.add_argument("--timeout", type=_seconds, default=3600.0)
    wait.add_argument("--poll", type=_seconds, default=2.0)
    wait.set_defaults(run=cmd_wait)

    reconcile = commands.add_parser("reconcile", help="print the summary and the state")
    reconcile.add_argument("--attempt-dir", type=Path, required=True)
    reconcile.add_argument("--stream", type=Path, default=None)
    reconcile.set_defaults(run=cmd_reconcile)

    run = commands.add_parser("__run", help="the wrapper; not for callers")
    run.add_argument("--receipt", type=Path, required=True)
    run.add_argument("--worktree", type=Path, required=True)
    run.add_argument("--token", required=True)
    run.add_argument("argv", nargs=argparse.REMAINDER)
    run.set_defaults(run=cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one command of the launcher and return its exit status."""
    arguments = build_parser().parse_args(argv)
    return int(arguments.run(arguments))


if __name__ == "__main__":
    sys.exit(main())
