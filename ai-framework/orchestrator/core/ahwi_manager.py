"""Ad-Hoc Work Item (AHWI) manager.

LAYER: SYSTEM LAYER
RULES:
- All AHWI files live in ai-governance/ad-hoc/
- AHWI ID is sequential per project (AHWI-001, AHWI-002...)
- Resume logic: parent_context > linked_task > IDLE
- All writes use AtomicWriter for crash safety
- Status transitions are enforced via workflow.yaml rules
"""
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple
from orchestrator.models.adhoc_task import AdHocTask
from orchestrator.core.atomic_writer import AtomicWriter
from orchestrator.core.workflow_settings import WorkflowSettingsManager

logger = logging.getLogger(__name__)


class AHWIManager:
    """Manages ai-governance/ad-hoc/ directory."""

    DIRNAME = "ad-hoc"
    PREFIX = "AHWI-"

    def __init__(self, governance_dir: Path):
        self._dir = governance_dir / self.DIRNAME
        self._dir.mkdir(parents=True, exist_ok=True)

    def list_all(self) -> list[AdHocTask]:
        """List all AHWI files, sorted by ID."""
        tasks = []
        for path in sorted(self._dir.glob(f"{self.PREFIX}*.md")):
            try:
                ahwi = AdHocTask.from_markdown(path.read_text(), path.stem)
                tasks.append(ahwi)
            except Exception:
                continue
        return tasks

    def get_active(self) -> list[AdHocTask]:
        """Return AHWI with status != COMPLETED and != CANCELLED."""
        return [t for t in self.list_all() if t.status not in ("COMPLETED", "CANCELLED")]

    def get_by_id(self, ahwi_id: str) -> Optional[AdHocTask]:
        """Load a specific AHWI by ID."""
        path = self._dir / f"{ahwi_id}.md"
        if not path.exists():
            return None
        try:
            return AdHocTask.from_markdown(path.read_text(), ahwi_id)
        except Exception:
            return None

    def create(
        self,
        creator: str,
        reason: str,
        expected_impact: str,
        priority: str = "MEDIUM",
        linked_task: str = "",
        parent_context: str = "",
        custom_prompt: str = "",
    ) -> AdHocTask:
        """Create a new AHWI file."""
        next_id = self._get_next_id()
        ahwi = AdHocTask(
            id=next_id,
            creator=creator,
            created_at=datetime.utcnow().isoformat() + "Z",
            priority=priority,
            reason=reason,
            expected_impact=expected_impact,
            status="OPEN",
            resolution="",
            linked_task=linked_task,
            parent_context=parent_context,
            custom_prompt=custom_prompt,
        )
        path = self._dir / f"{next_id}.md"
        AtomicWriter.write_text(path, ahwi.to_markdown())
        return ahwi

    def update_status(
        self, ahwi_id: str, new_status: str, resolution: str = ""
    ) -> Tuple[Optional[AdHocTask], Optional[str]]:
        """Update AHWI status and optionally resolution.

        Returns (AdHocTask, None) on success, or (None, error_message) on failure.
        Status transitions are validated against workflow.yaml rules.
        """
        ahwi = self.get_by_id(ahwi_id)
        if not ahwi:
            return None, f"AHWI {ahwi_id} not found"

        # Validate state transition
        settings = WorkflowSettingsManager()
        if not settings.is_transition_allowed(ahwi.status, new_status):
            error = f"Invalid transition: {ahwi.status} -> {new_status}"
            logger.warning(f"AHWI {ahwi_id}: {error}")
            return None, error

        ahwi.status = new_status
        if resolution:
            ahwi.resolution = resolution
        path = self._dir / f"{ahwi_id}.md"
        AtomicWriter.write_text(path, ahwi.to_markdown())
        return ahwi, None

    def update_status_unchecked(
        self, ahwi_id: str, new_status: str, resolution: str = ""
    ) -> Optional[AdHocTask]:
        """Update AHWI status without transition validation (for migrations/recovery)."""
        ahwi = self.get_by_id(ahwi_id)
        if not ahwi:
            return None
        ahwi.status = new_status
        if resolution:
            ahwi.resolution = resolution
        path = self._dir / f"{ahwi_id}.md"
        AtomicWriter.write_text(path, ahwi.to_markdown())
        return ahwi

    def _get_next_id(self) -> str:
        """Generate next sequential AHWI ID."""
        existing = sorted(self._dir.glob(f"{self.PREFIX}*.md"))
        if not existing:
            return f"{self.PREFIX}001"
        last = existing[-1].stem
        try:
            num = int(last.replace(self.PREFIX, ""))
            return f"{self.PREFIX}{num + 1:03d}"
        except ValueError:
            return f"{self.PREFIX}001"
