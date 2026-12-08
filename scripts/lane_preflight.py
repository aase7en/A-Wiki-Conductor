"""Deterministic lane-packet preflight (WO-P1-806 deliverable 1).

Usage: python scripts/lane_preflight.py --attempt-dir DIR [--worktree DIR] --expected-head SHA

A lane packet is an attempt directory that holds scope.json (the exact-path
permission manifest) and objective.txt (the instruction that names every
manifest path). Checks, with no model inference:
  1. worktree HEAD equals the expected head and no tracked file is modified
  2. every READ path and every pre-existing EDIT path exists on disk and, when
     tracked, its git blob equals the blob at HEAD
  3. every absolute path named in objective.txt is a manifest path named exactly
     once (the working directory itself may be named once), and every manifest
     path is named in the objective
  4. scope.json parses; "*":"deny" is the first rule of read/edit; every manifest
     path is a verbatim allow key; every EDIT path is also readable; shell, task,
     skill, network and recall are denied; goal and goal_report are allowed
Exit 0 only when all checks pass. The script never writes, deletes or changes
anything.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

ABSOLUTE_PATH = re.compile(r"(?<![\w.:/])(?:/[^\s)\"'`<>*,;]+|[A-Za-z]:[\\/][^\s)\"'`<>*,;]+)")
CATCH_ALL = "*"
RULE_TOOLS = ("read", "edit")
DENIED_TOOLS = (
    "bash",
    "task",
    "skill",
    "websearch",
    "webfetch",
    "external_directory",
    "kilo_local_recall",
)
ALLOWED_TOOLS = ("goal", "goal_report")
NEW_FILE = "(new file)"
CHECK_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    subprocess.CalledProcessError,
)


def _git_env() -> dict[str, str]:
    """Return the environment for a read-only git call: no optional index locks."""
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def git(worktree: Path, *args: str) -> str:
    """Run git -C <worktree> and return stdout without surrounding whitespace."""
    result = subprocess.run(
        ["git", "-C", str(worktree), *args],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=_git_env(),
    )
    return result.stdout.strip()


def is_tracked(worktree: Path, rel: str) -> bool:
    """Return whether rel exists in the HEAD tree."""
    try:
        git(worktree, "cat-file", "-e", f"HEAD:{rel}")
    except subprocess.CalledProcessError:
        return False
    return True


def check_identity(worktree: Path, expected_head: str) -> list[str]:
    """Return failures for a wrong HEAD and for modified tracked files."""
    failures: list[str] = []
    head = git(worktree, "rev-parse", "HEAD")
    if head != expected_head:
        failures.append(f"HEAD {head} != expected {expected_head}")
    status_lines = git(worktree, "status", "--porcelain").splitlines()
    tracked_changes = [line for line in status_lines if not line.startswith("??")]
    if tracked_changes:
        failures.append(f"tracked changes in lane worktree: {tracked_changes}")
    return failures


def check_scope(scope: dict) -> tuple[list[str], list[str], list[str]]:
    """Return (failures, read_paths, edit_paths); the catch-all rule is left out."""
    failures: list[str] = []
    perm = scope["agent"]["code"]["permission"]
    for tool in RULE_TOOLS:
        rules = perm[tool]
        keys = list(rules.keys())
        if not keys or keys[0] != CATCH_ALL:
            failures.append(f"{tool}: first rule is not the catch-all: {keys[:3]}")
        if rules.get(CATCH_ALL) != "deny":
            failures.append(f"{tool}: catch-all is not deny")
        if keys.count(CATCH_ALL) != 1:
            failures.append(f"{tool}: catch-all appears {keys.count(CATCH_ALL)} times")
        for key, value in rules.items():
            if key != CATCH_ALL and value != "allow":
                failures.append(f"{tool}: non-catch-all rule is not an allow: {key}")
    for tool in DENIED_TOOLS:
        if perm.get(tool) != "deny":
            failures.append(f"{tool} is not denied")
    for tool in ALLOWED_TOOLS:
        if perm.get(tool) != "allow":
            failures.append(f"{tool} is not allowed")
    read_paths = [key for key in perm["read"] if key != CATCH_ALL]
    edit_paths = [key for key in perm["edit"] if key != CATCH_ALL]
    for rel in sorted(set(edit_paths) - set(read_paths)):
        failures.append(f"EDIT path is not readable: {rel}")
    return failures, read_paths, edit_paths


def check_files(
    worktree: Path, read_paths: list[str], edit_paths: list[str]
) -> tuple[list[str], dict[str, str]]:
    """Return (failures, blobs) for the manifest paths on disk versus HEAD."""
    failures: list[str] = []
    blobs: dict[str, str] = {}
    edit_set = set(edit_paths)
    for rel in sorted(read_paths):
        disk = worktree / rel
        if not disk.is_file():
            if rel in edit_set:
                continue
            failures.append(f"READ path missing on disk: {rel}")
            continue
        on_disk = git(worktree, "hash-object", str(disk))
        blobs[rel] = on_disk
        if is_tracked(worktree, rel):
            at_head = git(worktree, "rev-parse", f"HEAD:{rel}")
            if on_disk != at_head:
                failures.append(
                    f"READ path differs from HEAD: {rel} ({on_disk[:8]} vs {at_head[:8]})"
                )
        elif not rel.startswith("runs/"):
            failures.append(f"READ path is neither tracked nor an ignored runs/ input: {rel}")
    for rel in sorted(edit_paths):
        disk = worktree / rel
        if disk.is_file():
            if is_tracked(worktree, rel) and blobs.get(rel) is not None:
                continue
            if not rel.startswith("runs/"):
                failures.append(f"EDIT path is neither tracked nor an ignored runs/ file: {rel}")
        else:
            if not disk.parent.is_dir():
                failures.append(f"EDIT path parent directory missing: {rel}")
            blobs.setdefault(rel, NEW_FILE)
    return failures, blobs


def _manifest_key(abs_path: str, worktree: Path) -> str | None:
    """Map an absolute path to its manifest key, "." for the worktree, None if outside it."""
    try:
        rel = os.path.relpath(abs_path, worktree).replace("\\", "/")
    except ValueError:
        return None
    if rel == ".":
        return "."
    if os.path.isabs(rel) or rel == ".." or rel.startswith("../"):
        return None
    return rel


def check_objective(
    attempt_dir: Path, worktree: Path, manifest: set[str]
) -> tuple[list[str], dict[str, int]]:
    """Return (failures, named_counts) for the absolute paths the objective names."""
    failures: list[str] = []
    named_counts: dict[str, int] = {}
    objective = (attempt_dir / "objective.txt").read_text(encoding="utf-8")
    for abs_path in ABSOLUTE_PATH.findall(objective):
        named_counts[abs_path] = named_counts.get(abs_path, 0) + 1
    named_keys: set[str] = set()
    for abs_path, count in named_counts.items():
        rel = _manifest_key(abs_path, worktree)
        if rel is None or (rel != "." and rel not in manifest):
            failures.append(f"objective names a non-manifest path: {abs_path}")
            continue
        if rel == ".":
            if count != 1:
                failures.append(
                    f"objective names the working directory {count} times (expected once)"
                )
        elif count != 1:
            failures.append(f"objective names {rel} {count} times (expected once)")
        named_keys.add(rel)
    for rel in sorted(manifest):
        if rel not in named_keys:
            failures.append(f"manifest path not named in objective: {rel}")
    return failures, named_counts


@dataclass
class PreflightReport:
    """Everything the preflight observed about one packet."""

    worktree: Path
    head: str
    shallow: bool
    read_paths: list[str]
    edit_paths: list[str]
    named_counts: dict[str, int]
    blobs: dict[str, str]
    failures: list[str]

    def passed(self) -> bool:
        """Return True when no check failed."""
        return not self.failures


def run_preflight(attempt_dir: Path, worktree: Path, expected_head: str) -> PreflightReport:
    """Run every check and return the report; a broken packet fails closed, never raises."""
    attempt_dir = Path(attempt_dir).resolve()
    worktree = Path(worktree).resolve()
    read_paths: list[str] = []
    edit_paths: list[str] = []
    blobs: dict[str, str] = {}
    named_counts: dict[str, int] = {}
    head = ""
    shallow = False
    failures: list[str] = []
    try:
        head = git(worktree, "rev-parse", "HEAD")
        shallow = git(worktree, "rev-parse", "--is-shallow-repository") == "true"
        failures.extend(check_identity(worktree, expected_head))
    except CHECK_ERRORS as exc:
        failures.append(f"repository identity could not be checked: {exc}")
    try:
        scope = json.loads((attempt_dir / "scope.json").read_text(encoding="utf-8"))
        scope_failures, read_paths, edit_paths = check_scope(scope)
        failures.extend(scope_failures)
    except CHECK_ERRORS as exc:
        failures.append(f"scope.json could not be checked: {exc}")
        return PreflightReport(
            worktree, head, shallow, read_paths, edit_paths, named_counts, blobs, failures
        )
    try:
        file_failures, blobs = check_files(worktree, read_paths, edit_paths)
        failures.extend(file_failures)
    except CHECK_ERRORS as exc:
        failures.append(f"manifest files could not be checked: {exc}")
    try:
        manifest = set(read_paths) | set(edit_paths)
        objective_failures, named_counts = check_objective(attempt_dir, worktree, manifest)
        failures.extend(objective_failures)
    except CHECK_ERRORS as exc:
        failures.append(f"objective.txt could not be checked: {exc}")
    return PreflightReport(
        worktree, head, shallow, read_paths, edit_paths, named_counts, blobs, failures
    )


def format_report(report: PreflightReport) -> str:
    """Return the report text: header, manifest line, blob lines, then the verdict."""
    shallow = "true" if report.shallow else "false"
    lines = [
        f"worktree {report.worktree.name} HEAD {report.head[:12]} shallow={shallow}",
        f"manifest: {len(report.read_paths)} READ, {len(report.edit_paths)} EDIT, "
        f"objective names {len(report.named_counts)} paths",
    ]
    for rel, blob in report.blobs.items():
        lines.append(f"  {blob[:40]:42} {rel}")
    if report.failures:
        lines.append("PREFLIGHT FAIL")
        lines.extend(f"  - {item}" for item in report.failures)
    else:
        lines.append("PREFLIGHT PASS")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Print the report; return 0 when it passed and 1 otherwise; never raises."""
    parser = argparse.ArgumentParser(description="Deterministic lane-packet preflight.")
    parser.add_argument(
        "--attempt-dir",
        required=True,
        type=Path,
        help="attempt directory holding scope.json and objective.txt",
    )
    parser.add_argument(
        "--worktree",
        type=Path,
        default=Path.cwd(),
        help="lane worktree; default: the current directory",
    )
    parser.add_argument(
        "--expected-head",
        required=True,
        help="HEAD commit the lane worktree must have",
    )
    args = parser.parse_args(argv)
    worktree = Path(args.worktree).resolve()
    try:
        report = run_preflight(args.attempt_dir, worktree, args.expected_head)
    except Exception as exc:
        failures = [f"preflight could not run: {exc}"]
        report = PreflightReport(worktree, "", False, [], [], {}, {}, failures)
    print(format_report(report))
    return 0 if report.passed() else 1


if __name__ == "__main__":
    raise SystemExit(main())
