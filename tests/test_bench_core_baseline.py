"""WO-P1-801: unit tests of the core runtime benchmark script.

Self-contained: the script is imported by path, the only server in the default
tests is a stdlib ``http.server`` on a loopback port, and the live path against
the real hosted application is opt-in through ``A_CONDUCTOR_BENCH_LIVE``.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import http.server
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from types import ModuleType, SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bench_core_baseline.py"
TOKEN = "test-token"
TOP_LEVEL_KEYS = {"schema_version", "created_at", "commit", "host", "parameters",
                  "startup_s", "latency", "memory", "cold_start", "notes"}


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_core_baseline", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bench = _load_script()


def _sample(rss_kb: int | None, cpu_percent: float | None) -> dict:
    return {"rss_kb": rss_kb, "cpu_percent": cpu_percent,
            "available": rss_kb is not None}


def _completed(stdout: str | bytes, returncode: int = 0) -> Callable:
    return lambda command, **kwargs: SimpleNamespace(stdout=stdout, returncode=returncode)


def test_percentile_nearest_rank() -> None:
    values = [6, 1, 4, 2, 5, 3]
    assert bench.percentile(values, 0.5) == 3.0
    assert bench.percentile(values, 0.95) == 6.0
    assert values == [6, 1, 4, 2, 5, 3]
    assert bench.percentile(range(1, 21), 0.5) == 10.0
    assert bench.percentile(range(1, 21), 0.95) == 19.0
    assert bench.percentile([7], 0.95) == 7.0
    assert isinstance(bench.percentile([1, 2], 0.5), float)


def test_percentile_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        bench.percentile([], 0.5)
    with pytest.raises(ValueError):
        bench.percentile([1, 2], 1.5)


def test_parse_args_defaults() -> None:
    args = bench.parse_args([])
    assert vars(args) == {"requests": 200, "concurrency": 4, "idle_seconds": 3.0,
                          "samples": 20, "out": "runs/WO-P1-801/baseline",
                          "skip_cold_start": False, "database": None}


def test_parse_args_every_option_overrides_its_default() -> None:
    args = bench.parse_args(["--requests", "5", "--concurrency", "2",
                             "--idle-seconds", "0.1", "--samples", "3",
                             "--out", "out/dir", "--skip-cold-start",
                             "--database", "copy.sqlite"])
    assert vars(args) == {"requests": 5, "concurrency": 2, "idle_seconds": 0.1,
                          "samples": 3, "out": "out/dir", "skip_cold_start": True,
                          "database": Path("copy.sqlite")}


def test_parse_args_rejects_non_positive_counts() -> None:
    for option in (["--requests", "0"], ["--concurrency", "0"], ["--samples", "0"],
                   ["--idle-seconds", "-1"]):
        with pytest.raises(SystemExit):
            bench.parse_args(option)


def test_sample_process_parses_ps_output(monkeypatch) -> None:
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        return SimpleNamespace(stdout=" 1234  1.5\n", returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert bench.sample_process(4242) == {"rss_kb": 1234, "cpu_percent": 1.5,
                                          "available": True}
    assert commands == [["ps", "-o", "rss=,pcpu=", "-p", "4242"]]
    bench.sample_process()
    assert commands[1] == ["ps", "-o", "rss=,pcpu=", "-p", str(os.getpid())]


def test_sample_process_accepts_bytes_and_failed_ps(monkeypatch) -> None:
    monkeypatch.setattr(subprocess, "run", _completed(b" 768 0.25\n"))
    assert bench.sample_process(1) == {"rss_kb": 768, "cpu_percent": 0.25,
                                       "available": True}
    monkeypatch.setattr(subprocess, "run", _completed("", returncode=1))
    assert bench.sample_process(1) == {"rss_kb": None, "cpu_percent": None,
                                       "available": False}
    monkeypatch.setattr(subprocess, "run", _completed("garbage\n"))
    assert bench.sample_process(1)["available"] is False


def test_sample_process_never_raises_when_ps_is_missing(monkeypatch) -> None:
    def missing(command, **kwargs):
        raise FileNotFoundError("ps")

    monkeypatch.setattr(subprocess, "run", missing)
    assert bench.sample_process() == {"rss_kb": None, "cpu_percent": None,
                                      "available": False}


def test_summarize_known_list() -> None:
    summary = bench.summarize([_sample(100, 1.0), _sample(300, 3.0),
                               _sample(200, 2.0), _sample(50, 0.5)])
    assert summary == {"count": 4,
                       "rss_kb": {"min": 50, "p50": 100, "p95": 300, "max": 300},
                       "cpu_percent": {"min": 0.5, "p50": 1.0, "p95": 3.0, "max": 3.0}}


def test_summarize_without_available_samples() -> None:
    assert bench.summarize([]) == {"count": 0, "rss_kb": None, "cpu_percent": None}
    unavailable = [_sample(None, None)] * 3
    assert bench.summarize(unavailable) == {"count": 3, "rss_kb": None,
                                            "cpu_percent": None}


def test_summarize_mixed_available_and_unavailable_samples() -> None:
    summary = bench.summarize([_sample(None, None), _sample(100, 1.0),
                               _sample(None, None), _sample(300, 3.0)])
    assert summary == {"count": 4,
                       "rss_kb": {"min": 100, "p50": 100, "p95": 300, "max": 300},
                       "cpu_percent": {"min": 1.0, "p50": 1.0, "p95": 3.0, "max": 3.0}}
    partial = {"rss_kb": None, "cpu_percent": 2.0, "available": True}
    assert bench.summarize([partial]) == {"count": 1, "rss_kb": None,
                                          "cpu_percent": {"min": 2.0, "p50": 2.0,
                                                          "p95": 2.0, "max": 2.0}}


def test_free_port_returns_a_loopback_port() -> None:
    port = bench.free_port()
    assert type(port) is int and 0 < port < 65536


class _AuthHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        authorized = self.headers.get("Authorization") == f"Bearer {TOKEN}"
        body = b'{"ok": true}' if authorized else b'{"error": "MONITOR_FORBIDDEN"}'
        self.server.requests.append(authorized)
        self.send_response(200 if authorized else 401)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args) -> None:
        pass


def _reply(handler, authorized: bool) -> None:
    body = b'{"ok": true}' if authorized else b'{"error": "MONITOR_FORBIDDEN"}'
    handler.send_response(200 if authorized else 401)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


@contextmanager
def _serving(handler, **state) -> Iterator[http.server.ThreadingHTTPServer]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.requests = []
    for name, value in state.items():
        setattr(server, name, value)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


def auth_server():
    return _serving(_AuthHandler)


class _RotatingHandler(_AuthHandler):
    def do_GET(self) -> None:
        server = self.server
        presented = self.headers.get("Authorization")
        with server.lock:
            authorized = presented == f"Bearer {server.expected}"
            if authorized:
                server.served += 1
                if server.served == server.rotate_after:
                    server.expected = "second-token"
        server.requests.append(authorized)
        _reply(self, authorized)


class _FlagHandler(_AuthHandler):
    def do_GET(self) -> None:
        server = self.server
        presented = self.headers.get("Authorization")
        authorized = bool(server.armed) and presented == f"Bearer {TOKEN}"
        server.requests.append(authorized)
        _reply(self, authorized)


def test_request_latency_counts_and_orders() -> None:
    with auth_server() as server:
        port = server.server_address[1]
        result = bench.request_latency(port, bench.SNAPSHOT_PATH, TOKEN, 24, 4)
        assert result["requests"] == 24
        assert result["errors"] == 0
        assert server.requests == [True] * 24
        assert 0 < result["p50_ms"] <= result["p95_ms"] <= result["max_ms"]
        assert isinstance(result["p50_ms"], float)


def test_request_latency_with_a_wrong_token_counts_every_request_as_error() -> None:
    with auth_server() as server:
        port = server.server_address[1]
        result = bench.request_latency(port, bench.SNAPSHOT_PATH, "wrong-token", 8, 2)
        assert result["requests"] == 8
        assert result["errors"] == 8
        assert result["p50_ms"] == result["p95_ms"] == result["max_ms"] == 0.0
        assert server.requests == [False] * 8


def test_request_latency_distributes_fewer_requests_than_threads() -> None:
    with auth_server() as server:
        result = bench.request_latency(server.server_address[1], bench.SNAPSHOT_PATH,
                                       TOKEN, 3, 8)
        assert (result["requests"], result["errors"]) == (3, 0)
        assert server.requests == [True] * 3


def test_request_latency_counts_an_unreachable_server_as_error() -> None:
    result = bench.request_latency(bench.free_port(), bench.SNAPSHOT_PATH, TOKEN, 2, 1,
                                   timeout=1.0)
    assert (result["requests"], result["errors"]) == (2, 2)
    assert result["p50_ms"] == result["p95_ms"] == result["max_ms"] == 0.0


def test_wait_ready_returns_seconds_until_the_first_200() -> None:
    with auth_server() as server:
        seconds = bench.wait_ready(server.server_address[1], TOKEN, timeout=5.0)
        assert 0 <= seconds < 5.0


def test_wait_ready_reports_the_last_status_on_timeout() -> None:
    with auth_server() as server:
        with pytest.raises(TimeoutError, match="401"):
            bench.wait_ready(server.server_address[1], "wrong-token", timeout=0.3)


def test_request_latency_follows_a_rotating_token() -> None:
    with _serving(_RotatingHandler, expected="first-token", served=0,
                  rotate_after=None, lock=threading.Lock()) as server:
        port = server.server_address[1]

        def live() -> str:
            return server.expected

        first = bench.request_latency(port, bench.SNAPSHOT_PATH, live, 8, 3)
        assert (first["requests"], first["errors"]) == (8, 0)
        server.expected = "second-token"
        second = bench.request_latency(port, bench.SNAPSHOT_PATH, live, 8, 3)
        assert (second["requests"], second["errors"]) == (8, 0)
        stale = bench.request_latency(port, bench.SNAPSHOT_PATH, "first-token", 8, 3)
        assert (stale["requests"], stale["errors"]) == (8, 8)
        assert server.served == 16


def test_wait_ready_accepts_a_live_token_source() -> None:
    with _serving(_FlagHandler, armed=False) as server:
        arm = threading.Timer(0.2, lambda: setattr(server, "armed", True))
        arm.daemon = True
        arm.start()
        try:
            seconds = bench.wait_ready(server.server_address[1],
                                       lambda: TOKEN if server.armed else None, timeout=5.0)
        finally:
            arm.cancel()
        assert seconds > 0
        assert server.requests[0] is False
        assert server.requests[-1] is True


def _latency() -> dict:
    return {path: {"requests": 4, "errors": 0, "p50_ms": 1.0, "p95_ms": 2.0,
                   "max_ms": 3.0}
            for path in (bench.SNAPSHOT_PATH, bench.MONITOR_SNAPSHOT_PATH)}


def _memory() -> dict:
    return {"harness_rss_kb": 1000,
            "idle": bench.summarize([_sample(1100, 0.5), _sample(1200, 0.7)]),
            "load": bench.summarize([_sample(1300, 12.0), _sample(1400, 15.0)]),
            "app_rss_delta_kb": 150.0,
            "load_samples_requested": 20, "markers": []}


def injected_result(**overrides) -> dict:
    values = {"parameters": bench.parse_args(["--requests", "4"]),
              "startup_s": 0.25,
              "latency": _latency(),
              "memory": _memory(),
              "cold_start": {"startup_s": 1.5,
                             "idle": bench.summarize([_sample(9000, 0.1)])},
              "notes": ["injected note"],
              "created_at": "2026-12-07T01:02:03+00:00",
              "commit": "0123456789abcdef",
              "host": {"platform": "test-platform", "python": "3.11.0",
                       "machine": "arm64", "processor": "test-processor"}}
    values.update(overrides)
    return bench.build_result(**values)


def test_build_result_shape() -> None:
    result = injected_result()
    assert set(result) == TOP_LEVEL_KEYS
    assert result["schema_version"] == 2
    assert result["created_at"] == "2026-12-07T01:02:03+00:00"
    assert result["commit"] == "0123456789abcdef"
    assert result["host"] == {"platform": "test-platform", "python": "3.11.0",
                              "machine": "arm64", "processor": "test-processor"}
    assert result["parameters"] == {"requests": 4, "concurrency": 4,
                                    "idle_seconds": 3.0, "samples": 20,
                                    "out": "runs/WO-P1-801/baseline",
                                    "skip_cold_start": False, "database": None}
    assert result["startup_s"] == 0.25
    assert result["latency"] == _latency()
    assert result["memory"] == _memory()
    assert result["cold_start"] == {"startup_s": 1.5,
                                    "idle": bench.summarize([_sample(9000, 0.1)])}
    assert bench.NO_TARGET_CLAIMS == "measurement only; no target claims"
    assert result["notes"] == [bench.NO_TARGET_CLAIMS, "injected note"]
    assert json.loads(json.dumps(result)) == result


def test_build_result_defaults_and_a_skipped_cold_start() -> None:
    result = injected_result(cold_start=None, created_at=None, commit=None, host=None)
    assert set(result) == TOP_LEVEL_KEYS
    assert result["cold_start"] is None
    assert result["commit"] is None
    assert result["created_at"].endswith("+00:00")
    assert set(result["host"]) == {"platform", "python", "machine", "processor"}
    assert result["notes"][0] == bench.NO_TARGET_CLAIMS
    assert json.loads(json.dumps(result)) == result


def test_build_result_serializes_a_path_parameter() -> None:
    result = injected_result(parameters=bench.parse_args(["--database", "copy.sqlite"]))
    assert result["parameters"]["database"] == "copy.sqlite"
    assert json.loads(json.dumps(result))["parameters"]["database"] == "copy.sqlite"


def test_output_directory_and_write_result(tmp_path) -> None:
    directory = bench.output_directory("out", "2026-12-07T01:02:03+00:00", "0123456789a")
    assert directory == Path("out") / "20261207T010203Z-0123456789"
    without_commit = bench.output_directory("out", "2026-12-07T01:02:03+00:00", None)
    assert without_commit.name == "20261207T010203Z-no-commit"
    result = injected_result()
    path = bench.write_result(result, tmp_path / "nested")
    assert path == tmp_path / "nested" / "baseline.json"
    text = path.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert json.loads(text) == result


def test_write_result_refuses_a_bearer_token(tmp_path) -> None:
    with pytest.raises(ValueError, match="bearer"):
        bench.write_result({"notes": ["Bearer should-not-be-written"]}, tmp_path / "out")
    assert list(tmp_path.iterdir()) == []


def test_main_never_prints_or_writes_the_token(tmp_path, monkeypatch, capsys) -> None:
    assert TOKEN not in json.dumps(injected_result())
    hosted = bench.HostedInstance(
        port=1, app=SimpleNamespace(state=SimpleNamespace(feed=SimpleNamespace(token=TOKEN))),
        build_started=0.0)
    assert hosted.token == TOKEN
    assert TOKEN not in repr(hosted)
    with auth_server() as server:
        port = server.server_address[1]

        @contextmanager
        def fake_instance(database):
            yield SimpleNamespace(port=port, token=TOKEN,
                                  build_started=time.perf_counter())

        written = {}

        def fake_write(result, directory):
            written["json"] = json.dumps(result)
            written["directory"] = str(directory)
            return Path(directory) / "baseline.json"

        monkeypatch.setattr(bench, "hosted_instance", fake_instance)
        monkeypatch.setattr(bench, "sample_process", lambda pid=None: _sample(1000, 0.5))
        monkeypatch.setattr(bench, "current_commit", lambda: "0123456789abcdef")
        monkeypatch.setattr(bench, "write_result", fake_write)
        assert bench.main(["--requests", "4", "--concurrency", "2", "--idle-seconds", "0",
                           "--samples", "2", "--skip-cold-start",
                           "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert TOKEN not in out
    assert TOKEN not in written["json"]
    lines = out.splitlines()
    assert lines == [str(Path(written["directory"]) / "baseline.json")]
    assert written["directory"].startswith(str(tmp_path) + os.sep)
    assert written["directory"].endswith("-0123456789")
    result = json.loads(written["json"])
    assert set(result) == TOP_LEVEL_KEYS
    assert result["commit"] == "0123456789abcdef"
    assert result["parameters"]["requests"] == 4
    assert result["parameters"]["skip_cold_start"] is True
    assert result["cold_start"] is None
    for path in (bench.SNAPSHOT_PATH, bench.MONITOR_SNAPSHOT_PATH):
        assert result["latency"][path]["requests"] == 4
        assert result["latency"][path]["errors"] == 0
    assert result["memory"]["harness_rss_kb"] == 1000
    assert result["memory"]["app_rss_delta_kb"] == 0
    assert 1 <= result["memory"]["load"]["count"] <= 2
    assert result["memory"]["load_samples_requested"] == 2
    assert bench.LOAD_SAMPLES_INSUFFICIENT not in result["memory"]["markers"]
    assert bench.NO_TARGET_CLAIMS in result["notes"]


class _FakeProcess:
    def __init__(self) -> None:
        self.returncode = None
        self.calls: list[str] = []
        self.pid = 424242

    def poll(self):
        return self.returncode

    def terminate(self) -> None:
        self.calls.append("terminate")
        self.returncode = 0

    def wait(self, timeout=None):
        self.calls.append(f"wait:{timeout}")
        return self.returncode

    def kill(self) -> None:
        self.calls.append("kill")


class _StubbornProcess(_FakeProcess):
    def wait(self, timeout=None):
        self.calls.append(f"wait:{timeout}")
        if "kill" not in self.calls:
            raise subprocess.TimeoutExpired(cmd="stubborn", timeout=timeout)
        return self.returncode


def test_cold_start_stops_the_subprocess_by_its_exact_pid(tmp_path, monkeypatch) -> None:
    process = _FakeProcess()
    started = []

    def fake_popen(command, **kwargs):
        started.append((command, kwargs))
        return process

    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(bench, "COLD_START_INTERVAL_SECONDS", 0)
    sampled = []

    def fake_sample(pid=None):
        sampled.append(pid)
        return _sample(5000, 0.2)

    monkeypatch.setattr(bench, "sample_process", fake_sample)
    monkeypatch.setattr(bench, "_await_first_response", lambda port, proc, timeout: 401)
    result = bench.cold_start(log_path=tmp_path / "out" / "server.log")
    command, options = started[0]
    assert command[0] == sys.executable
    assert command[command.index("-m") + 1] == "a_conductor.web_api"
    assert command[command.index("--host") + 1] == "127.0.0.1"
    assert command[command.index("--database") + 1].endswith("cold-start.sqlite")
    assert options["env"]["PYTHONPATH"].split(os.pathsep)[0] == str(bench.SOURCE)
    assert options["cwd"] == bench.ROOT
    assert result["startup_s"] >= 0
    assert sampled == [424242] * bench.COLD_START_SAMPLES
    assert result["idle"] == {"count": bench.COLD_START_SAMPLES,
                              "rss_kb": {"min": 5000, "p50": 5000.0, "p95": 5000.0,
                                         "max": 5000},
                              "cpu_percent": {"min": 0.2, "p50": 0.2, "p95": 0.2,
                                              "max": 0.2}}
    assert process.calls == ["terminate", f"wait:{bench.PROCESS_STOP_TIMEOUT_SECONDS}"]
    assert (tmp_path / "out" / "server.log").is_file()


def test_cold_start_stops_the_subprocess_when_it_never_answers(monkeypatch) -> None:
    process = _FakeProcess()

    def never(port, proc, timeout):
        raise TimeoutError("no response")

    monkeypatch.setattr(subprocess, "Popen", lambda command, **kwargs: process)
    monkeypatch.setattr(bench, "_await_first_response", never)
    with pytest.raises(TimeoutError, match="no response"):
        bench.cold_start()
    assert process.calls == ["terminate", f"wait:{bench.PROCESS_STOP_TIMEOUT_SECONDS}"]


def test_cold_start_kills_a_subprocess_that_ignores_terminate(monkeypatch) -> None:
    process = _StubbornProcess()
    monkeypatch.setattr(subprocess, "Popen", lambda command, **kwargs: process)
    monkeypatch.setattr(bench, "COLD_START_INTERVAL_SECONDS", 0)
    monkeypatch.setattr(bench, "sample_process", lambda pid=None: _sample(None, None))
    monkeypatch.setattr(bench, "_await_first_response", lambda port, proc, timeout: 200)
    result = bench.cold_start()
    assert result["idle"] == {"count": bench.COLD_START_SAMPLES, "rss_kb": None,
                              "cpu_percent": None}
    waited = f"wait:{bench.PROCESS_STOP_TIMEOUT_SECONDS}"
    assert process.calls == ["terminate", waited, "kill", waited]


def test_idle_samples_passes_the_pid_to_every_sample(monkeypatch) -> None:
    sampled = []
    monkeypatch.setattr(bench, "sample_process",
                        lambda pid=None: sampled.append(pid) or _sample(10, 0.1))
    assert len(bench._idle_samples(3, 0, 4242)) == 3
    assert sampled == [4242, 4242, 4242]
    sampled.clear()
    assert len(bench._idle_samples(2, 0)) == 2
    assert sampled == [None, None]


def test_measure_load_samples_only_while_the_workload_runs(monkeypatch) -> None:
    args = bench.parse_args(["--requests", "200", "--concurrency", "2", "--samples", "50"])
    sampled = []

    def fake_sample(pid=None):
        sampled.append(pid)
        return _sample(1000, 12.0)

    monkeypatch.setattr(bench, "sample_process", fake_sample)
    monkeypatch.setattr(bench, "LOAD_SAMPLE_INTERVAL_SECONDS", 1.0)
    with auth_server() as server:
        instance = SimpleNamespace(port=server.server_address[1], token=TOKEN)
        samples, results = bench._measure_load(instance, args)
    assert 1 <= len(samples) < args.samples
    assert sampled == [os.getpid()] * len(samples)
    for path in (bench.SNAPSHOT_PATH, bench.MONITOR_SNAPSHOT_PATH):
        assert (results[path]["requests"], results[path]["errors"]) == (200, 0)
    assert len(server.requests) == 400


def test_memory_summary_flags_a_short_load_window() -> None:
    notes = []
    short = bench._memory_summary(1000, [_sample(1100, 0.5)], [_sample(1300, 12.0)],
                                  notes, samples_requested=20)
    assert short["markers"] == [bench.LOAD_SAMPLES_INSUFFICIENT]
    assert short["load_samples_requested"] == 20
    assert any(note.startswith(bench.LOAD_SAMPLES_INSUFFICIENT) for note in notes)
    notes = []
    complete = bench._memory_summary(1000, [_sample(1100, 0.5)],
                                     [_sample(1300, 12.0)] * 10, notes,
                                     samples_requested=20)
    assert complete["markers"] == []
    assert bench.LOAD_SAMPLES_INSUFFICIENT not in " ".join(notes)
    unflagged = bench._memory_summary(None, [_sample(None, None)], [], notes)
    assert unflagged["markers"] == []
    assert unflagged["load_samples_requested"] is None


def _fake_package(root: Path, marker: str) -> Path:
    package = root / "a_conductor"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(f"MARKER = {marker!r}\n", encoding="utf-8")
    (package / "web_api.py").write_text(
        f"from . import MARKER\nORIGIN = {marker!r}\n", encoding="utf-8")
    return root


@contextmanager
def _fresh_a_conductor() -> Iterator[None]:
    def owned() -> list[str]:
        return [name for name in sys.modules
                if name == "a_conductor" or name.startswith("a_conductor.")]

    saved = {name: sys.modules[name] for name in owned()}
    for name in saved:
        del sys.modules[name]
    try:
        yield
    finally:
        for name in owned():
            del sys.modules[name]
        sys.modules.update(saved)


def test_import_web_api_resolves_the_measured_checkout_first(tmp_path, monkeypatch) -> None:
    foreign = _fake_package(tmp_path / "foreign", "foreign")
    measured = _fake_package(tmp_path / "measured", "measured")
    monkeypatch.setattr(bench, "SOURCE", measured)
    with _fresh_a_conductor():
        monkeypatch.syspath_prepend(str(foreign))
        web_api = bench._import_web_api()
        assert web_api.ORIGIN == "measured"
        assert sys.path[0] == str(measured)


def test_import_web_api_rejects_a_module_from_outside_the_checkout(
        tmp_path, monkeypatch) -> None:
    foreign = _fake_package(tmp_path / "foreign", "foreign")
    monkeypatch.syspath_prepend(str(foreign))
    with _fresh_a_conductor():
        import a_conductor.web_api
        monkeypatch.setattr(bench, "SOURCE", tmp_path / "measured")
        with pytest.raises(bench.MeasuredSourceError, match="measured source tree"):
            bench._import_web_api()


@pytest.mark.skipif(not os.environ.get("A_CONDUCTOR_BENCH_LIVE"),
                    reason="set A_CONDUCTOR_BENCH_LIVE=1 to run against the real app")
def test_live_run_baseline_against_a_hosted_instance(tmp_path) -> None:
    args = bench.parse_args(["--requests", "8", "--concurrency", "2",
                             "--idle-seconds", "0.2", "--samples", "3",
                             "--skip-cold-start", "--out", str(tmp_path)])
    result = bench.run_baseline(args)
    assert set(result) == TOP_LEVEL_KEYS
    assert result["startup_s"] > 0
    assert result["cold_start"] is None
    for path in (bench.SNAPSHOT_PATH, bench.MONITOR_SNAPSHOT_PATH):
        latency = result["latency"][path]
        assert latency["requests"] == 8
        assert latency["errors"] == 0
        assert 0 < latency["p50_ms"] <= latency["p95_ms"] <= latency["max_ms"]
    assert "Bearer " not in json.dumps(result)
    assert bench.write_result(result, tmp_path / "live").is_file()
