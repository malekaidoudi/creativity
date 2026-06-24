"""Governance snapshot domain.

Create / restore / list governance snapshots for rollback before risky
operations. Implemented as a mixin consumed by OrchestratorInterface; relies on
shared facade state (self._active_project, self._snapshot_manager,
self._ahwi_manager, self._event_store) and helpers (self._ok / self._err).

LAYER: INTERFACE LAYER
"""
from core.status_manager import StatusManager
from models.status import ValidationState
from models.timeline_event import TimelineEvent
from interface.contracts import ErrorSeverity, InterfaceResult
from interface.dtos import SnapshotDTO_v1


class SnapshotMixin:
    """Governance snapshot create/restore/list operations."""

    def create_snapshot(self, trigger_reason: str) -> InterfaceResult:
        """SCHEMA: (trigger_reason) -> InterfaceResult(data: SnapshotDTO_v1)

        Creates a governance snapshot before risky operations.
        """
        if not self._active_project or not self._snapshot_manager:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            status = StatusManager.parse(self._active_project.status_file)
            active_ahwi = [t.id for t in self._ahwi_manager.get_active()] if self._ahwi_manager else []
            last_index = self._event_store.get_last_event_index() if self._event_store else -1
            snapshot = self._snapshot_manager.create(
                trigger=trigger_reason,
                status={
                    "phase": status.phase,
                    "workflow_step": status.workflow_step,
                    "current_context": status.current_context,
                    "validation_state": status.validation_state,
                },
                active_ahwi=active_ahwi,
                last_event_index=last_index,
                workflow_version="3.0",
                agents={},
            )
            self._event_store.append(TimelineEvent.create(
                event_type="SNAPSHOT_CREATED", task_id=snapshot.id, origin="SYSTEM",
                details={"trigger": trigger_reason},
            ))
            return self._ok(SnapshotDTO_v1(
                id=snapshot.id, timestamp=snapshot.timestamp, trigger=snapshot.trigger,
            ))
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def restore_snapshot(self, snapshot_id: str) -> InterfaceResult:
        """SCHEMA: (snapshot_id) -> InterfaceResult(data: None)

        Restores project state from a snapshot.
        """
        if not self._active_project or not self._snapshot_manager:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            snapshot = self._snapshot_manager.restore(snapshot_id)
            if not snapshot:
                return self._err("SNAPSHOT_NOT_FOUND", f"Snapshot {snapshot_id} not found", ErrorSeverity.WARNING)
            status = StatusManager.parse(self._active_project.status_file)
            status.phase = snapshot.status.get("phase", "init")
            status.workflow_step = snapshot.status.get("workflow_step", "")
            status.current_context = snapshot.status.get("current_context", {"type": "IDLE", "id": ""})
            status.validation_state = snapshot.status.get("validation_state", ValidationState.PENDING)
            self._write_status(status)
            return self._ok(None)
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def list_snapshots(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[SnapshotDTO_v1])"""
        if not self._active_project or not self._snapshot_manager:
            return self._ok([])
        try:
            snapshots = self._snapshot_manager.list_snapshots()
            result = [SnapshotDTO_v1(id=s.id, timestamp=s.timestamp, trigger=s.trigger) for s in snapshots]
            return self._ok(result)
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)
