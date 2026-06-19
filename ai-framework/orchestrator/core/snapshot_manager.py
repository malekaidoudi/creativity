"""Snapshot manager — creates rollback points before risky operations.

LAYER: SYSTEM LAYER
RULES:
- Snapshot before any high-risk mutation.
- Snapshots contain full recovery state.
- Automatic cleanup of old snapshots.
- All writes use AtomicWriter for crash safety.
- Retention count comes from workflow.yaml config.
"""
import json
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any
from orchestrator.core.atomic_writer import AtomicWriter
from orchestrator.core.workflow_settings import WorkflowSettingsManager


@dataclass
class Snapshot:
    id: str
    timestamp: str
    trigger: str
    status: dict[str, Any]
    active_ahwi: list[str]
    last_event_index: int
    workflow_version: str
    agents: dict[str, Any]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "trigger": self.trigger,
            "status": self.status,
            "active_ahwi": self.active_ahwi,
            "last_event_index": self.last_event_index,
            "workflow_version": self.workflow_version,
            "agents": self.agents,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Snapshot":
        return cls(
            id=data["id"],
            timestamp=data["timestamp"],
            trigger=data["trigger"],
            status=data["status"],
            active_ahwi=data.get("active_ahwi", []),
            last_event_index=data["last_event_index"],
            workflow_version=data["workflow_version"],
            agents=data.get("agents", {}),
        )


class SnapshotManager:
    """Manages ai-governance/snapshots/"""

    DIRNAME = "snapshots"
    PREFIX = "snapshot-"

    def __init__(self, governance_dir: Path):
        self._dir = governance_dir / self.DIRNAME
        self._dir.mkdir(parents=True, exist_ok=True)

    def create(
        self,
        trigger: str,
        status: dict[str, Any],
        active_ahwi: list[str],
        last_event_index: int,
        workflow_version: str,
        agents: dict[str, Any],
    ) -> Snapshot:
        """Create a new snapshot before a risky operation."""
        ts = datetime.utcnow().strftime("%Y-%m-%d-%H-%M-%S")
        snapshot = Snapshot(
            id=f"{self.PREFIX}{ts}",
            timestamp=datetime.utcnow().isoformat() + "Z",
            trigger=trigger,
            status=status,
            active_ahwi=active_ahwi,
            last_event_index=last_event_index,
            workflow_version=workflow_version,
            agents=agents,
        )
        path = self._dir / f"{snapshot.id}.json"
        AtomicWriter.write_json(path, snapshot.to_dict())
        self._cleanup_old_snapshots()
        return snapshot

    def list_snapshots(self) -> list[Snapshot]:
        """List all available snapshots, newest first."""
        snapshots = []
        for path in sorted(self._dir.glob(f"{self.PREFIX}*.json"), reverse=True):
            try:
                data = json.loads(path.read_text())
                snapshots.append(Snapshot.from_dict(data))
            except Exception:
                continue
        return snapshots

    def restore(self, snapshot_id: str) -> Optional[Snapshot]:
        """Load a snapshot by ID for restoration with validation.

        Returns the snapshot data if valid and can be restored.
        Does NOT perform the actual state restoration - caller handles that.
        """
        path = self._dir / f"{snapshot_id}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            snapshot = Snapshot.from_dict(data)

            # Validate required fields
            if not self._validate_snapshot(snapshot):
                return None

            return snapshot
        except Exception:
            return None

    def _validate_snapshot(self, snapshot: Snapshot) -> bool:
        """Validate snapshot has required fields for restoration."""
        if not snapshot.id or not snapshot.timestamp:
            return False
        if not isinstance(snapshot.status, dict):
            return False
        # Must have at least phase and current_context
        if "phase" not in snapshot.status:
            return False
        if "current_context" not in snapshot.status:
            return False
        return True

    def create_pre_restore_snapshot(self, restore_target: str) -> Optional[Snapshot]:
        """Create a safety snapshot before restoring another.

        This allows rollback if restore fails.
        """
        from orchestrator.core.status_manager import StatusManager
        from pathlib import Path

        # Read current status from governance dir parent (project root)
        project_root = self._dir.parent
        status_path = project_root / "ai-governance" / "status.md"

        if not status_path.exists():
            return None

        try:
            status = StatusManager.parse(status_path)
            return self.create(
                trigger=f"PRE_RESTORE:{restore_target}",
                status={
                    "phase": status.phase,
                    "workflow_step": status.workflow_step,
                    "current_context": status.current_context,
                    "validation_state": status.validation_state,
                },
                active_ahwi=[],
                last_event_index=-1,
                workflow_version="3.0",
                agents={},
            )
        except Exception:
            return None

    def delete(self, snapshot_id: str) -> bool:
        """Delete a snapshot by ID."""
        path = self._dir / f"{snapshot_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def _cleanup_old_snapshots(self) -> None:
        """Keep only the N most recent snapshots (from workflow.yaml)."""
        retention = WorkflowSettingsManager().config.snapshots.retention_count
        all_paths = sorted(self._dir.glob(f"{self.PREFIX}*.json"), reverse=True)
        for old_path in all_paths[retention:]:
            old_path.unlink()
