"""Measurement-only performance baseline of the A-Sunday Conductor core runtime.

Method (WO-P1-801, issue #801; WP-0.2 of Master Goal V2):

1. Hosted instance. ``/api/v1/snapshot`` and ``/api/v1/monitor/snapshot`` sit
   behind the loopback bearer boundary of ``a_conductor.web_api_auth``. The
   token is generated in-process when the feed starts and is never handed to
   another process by design, so an external client always receives 401. This
   script instead hosts the application in its own process, wired exactly like
   ``a_conductor.web_api.main``: ``create_app(database_provider(<temp file>),
   WebApiConfig(port=...))`` on a bound loopback socket with uvicorn in a
   background thread. It reads the token in-process through
   ``app.state.feed.token``, the pattern of ``tests/test_web_api.py``. Because
   the feed regenerates the token when it starts, it is read in-process for
   every request, never captured once. The token is never printed, logged,
   returned or written. The application module is imported from this checkout's
   ``src`` directory only; a module that resolves from anywhere else is rejected
   with ``MeasuredSourceError``.
2. Startup time: from the ``create_app`` call to the first successful
   authenticated ``/api/v1/snapshot`` response.
3. Memory and CPU: the hosting process is sampled with the standard library and
   ``ps`` at idle and under a fixed request workload. The harness-only RSS is
   recorded before the application is built, so the application's share is the
   difference. Where a platform cannot sample, ``available`` is false and the
   statistics are null. Load samples are taken only while the request workload
   is running: ``memory.load.count`` is the number actually taken,
   ``memory.load_samples_requested`` the number asked for, and
   ``memory.markers`` carries ``LOAD_SAMPLES_INSUFFICIENT`` when fewer than
   half of the requested samples fell inside the workload (raise ``--requests``
   to lengthen it). The first load sample is taken as the workload starts,
   before any request has been answered. CPU figures are ``ps`` ``pcpu`` as
   the platform reports it (a decaying average on macOS, a since-launch
   average on procps), so they are not instantaneous utilisation; for a
   process that has just started, ``cold_start.idle.cpu_percent`` is dominated
   by start-up and must not be read as idle CPU.
4. Latency: P50, P95 and maximum of both snapshot endpoints over real loopback
   HTTP under that workload, one persistent connection per client thread.
5. Cold start of the real entry point (secondary): ``python -m
   a_conductor.web_api web`` runs as a subprocess; the time to its first HTTP
   response of any status and that process's idle RSS, sampled through that
   process's own PID, are recorded. This needs no token.
6. The result is one JSON document under ``runs/WO-P1-801/baseline/`` with the
   machine context, the commit, the sample counts and the method parameters.

Schema 2 corrects three defects of schema 1: the cold-start idle samples measured
the harness process instead of the launched one, samples taken after the
workload were counted as load, and the hosted application could be imported
from an installed copy. Schema 1 figures for ``cold_start.idle`` and
``memory.load`` are not valid references.

Results carry no target claims: they describe one machine on one commit so that
later phases can state targets from evidence. Throughput metrics come from
existing ``runs/`` records and are not measured here.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import http.client
import importlib
import json
import math
import os
from pathlib import Path
import platform
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time


SCHEMA_VERSION = 2
NO_TARGET_CLAIMS = "measurement only; no target claims"
DEFAULT_OUT = "runs/WO-P1-801/baseline"
DEFAULT_DATABASE_NAME = "control-center.sqlite"
SNAPSHOT_PATH = "/api/v1/snapshot"
MONITOR_SNAPSHOT_PATH = "/api/v1/monitor/snapshot"
HEALTH_PATH = "/api/v1/health"
RESULT_NAME = "baseline.json"
SERVER_LOG_NAME = "server.log"
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
POLL_SECONDS = 0.02
READY_TIMEOUT_SECONDS = 30.0
SERVER_JOIN_SECONDS = 30.0
REQUEST_TIMEOUT_SECONDS = 10.0
REQUEST_JOIN_GRACE_SECONDS = 5.0
PS_TIMEOUT_SECONDS = 5.0
GIT_TIMEOUT_SECONDS = 10.0
COLD_START_TIMEOUT_SECONDS = 60.0
COLD_START_SAMPLES = 5
COLD_START_INTERVAL_SECONDS = 0.2
PROCESS_STOP_TIMEOUT_SECONDS = 5.0
LOAD_SAMPLE_INTERVAL_SECONDS = 0.05
MIN_LOAD_SAMPLE_FRACTION = 0.5
LOAD_SAMPLES_INSUFFICIENT = "LOAD_SAMPLES_INSUFFICIENT"
MS_PER_SECOND = 1000.0

MINIMAL_SCHEMA = """
CREATE TABLE execution_records (
  execution_id TEXT, job_id TEXT, work_order_ref TEXT, worker_id TEXT,
  backend_id TEXT, repo_root TEXT, branch TEXT, head_before TEXT,
  transport_state TEXT, execution_state TEXT, pid INTEGER,
  exit_code INTEGER, started_at TEXT, finished_at TEXT, created_at TEXT);
