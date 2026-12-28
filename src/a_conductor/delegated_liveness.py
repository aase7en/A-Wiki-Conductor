"""WO-A1 (#795): read-only delegated-run liveness deriver for agent-bridge packets.

Classifies packet directories under ``<agent-bridge>/<lane>/tasks/<packet>/`` from file
names only and returns a frozen :class:`DelegatedLivenessResult` holding

* ``census`` -- the existing frozen :class:`DelegatedExecutionCensus` (imported, never
  modified). Every scanned packet is counted exactly once in ``unknown``; the seven other
  fields are always ``0``.
* ``harvest_candidates`` -- a separate, deduplicated, sorted tuple of packets whose top-level
  file names include an allowlisted result file. A candidate is a pointer to what a human or a
  future harvester should verify; it is never added into any census field.

File evidence is deliberately separated from execution state. Per
``docs/agent-collab/EXECUTION_LIVENESS_PROTOCOL.md``, ``INTERRUPTED`` and ``TERMINAL`` require
knowledge (prior executor no longer live; execution finished) that the filesystem cannot
provide, and the idle guard binds ``HARVEST_REQUIRED`` to ``terminal_unharvested > 0``. This
module therefore never derives those states from file names: a result file name points at
what to verify, it is not evidence for the guard to act on.

Enumeration is strict: only directories directly under ``<lane>/tasks/`` are packets; loose
files are ignored; only top-level file names of a packet are inspected (never recursing into
subdirectories such as ``worktree/`` or ``upstream/`` and never following ``.git``). Nothing is
written, nothing is mocked by the module itself, and the real agent-bridge tree is only ever
read.
"""

from __future__ import annotations

import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path

from a_conductor.agent_change_packets import default_agent_bridge_root
from a_conductor.codex_goal_idle_guard import DelegatedExecutionCensus

__all__ = [
    "HarvestCandidate",
    "DelegatedLivenessResult",
    "RESULT_FILE_ALLOWLIST",
    "RESULT_FILE_PATTERN",
    "TASK_FILENAME",
    "CHECKPOINT_FILENAME",
    "REASON_RESULT_CANDIDATE_PRESENT",
    "REASON_RESULT_WITHOUT_PACKET",
    "derive_agent_bridge_liveness",
]

TASK_FILENAME = "task.md"
CHECKPOINT_FILENAME = "checkpoint.md"
RESULT_FILE_ALLOWLIST: tuple[str, ...] = ("result.md", "final-result.md")
RESULT_FILE_PATTERN = re.compile(r"^phase-[a-z]-result\.md$")
LANES_SUBDIR = "tasks"

REASON_RESULT_CANDIDATE_PRESENT = "RESULT_CANDIDATE_PRESENT"
REASON_RESULT_WITHOUT_PACKET = "RESULT_WITHOUT_PACKET"


def _is_result_file(name: str) -> bool:
    return name in RESULT_FILE_ALLOWLIST or RESULT_FILE_PATTERN.match(name) is not None


@dataclass(frozen=True, slots=True)
class HarvestCandidate:
    """A packet whose top-level file names include an allowlisted result file."""

    lane: str
    packet_name: str
    reason: str
    result_files: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DelegatedLivenessResult:
    """Read-only result of one deriver pass over an agent-bridge root.

    The ``__post_init__`` invariant ``len(harvest_candidates) <= census.unknown`` assumes the
    census was produced by :func:`derive_agent_bridge_liveness`, which counts every packet it
    enumerates exactly once in ``unknown``. A census from another producer (for example a
    future runtime that populates ``running``/``terminal``) may legitimately hold candidates
    that are not in ``unknown``; such a caller would need a different result type rather than
    relying on this check.
    """

    census: DelegatedExecutionCensus
    harvest_candidates: tuple[HarvestCandidate, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.census, DelegatedExecutionCensus):
            raise ValueError("census must be a DelegatedExecutionCensus")
        seen: set[tuple[str, str]] = set()
        for candidate in self.harvest_candidates:
            if not isinstance(candidate, HarvestCandidate):
                raise ValueError("harvest_candidates entries must be HarvestCandidate instances")
            key = (candidate.lane, candidate.packet_name)
            if key in seen:
                raise ValueError("harvest_candidates must not contain duplicate (lane, packet)")
            seen.add(key)
        if len(self.harvest_candidates) > self.census.unknown:
            raise ValueError("harvest candidate count must not exceed the packet count")


