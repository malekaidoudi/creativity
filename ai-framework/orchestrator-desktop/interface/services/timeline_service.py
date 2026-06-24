"""Workflow timeline visualization domain.

Builds the unified timeline (phases + ad-hoc tasks + events + current context).
Implemented as a mixin consumed by OrchestratorInterface; relies on shared
facade state (self._active_project, self._ahwi_manager, self._event_store) and
helpers (self._ok / self._enter_safe_mode / self._check_safe).

LAYER: INTERFACE LAYER
"""
import traceback

from core.status_manager import StatusManager
from core.timeline_engine import TimelineEngine
from interface.phases_parser import PhasesParser
from interface.contracts import ErrorSeverity, OrchestratorError, InterfaceResult
from interface.dtos import TimelineItemDTO_v1


class TimelineMixin:
    """Unified workflow timeline generation."""

    def get_workflow_timeline(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[TimelineItemDTO_v1])

        Returns unified timeline from phases.md, ad-hoc tasks, events, and status.
        UI never computes workflow state — all interpretation lives here.
        """
        if not self._active_project:
            return self._ok([])

        try:
            # Load all data sources
            phases_path = self._active_project.ai_governance_path / "phases.md"
            phases = PhasesParser.parse(phases_path)

            adhoc_tasks = self._ahwi_manager.list_all() if self._ahwi_manager else []
            events = self._event_store.read_all() if self._event_store else []
            status = StatusManager.parse(self._active_project.status_file)

            # Generate unified timeline
            items = TimelineEngine.generate(
                phases=phases,
                adhoc_tasks=adhoc_tasks,
                events=events,
                current_context=status.current_context,
            )

            # Convert to DTOs
            result = [
                TimelineItemDTO_v1(
                    id=item.id,
                    type=item.type,
                    name=item.name,
                    status=item.status,
                    priority=item.priority,
                    origin=item.origin,
                    creator=item.creator,
                    parent_id=item.parent_id,
                    linked_task=item.linked_task,
                    is_nested=item.is_nested,
                )
                for item in items
            ]
            return self._ok(result)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "TIMELINE_FAILURE", f"get_workflow_timeline failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()
