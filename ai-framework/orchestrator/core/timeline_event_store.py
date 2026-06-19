"""Timeline event store — append-only journal.

LAYER: SYSTEM LAYER
RULES:
- Every workflow mutation appends one line.
- Never truncate, never rewrite, never delete.
- File locking on append to prevent corruption.
- Uses cross-platform locking (fcntl on POSIX, msvcrt on Windows).
"""
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from orchestrator.models.timeline_event import TimelineEvent

logger = logging.getLogger(__name__)

# Cross-platform file locking
if sys.platform == "win32":
    import msvcrt

    def _lock_file(f):
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)

    def _unlock_file(f):
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _lock_file(f):
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)

    def _unlock_file(f):
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@dataclass
class TimelineReadResult:
    """Result of reading timeline events with corruption tracking."""
    events: list[TimelineEvent] = field(default_factory=list)
    corrupted_lines: list[int] = field(default_factory=list)
    corruption_errors: list[str] = field(default_factory=list)

    @property
    def has_corruption(self) -> bool:
        return len(self.corrupted_lines) > 0


class TimelineEventStore:
    """Manages ai-governance/timeline-events.jsonl"""

    FILENAME = "timeline-events.jsonl"

    def __init__(self, governance_dir: Path):
        self._path = governance_dir / self.FILENAME
        self._last_read_result: Optional[TimelineReadResult] = None

    def append(self, event: TimelineEvent) -> None:
        """Append a single event to the journal with file locking.

        Sequence:
        1. Acquire exclusive lock
        2. Append JSON line
        3. Flush to OS
        4. fsync to disk
        5. Release lock
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "a", encoding="utf-8") as f:
            try:
                _lock_file(f)
                f.write(event.to_json() + "\n")
                f.flush()
                os.fsync(f.fileno())
            finally:
                _unlock_file(f)

    def read_all(self) -> list[TimelineEvent]:
        """Read all events in chronological order.

        Corrupted lines are logged and tracked but do not stop reading.
        Use get_last_read_result() to check for corruption after calling this.
        """
        result = self._read_with_validation()
        self._last_read_result = result
        return result.events

    def read_all_with_validation(self) -> TimelineReadResult:
        """Read all events and return full validation result."""
        result = self._read_with_validation()
        self._last_read_result = result
        return result

    def _read_with_validation(self) -> TimelineReadResult:
        """Internal: read events with corruption tracking."""
        result = TimelineReadResult()

        if not self._path.exists():
            return result

        with open(self._path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    event = TimelineEvent.from_json(line)
                    result.events.append(event)
                except Exception as e:
                    error_msg = f"Line {line_num}: {type(e).__name__}: {e}"
                    result.corrupted_lines.append(line_num)
                    result.corruption_errors.append(error_msg)
                    logger.warning(f"Corrupted timeline event at line {line_num}: {e}")
                    logger.warning(f"  Content: {line[:100]}{'...' if len(line) > 100 else ''}")

        if result.has_corruption:
            logger.error(
                f"Timeline contains {len(result.corrupted_lines)} corrupted events. "
                f"Lines: {result.corrupted_lines}"
            )

        return result

    def get_last_read_result(self) -> Optional[TimelineReadResult]:
        """Return the result of the last read_all() call."""
        return self._last_read_result

    def read_from_index(self, start_index: int) -> list[TimelineEvent]:
        """Read events starting from a specific index."""
        all_events = self.read_all()
        return all_events[start_index:]

    def get_last_event_index(self) -> int:
        """Return the index of the last event (0-based, -1 if empty)."""
        return len(self.read_all()) - 1

    def has_event(self, event_type: str, task_id: str) -> bool:
        """Check if a specific event exists for a task."""
        for ev in self.read_all():
            if ev.event_type == event_type and ev.task_id == task_id:
                return True
        return False

    def get_events_for_task(self, task_id: str) -> list[TimelineEvent]:
        """Get all events related to a specific task."""
        return [ev for ev in self.read_all() if ev.task_id == task_id]

    def initialize(self) -> None:
        """Create empty file if it doesn't exist."""
        if not self._path.exists():
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text("")