def _classify_packet(lane: str, packet_dir: Path) -> HarvestCandidate | None:
    """Inspect top-level file names of one packet directory; return a candidate or None."""
    has_task = False
    result_files: list[str] = []
    try:
        with os.scandir(packet_dir) as entries:
            for entry in entries:
                try:
                    if not entry.is_file(follow_symlinks=False):
                        continue
                except OSError:
                    continue
                name = entry.name
                if name == TASK_FILENAME:
                    has_task = True
                elif _is_result_file(name):
                    result_files.append(name)
    except OSError:
        return None
    if not result_files:
        return None
    reason = (
        REASON_RESULT_CANDIDATE_PRESENT if has_task else REASON_RESULT_WITHOUT_PACKET
    )
    return HarvestCandidate(
        lane=lane,
        packet_name=packet_dir.name,
        reason=reason,
        result_files=tuple(sorted(result_files)),
    )


def derive_agent_bridge_liveness(root: Path | None = None) -> DelegatedLivenessResult:
    """Scan ``<root>/<lane>/tasks/<packet>/`` and return census + harvest candidates.

    ``root`` defaults to :func:`default_agent_bridge_root` (honours
    ``A_CONDUCTOR_AGENT_BRIDGE_ROOT``). Lanes without a ``tasks/`` directory are skipped
    silently. A missing root yields an empty result rather than raising.

    Conservation is defined against the packet directories this pass enumerates: a packet
    directory whose contents cannot be listed (``OSError`` from ``scandir``) or that vanishes
    mid-scan is still counted once in ``unknown`` and yields no candidate. Nothing is inferred
    about it.

    Every level (lane, ``tasks``, packet) is admitted only through
    :func:`_is_real_dir_no_reparse`, which rejects directories carrying a visible reparse
    point tag (symlink, junction, other name-surrogate tags) so that a link does not make this
    deriver enumerate outside ``root``. This is a check on the tag that ``os.stat`` reports at
    the moment of inspection; it is not a guarantee against a directory being swapped between
    the check and the subsequent ``scandir``.
    """
    base = default_agent_bridge_root() if root is None else Path(root)
    packet_count = 0
    candidates: list[HarvestCandidate] = []
    for lane_entry in _sorted_entries(base):
        if not _is_real_dir_no_reparse(lane_entry.path):
            continue
        tasks_dir = Path(lane_entry.path) / "tasks"
        if not _is_real_dir_no_reparse(str(tasks_dir)):
            continue
        for packet_entry in _sorted_entries(tasks_dir):
            if not _is_real_dir_no_reparse(packet_entry.path):
                continue
            candidate = _classify_packet(lane_entry.name, Path(packet_entry.path))
            packet_count += 1
            if candidate is not None:
                candidates.append(candidate)
    return DelegatedLivenessResult(
        census=DelegatedExecutionCensus(
            starting=0,
            running=0,
            waiting=0,
            stalled=0,
            terminal_unharvested=0,
            interrupted=0,
            terminal=0,
            unknown=packet_count,
        ),
        harvest_candidates=tuple(sorted(candidates, key=lambda c: (c.lane, c.packet_name))),
    )


def _sorted_entries(directory: Path) -> list[os.DirEntry[str]]:
    try:
        with os.scandir(directory) as it:
            return sorted(it, key=lambda e: e.name)
    except OSError:
        return []


def _is_real_dir_no_reparse(path: str) -> bool:
    """Return True only for a directory that carries no visible reparse-point tag.

    ``os.stat(..., follow_symlinks=False)`` does not follow name-surrogate reparse points
    (symlinks, junctions) but Windows may resolve other reparse-point kinds before returning,
    so this rejects the tags it can see; it is not a claim about every reparse kind and not a
    guarantee against a swap between this check and the next ``scandir``.
    """
    try:
        st = os.stat(path, follow_symlinks=False)
    except OSError:
        return False
    if not stat.S_ISDIR(st.st_mode):
        return False
    return getattr(st, "st_reparse_tag", 0) == 0
