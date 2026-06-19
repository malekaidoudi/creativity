"""Recovery Manager — detects and repairs incomplete transactions.

LAYER: SYSTEM LAYER
RULES:
- Run on project startup before any mutations.
- Detect stale locks and orphaned temp files.
- Verify timeline event consistency.
- Log all recovery actions.
"""
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RecoveryReport:
    """Report of recovery actions taken."""
    stale_locks_cleared: int = 0
    temp_files_cleaned: int = 0
    timeline_corruption_detected: bool = False
    corrupted_event_lines: List[int] = field(default_factory=list)
    actions_taken: List[str] = field(default_factory=list)

    @property
    def had_issues(self) -> bool:
        return (
            self.stale_locks_cleared > 0
            or self.temp_files_cleaned > 0
            or self.timeline_corruption_detected
        )


class RecoveryManager:
    """Handles crash recovery for a project's governance directory."""

    TEMP_FILE_PATTERNS = [".*.tmp", "*.tmp"]
    LOCK_FILE = "workflow.lock"

    def __init__(self, governance_dir: Path):
        self._dir = governance_dir
        self._lock_path = governance_dir / self.LOCK_FILE

    def run_recovery(self) -> RecoveryReport:
        """Run full recovery check and repair.

        Should be called on project load, before any mutations.
        """
        report = RecoveryReport()

        # 1. Clear stale locks
        stale = self._check_stale_lock()
        if stale:
            self._clear_stale_lock()
            report.stale_locks_cleared = 1
            report.actions_taken.append(f"Cleared stale lock: {stale}")

        # 2. Clean temp files
        temp_cleaned = self._clean_temp_files()
        report.temp_files_cleaned = temp_cleaned
        if temp_cleaned > 0:
            report.actions_taken.append(f"Cleaned {temp_cleaned} orphaned temp files")

        # 3. Check timeline integrity
        timeline_result = self._check_timeline_integrity()
        if timeline_result:
            report.timeline_corruption_detected = True
            report.corrupted_event_lines = timeline_result
            report.actions_taken.append(
                f"Timeline corruption detected at lines: {timeline_result}"
            )

        if report.had_issues:
            logger.warning(f"Recovery completed with issues: {report.actions_taken}")
        else:
            logger.debug("Recovery check passed, no issues found")

        return report

    def _check_stale_lock(self) -> Optional[str]:
        """Check for stale workflow lock."""
        if not self._lock_path.exists():
            return None

        try:
            import json
            import time

            data = json.loads(self._lock_path.read_text())
            expires_at = data.get("expires_at", 0)

            if time.time() >= expires_at:
                owner = data.get("owner", "unknown")
                operation = data.get("operation", "unknown")
                return f"owner={owner}, operation={operation}"
        except Exception as e:
            logger.error(f"Failed to read lock file: {e}")
            return "corrupted lock file"

        return None

    def _clear_stale_lock(self) -> None:
        """Remove stale lock file."""
        try:
            self._lock_path.unlink()
            logger.info("Cleared stale workflow lock")
        except OSError as e:
            logger.error(f"Failed to clear stale lock: {e}")

    def _clean_temp_files(self) -> int:
        """Clean orphaned temp files from atomic writes."""
        cleaned = 0

        # Check governance dir and subdirs
        for pattern in self.TEMP_FILE_PATTERNS:
            for tmp_file in self._dir.rglob(pattern):
                if tmp_file.is_file():
                    try:
                        tmp_file.unlink()
                        cleaned += 1
                        logger.info(f"Cleaned orphaned temp file: {tmp_file.name}")
                    except OSError as e:
                        logger.error(f"Failed to clean temp file {tmp_file}: {e}")

        return cleaned

    def _check_timeline_integrity(self) -> List[int]:
        """Check timeline-events.jsonl for corruption.

        Returns list of corrupted line numbers.
        """
        timeline_path = self._dir / "timeline-events.jsonl"
        if not timeline_path.exists():
            return []

        corrupted = []
        try:
            import json

            with open(timeline_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, start=1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        json.loads(line)
                    except json.JSONDecodeError:
                        corrupted.append(line_num)

        except Exception as e:
            logger.error(f"Failed to check timeline integrity: {e}")

        return corrupted

    def verify_snapshot_integrity(self, snapshot_id: str) -> bool:
        """Verify a snapshot file is valid JSON."""
        snapshot_path = self._dir / "snapshots" / f"{snapshot_id}.json"
        if not snapshot_path.exists():
            return False

        try:
            import json
            json.loads(snapshot_path.read_text())
            return True
        except Exception:
            return False