CREATE TABLE worker_leases (
  lease_id TEXT, worker_id TEXT, worktree_key TEXT, branch TEXT,
  expected_head TEXT, acquired_at TEXT, heartbeat_at TEXT, expires_at TEXT,
  quarantined_at TEXT, quarantine_code TEXT, released_at TEXT);
"""


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def _non_negative_float(text: str) -> float:
    value = float(text)
    if not value >= 0 or math.isinf(value):
        raise argparse.ArgumentTypeError("must be a finite number of at least 0")
    return value


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Measurement-only performance baseline of the A-Sunday Conductor "
                    "core runtime (WO-P1-801). Results carry no target claims.")
    parser.add_argument("--requests", type=_positive_int, default=200,
                        help="authenticated GETs sent to each snapshot endpoint")
    parser.add_argument("--concurrency", type=_positive_int, default=4,
                        help="client threads; one persistent connection each")
    parser.add_argument("--idle-seconds", type=_non_negative_float, default=3.0,
                        help="length of the idle sampling window in seconds")
    parser.add_argument("--samples", type=_positive_int, default=20,
                        help="process samples requested in each sampling window; the "
                             "load window stops when the workload ends (reported as "
                             "memory.load_samples_requested and memory.load.count)")
    parser.add_argument("--out", default=DEFAULT_OUT,
                        help="output root directory (default: %(default)s)")
    parser.add_argument("--skip-cold-start", action="store_true",
                        help="do not launch the separate-process cold start")
    parser.add_argument("--database", type=Path, default=None,
                        help="existing database to read; by default a temporary "
                             "database is created and removed afterwards")
    return parser.parse_args(argv)


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def percentile(values, fraction) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile of an empty list is undefined")
    if not 0 <= fraction <= 1:
        raise ValueError("fraction must be between 0 and 1")
    rank = max(1, math.ceil(fraction * len(ordered)))
    return float(ordered[min(rank, len(ordered)) - 1])


def _stdout_text(completed) -> str:
    stdout = getattr(completed, "stdout", completed)
    if isinstance(stdout, bytes):
        stdout = stdout.decode("utf-8", "replace")
    return stdout if isinstance(stdout, str) else ""


def sample_process(pid=None) -> dict:
    try:
        target = os.getpid() if pid is None else pid
        completed = subprocess.run(["ps", "-o", "rss=,pcpu=", "-p", str(target)],
                                   capture_output=True, text=True, check=False,
                                   timeout=PS_TIMEOUT_SECONDS)
        if getattr(completed, "returncode", 0) != 0:
            return {"rss_kb": None, "cpu_percent": None, "available": False}
        rss_kb, cpu_percent = _stdout_text(completed).split()
        return {"rss_kb": int(rss_kb), "cpu_percent": float(cpu_percent),
                "available": True}
    except Exception:
        return {"rss_kb": None, "cpu_percent": None, "available": False}


def _available(samples, name) -> list:
    return [sample[name] for sample in samples if sample.get(name) is not None]


def _statistics(values) -> dict | None:
    if not values:
        return None
    return {"min": min(values), "p50": percentile(values, 0.5),
            "p95": percentile(values, 0.95), "max": max(values)}


def summarize(samples) -> dict:
    return {"count": len(samples),
            "rss_kb": _statistics(_available(samples, "rss_kb")),
            "cpu_percent": _statistics(_available(samples, "cpu_percent"))}


def _close(connection) -> None:
    if connection is not None:
        try:
            connection.close()
        except Exception:
            pass


def _current_token(token) -> str | None:
    if callable(token):
        return token()
    if isinstance(token, str):
        return token
    return _feed_token(getattr(token, "app", None)) or getattr(token, "token", None)


def _send(connection, port, path, token=None) -> tuple[int, float]:
    headers = {"Host": f"127.0.0.1:{port}"}
    current = _current_token(token)
    if current is not None:
        headers["Authorization"] = f"Bearer {current}"
    started = time.perf_counter()
    connection.request("GET", path, headers=headers)
    response = connection.getresponse()
    response.read()
    return response.status, (time.perf_counter() - started) * MS_PER_SECOND


def _client_worker(count, port, path, token, timeout, latencies, errors) -> None:
    connection = None
    for _ in range(count):
        try:
            if connection is None:
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
            status, elapsed_ms = _send(connection, port, path, token)
        except Exception:
            errors.append(1)
            _close(connection)
            connection = None
            continue
        if status == 200:
            latencies.append(elapsed_ms)
        else:
            errors.append(1)
    _close(connection)


def request_latency(port, path, token: str | Callable[[], str | None] | object,
                    requests, concurrency, timeout=10.0) -> dict:
    """Time authenticated GETs from ``concurrency`` persistent connections.

    ``token`` may be a string, a callable returning the current token, or an
    object with a live ``token`` attribute; it is resolved for every request, so
    a token that rotates is never captured once. A non-200 status or an
    exception counts as an error and is not timed.
    """
    total = max(0, int(requests))
    threads = max(1, int(concurrency))
    latencies, errors, workers = [], [], []
    for index in range(threads):
        count = total // threads + (1 if index < total % threads else 0)
        worker = threading.Thread(target=_client_worker, daemon=True,
            args=(count, port, path, token, timeout, latencies, errors))
        worker.start()
        workers.append(worker)
    longest = total // threads + 1
    deadline = time.monotonic() + longest * timeout * 2 + REQUEST_JOIN_GRACE_SECONDS
    for worker in workers:
        worker.join(max(0.0, deadline - time.monotonic()))
    timed = sorted(latencies)
    return {"requests": len(timed) + len(errors), "errors": len(errors),
            "p50_ms": percentile(timed, 0.5) if timed else 0.0,
            "p95_ms": percentile(timed, 0.95) if timed else 0.0,
            "max_ms": max(timed) if timed else 0.0}


@dataclass(frozen=True)
class HostedInstance:
    port: int
    app: object = field(repr=False)
    build_started: float

    @property
    def token(self) -> str | None:
        return _feed_token(self.app)


class MeasuredSourceError(ImportError):
    """The hosted application did not resolve from the measured source tree."""


def _is_inside(path, directory) -> bool:
    origin = getattr(path, "__file__", None)
    if origin is None:
        return False
    return Path(origin).resolve().is_relative_to(Path(directory).resolve())


def _import_web_api():
    importlib.invalidate_caches()
    source = str(SOURCE)
    sys.path[:] = [source] + [entry for entry in sys.path if entry != source]
    from a_conductor import web_api
    if not _is_inside(web_api, SOURCE):
        origin = getattr(web_api, "__file__", None) or "an unknown location"
        raise MeasuredSourceError(
            f"a_conductor.web_api resolved from {origin}, not from the measured "
            f"source tree {Path(SOURCE).resolve()}; an already imported copy is not "
            "the measured build. Start the process with this checkout first on "
            "PYTHONPATH")
    return web_api


def _feed_token(app) -> str | None:
    try:
        token = getattr(app.state.feed, "token", None)
    except Exception:
        return None
    return token if isinstance(token, str) and token else None


def _await_feed_started(app, thread) -> None:
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if getattr(app.state.feed, "_poller", None) is not None:
            return
        if not thread.is_alive():
            raise RuntimeError("the server thread exited before the feed started")
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"the feed did not start within {READY_TIMEOUT_SECONDS} s")


@contextmanager
def hosted_instance(database):
    import uvicorn

    web_api = _import_web_api()
    sock = web_api.bind_socket(web_api.WebApiConfig(port=0))
    try:
        port = int(sock.getsockname()[1])
        config = web_api.WebApiConfig(port=port)
        build_started = time.perf_counter()
        app = web_api.create_app(web_api.database_provider(Path(database)), config)
        server = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=port, http=web_api._BoundedH11Protocol,
            ws="none", workers=1, reload=False, access_log=False, log_level="critical",
            proxy_headers=False, server_header=False,
            limit_concurrency=config.max_connections, timeout_keep_alive=5,
            timeout_graceful_shutdown=10))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]},
                                  daemon=True, name="bench-core-baseline-server")
        thread.start()
        try:
            _await_feed_started(app, thread)
            yield HostedInstance(port=port, app=app, build_started=build_started)
        finally:
            server.should_exit = True
            thread.join(SERVER_JOIN_SECONDS)
    finally:
        sock.close()


def wait_ready(port, token: str | Callable[[], str | None] | object, timeout=30.0) -> float:
    """Poll ``/api/v1/snapshot`` every 20 ms until it answers 200.

    ``token`` may be a string, a callable returning the current token, or an
    object with a live ``token`` attribute; it is resolved for every poll.
    """
    started = time.perf_counter()
    last = "no response"
    while True:
        remaining = timeout - (time.perf_counter() - started)
        if remaining <= 0:
            break
        connection = None
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port,
                                                    timeout=min(1.0, remaining))
            status, _ = _send(connection, port, SNAPSHOT_PATH, token)
            last = f"HTTP {status}"
            if status == 200:
                return time.perf_counter() - started
        except Exception as exc:
            last = type(exc).__name__
        finally:
            _close(connection)
        time.sleep(min(POLL_SECONDS, max(0.0, remaining)))
    raise TimeoutError(
        f"{SNAPSHOT_PATH} on 127.0.0.1:{port} gave no 200 within {timeout} s; "
        f"last status: {last}")


def _new_database(path: Path) -> Path:
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(MINIMAL_SCHEMA)
        connection.commit()
    return path


def _guard_database(database) -> Path:
    resolved = Path(database).expanduser().resolve()
    if resolved.name == DEFAULT_DATABASE_NAME:
        raise ValueError("refusing the default control-center database; "
                         "pass a copy under another name or omit --database")
    if not resolved.is_file():
        raise FileNotFoundError(f"database not found: {resolved}")
    return resolved


def _await_first_response(port, process, timeout) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("a_conductor.web_api exited with code "
                               f"{process.returncode} before answering {HEALTH_PATH}")
        connection = None
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1.0)
            status, _ = _send(connection, port, HEALTH_PATH)
            return status
        except Exception:
            time.sleep(POLL_SECONDS)
        finally:
            _close(connection)
    raise TimeoutError(
        f"no HTTP response on 127.0.0.1:{port}{HEALTH_PATH} within {timeout} s")


def _stop_process(process) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=PROCESS_STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=PROCESS_STOP_TIMEOUT_SECONDS)


def _idle_samples(count, interval_seconds, pid=None) -> list[dict]:
    samples = []
    for index in range(max(0, int(count))):
        samples.append(sample_process(pid))
        if index + 1 < count:
            time.sleep(max(0.0, interval_seconds))
    return samples


def cold_start(log_path=None) -> dict:
    port = free_port()
    environment = dict(os.environ)
    existing = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(SOURCE)] + ([existing] if existing else []))
    with tempfile.TemporaryDirectory(prefix="a-conductor-bench-cold-") as directory:
        database = _new_database(Path(directory) / "cold-start.sqlite")
        command = [sys.executable, "-m", "a_conductor.web_api", "web",
                   "--database", str(database), "--port", str(port),
                   "--host", "127.0.0.1"]
        log = None
        if log_path is not None:
            log_path = Path(log_path)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log = open(log_path, "ab")
        try:
            started = time.perf_counter()
            process = subprocess.Popen(command, cwd=ROOT, env=environment,
                                       stdin=subprocess.DEVNULL,
                                       stdout=log if log is not None else subprocess.DEVNULL,
                                       stderr=subprocess.STDOUT)
            try:
                _await_first_response(port, process, COLD_START_TIMEOUT_SECONDS)
                startup_s = time.perf_counter() - started
                idle = _idle_samples(COLD_START_SAMPLES, COLD_START_INTERVAL_SECONDS,
                                     process.pid)
            finally:
                _stop_process(process)
        finally:
            if log is not None:
                log.close()
    return {"startup_s": startup_s, "idle": summarize(idle)}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def host_info() -> dict:
    return {"platform": platform.platform(), "python": platform.python_version(),
            "machine": platform.machine(), "processor": platform.processor()}


def current_commit() -> str | None:
    try:
        completed = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   capture_output=True, text=True, check=False,
                                   timeout=GIT_TIMEOUT_SECONDS)
    except Exception:
        return None
    if getattr(completed, "returncode", 0) != 0:
        return None
    return _stdout_text(completed).strip() or None


def parameter_view(parameters) -> dict:
    return {name: str(value) if isinstance(value, Path) else value
            for name, value in vars(parameters).items()}


def build_result(*, parameters, startup_s, latency, memory, cold_start, notes=(),
                 created_at=None, commit=None, host=None) -> dict:
    return {"schema_version": SCHEMA_VERSION,
            "created_at": created_at or utc_now(),
            "commit": commit,
            "host": host or host_info(),
            "parameters": parameter_view(parameters),
            "startup_s": startup_s,
            "latency": dict(latency),
            "memory": memory,
            "cold_start": cold_start,
            "notes": [NO_TARGET_CLAIMS, *notes]}


def output_directory(out, created_at, commit) -> Path:
    stamp = datetime.fromisoformat(created_at).astimezone(timezone.utc)
    return Path(out) / f"{stamp.strftime('%Y%m%dT%H%M%SZ')}-{(commit or 'no-commit')[:10]}"


def write_result(result, directory) -> Path:
    text = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    if "Bearer " in text:
        raise ValueError("refusing to write a bearer token")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / RESULT_NAME
    path.write_text(text + "\n", encoding="utf-8")
    return path


def _measure_load(instance, args) -> tuple[list[dict], dict]:
    results, failures = {}, []

    def load():
        try:
            for path in (SNAPSHOT_PATH, MONITOR_SNAPSHOT_PATH):
                results[path] = request_latency(instance.port, path, instance,
                                                args.requests, args.concurrency)
        except Exception as exc:
            failures.append(exc)

    worker = threading.Thread(target=load, daemon=True, name="bench-core-baseline-load")
    worker.start()
    samples = []
    while len(samples) < args.samples and worker.is_alive():
        samples.append(sample_process(os.getpid()))
        worker.join(LOAD_SAMPLE_INTERVAL_SECONDS)
    per_path = (args.requests // max(1, args.concurrency) + 1) * REQUEST_TIMEOUT_SECONDS * 2
    worker.join(2 * (per_path + REQUEST_JOIN_GRACE_SECONDS) + REQUEST_JOIN_GRACE_SECONDS)
    if worker.is_alive():
        raise TimeoutError("the request workload did not finish in time")
    if failures:
        raise failures[0]
    return samples, results


def _memory_summary(harness_rss_kb, idle, load, notes, samples_requested=None) -> dict:
    idle_summary, load_summary = summarize(idle), summarize(load)
    markers = []
    if samples_requested is not None and load_summary["count"] < math.ceil(
            samples_requested * MIN_LOAD_SAMPLE_FRACTION):
        markers.append(LOAD_SAMPLES_INSUFFICIENT)
        notes.append(f"{LOAD_SAMPLES_INSUFFICIENT}: the request workload ended after "
                     f"{load_summary['count']} of {samples_requested} requested samples, "
                     "so memory.load describes only the samples taken under load")
    app_delta = None
    if harness_rss_kb is not None and idle_summary["rss_kb"] is not None:
        app_delta = idle_summary["rss_kb"]["p50"] - harness_rss_kb
        notes.append("app_rss_delta_kb = idle P50 RSS minus the harness RSS "
                     "measured before create_app")
    if harness_rss_kb is None or load_summary["rss_kb"] is None:
        notes.append("ps unavailable on this platform; missing memory statistics are null")
    return {"harness_rss_kb": harness_rss_kb, "idle": idle_summary,
            "load": load_summary, "app_rss_delta_kb": app_delta,
            "load_samples_requested": samples_requested, "markers": markers}


def run_baseline(args) -> dict:
    created_at = utc_now()
    commit = current_commit()
    notes = []
    with ExitStack() as stack:
        if args.database is None:
            directory = stack.enter_context(
                tempfile.TemporaryDirectory(prefix="a-conductor-bench-"))
            database = _new_database(Path(directory) / "bench.sqlite")
        else:
            database = _guard_database(args.database)
        harness_rss_kb = sample_process()["rss_kb"]
        with hosted_instance(database) as instance:
            wait_ready(instance.port, instance)
            startup_s = time.perf_counter() - instance.build_started
            idle = _idle_samples(args.samples, args.idle_seconds / max(args.samples, 1),
                                 os.getpid())
            load, latency = _measure_load(instance, args)
    cold = None
    if args.skip_cold_start:
        notes.append("cold start skipped (--skip-cold-start)")
    else:
        output = output_directory(args.out, created_at, commit)
        cold = cold_start(log_path=output / SERVER_LOG_NAME)
    memory = _memory_summary(harness_rss_kb, idle, load, notes,
                             samples_requested=args.samples)
    return build_result(parameters=args, startup_s=startup_s, latency=latency,
                        memory=memory, cold_start=cold, notes=notes,
                        created_at=created_at, commit=commit)


def main(argv=None) -> int:
    args = parse_args(argv)
    result = run_baseline(args)
    directory = output_directory(args.out, result["created_at"], result["commit"])
    path = write_result(result, directory)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
