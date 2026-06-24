"""Ad-Hoc Work Items (AHWI) domain.

Create / complete / cancel / list ad-hoc tasks, including workflow-lock handling
and resume-stack context restoration. Implemented as a mixin consumed by
OrchestratorInterface; relies on shared facade state (self._active_project,
self._ahwi_manager, self._event_store, self._lock_manager, self._safe_mode) and
helpers (self._ok / self._err / self._enter_safe_mode / self._check_safe).

LAYER: INTERFACE LAYER
"""
import traceback

from core.status_manager import StatusManager
from core.project_metadata import ProjectMetadataManager
from models.timeline_event import TimelineEvent
from interface.contracts import ErrorSeverity, OrchestratorError, InterfaceResult
from interface.dtos import AdHocTaskDTO_v1, ResumeContextDTO_v1


class AHWIMixin:
    """Ad-Hoc Work Item lifecycle operations."""

    def create_ad_hoc_task(
        self,
        creator: str,
        reason: str,
        expected_impact: str,
        priority: str = "MEDIUM",
        linked_task: str = "",
        parent_context: str = "",
        custom_prompt: str = "",
    ) -> InterfaceResult:
        """SCHEMA: (...) -> InterfaceResult(data: AdHocTaskDTO_v1)

        Creates an AHWI, appends event, updates status checkpoint.
        Acquires workflow lock automatically.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        if self._safe_mode:
            return self._check_safe()
        try:
            if self._lock_manager and not self._lock_manager.acquire("orchestrator", "create_ad_hoc_task"):
                owner = self._lock_manager.get_owner() or "unknown"
                return self._err("LOCKED", f"Project locked by {owner}", ErrorSeverity.WARNING)
            ahwi = self._ahwi_manager.create(
                creator=creator, reason=reason, expected_impact=expected_impact,
                priority=priority, linked_task=linked_task, parent_context=parent_context,
                custom_prompt=custom_prompt,
            )
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_CREATED", task_id=ahwi.id, origin="AD_HOC",
                details={"reason": reason, "linked_task": linked_task, "priority": priority},
            ))
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context("AD_HOC_TASK", ahwi.id)
            self._write_status(status)
            ProjectMetadataManager.update_checkpoint(
                self._active_project.root_path, "AD_HOC_TASK", ahwi.id,
            )
            if self._lock_manager:
                self._lock_manager.release()
            return self._ok(AdHocTaskDTO_v1(
                id=ahwi.id, creator=ahwi.creator, created_at=ahwi.created_at,
                priority=ahwi.priority, status=ahwi.status, reason=ahwi.reason,
                expected_impact=ahwi.expected_impact, linked_task=ahwi.linked_task,
                parent_context=ahwi.parent_context, is_nested=ahwi.is_nested(),
                custom_prompt=ahwi.custom_prompt,
            ))
        except Exception as e:
            if self._lock_manager:
                self._lock_manager.release()
            self._enter_safe_mode(OrchestratorError(
                "AHWI_FAILURE", f"create_ad_hoc_task failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def complete_ad_hoc_task(self, ahwi_id: str, resolution: str) -> InterfaceResult:
        """SCHEMA: (ahwi_id, resolution) -> InterfaceResult(data: ResumeContextDTO_v1)

        Completes AHWI, restores previous context via resume stack logic.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        if self._safe_mode:
            return self._check_safe()
        try:
            if self._lock_manager and not self._lock_manager.acquire("orchestrator", "complete_ad_hoc_task"):
                owner = self._lock_manager.get_owner() or "unknown"
                return self._err("LOCKED", f"Project locked by {owner}", ErrorSeverity.WARNING)
            ahwi = self._ahwi_manager.get_by_id(ahwi_id)
            if not ahwi:
                if self._lock_manager:
                    self._lock_manager.release()
                return self._err("AHWI_NOT_FOUND", f"AHWI {ahwi_id} not found", ErrorSeverity.WARNING)
            updated_ahwi, error = self._ahwi_manager.update_status(ahwi_id, "COMPLETED", resolution)
            if error:
                if self._lock_manager:
                    self._lock_manager.release()
                return self._err("AHWI_TRANSITION_INVALID", error, ErrorSeverity.WARNING)
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_COMPLETED", task_id=ahwi_id, origin="AD_HOC",
                details={"resolution": resolution},
            ))
            resume_target = ahwi.get_resume_target()
            resumed_id = resume_target.get("id", "")
            resumed_type = resume_target.get("type", "IDLE")
            self._event_store.append(TimelineEvent.create(
                event_type="TASK_RESUMED", task_id=resumed_id or "IDLE", origin=resumed_type,
                details={"from_ahwi": ahwi_id},
            ))
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context(resumed_type, resumed_id)
            self._write_status(status)
            ProjectMetadataManager.update_checkpoint(
                self._active_project.root_path, resumed_type, resumed_id,
            )
            if self._lock_manager:
                self._lock_manager.release()
            return self._ok(ResumeContextDTO_v1(
                project_name=self._active_project_name,
                current_context_type=resumed_type,
                current_context_id=resumed_id,
                next_action=status.next_action.get("prompt", ""),
                pending_agent="",
                last_checkpoint=status.current_context.get("id", ""),
                active_adhoc_count=len(self._ahwi_manager.get_active()),
            ))
        except Exception as e:
            if self._lock_manager:
                self._lock_manager.release()
            self._enter_safe_mode(OrchestratorError(
                "AHWI_FAILURE", f"complete_ad_hoc_task failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def cancel_ad_hoc_task(self, ahwi_id: str, cancel_reason: str) -> InterfaceResult:
        """SCHEMA: (ahwi_id, cancel_reason) -> InterfaceResult(data: None)

        Cancels an AHWI and returns to previous context.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            ahwi = self._ahwi_manager.get_by_id(ahwi_id)
            if not ahwi:
                return self._err("AHWI_NOT_FOUND", f"AHWI {ahwi_id} not found", ErrorSeverity.WARNING)
            updated_ahwi, error = self._ahwi_manager.update_status(ahwi_id, "CANCELLED", cancel_reason)
            if error:
                return self._err("AHWI_TRANSITION_INVALID", error, ErrorSeverity.WARNING)
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_CANCELLED", task_id=ahwi_id, origin="AD_HOC",
                details={"reason": cancel_reason},
            ))
            resume_target = ahwi.get_resume_target()
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context(resume_target["type"], resume_target["id"])
            self._write_status(status)
            return self._ok(None)
        except Exception as e:
            return self._err("AHWI_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def get_ad_hoc_tasks(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[AdHocTaskDTO_v1])"""
        if not self._active_project or not self._ahwi_manager:
            return self._ok([])
        try:
            tasks = self._ahwi_manager.list_all()
            result = [
                AdHocTaskDTO_v1(
                    id=t.id, creator=t.creator, created_at=t.created_at,
                    priority=t.priority, status=t.status, reason=t.reason,
                    expected_impact=t.expected_impact, linked_task=t.linked_task,
                    parent_context=t.parent_context, is_nested=t.is_nested(),
                )
                for t in tasks
            ]
            return self._ok(result)
        except Exception as e:
            return self._err("AHWI_FAILURE", str(e), ErrorSeverity.CRITICAL)
