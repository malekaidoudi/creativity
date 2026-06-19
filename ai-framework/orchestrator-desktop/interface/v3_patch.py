"""Workflow V3 method patch for OrchestratorInterface.

This module binds the missing V3 API methods to OrchestratorInterface
at import time. Called from interface/__init__.py.
"""

from pathlib import Path
from interface.api import OrchestratorInterface, InterfaceResult, AdHocTaskDTO_v1, ResumeContextDTO_v1
from interface.api import SnapshotDTO_v1, TimelineEvent
from orchestrator.core.status_manager import StatusManager
from orchestrator.core.project_metadata import ProjectMetadataManager
from orchestrator.models.status import ValidationState, Status
from orchestrator.models.error import OrchestratorError, ErrorSeverity
from orchestrator.core.ahwi_manager import AHWIManager
import traceback


def _create_ad_hoc_task(
    self,
    creator: str,
    reason: str,
    expected_impact: str,
    priority: str = "MEDIUM",
    linked_task: str = "",
    parent_context: str = "",
) -> InterfaceResult:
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
        )
        self._event_store.append(TimelineEvent.create(
            event_type="AHWI_CREATED", task_id=ahwi.id, origin="AD_HOC",
            details={"reason": reason, "linked_task": linked_task, "priority": priority},
        ))
        status = StatusManager.parse(self._active_project.status_file)
        status.set_current_context("AD_HOC_TASK", ahwi.id)
        StatusManager.write(self._active_project.status_file, status)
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
        ))
    except Exception as e:
        if self._lock_manager:
            self._lock_manager.release()
        self._enter_safe_mode(OrchestratorError(
            "AHWI_FAILURE", f"create_ad_hoc_task failed: {e}",
            ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
        ))
        return self._check_safe()


def _complete_ad_hoc_task(self, ahwi_id: str, resolution: str) -> InterfaceResult:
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
        self._ahwi_manager.update_status(ahwi_id, "COMPLETED", resolution)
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
        StatusManager.write(self._active_project.status_file, status)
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


def _cancel_ad_hoc_task(self, ahwi_id: str, cancel_reason: str) -> InterfaceResult:
    if not self._active_project:
        return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
    try:
        ahwi = self._ahwi_manager.get_by_id(ahwi_id)
        if not ahwi:
            return self._err("AHWI_NOT_FOUND", f"AHWI {ahwi_id} not found", ErrorSeverity.WARNING)
        self._ahwi_manager.update_status(ahwi_id, "CANCELLED", cancel_reason)
        self._event_store.append(TimelineEvent.create(
            event_type="AHWI_CANCELLED", task_id=ahwi_id, origin="AD_HOC",
            details={"reason": cancel_reason},
        ))
        resume_target = ahwi.get_resume_target()
        status = StatusManager.parse(self._active_project.status_file)
        status.set_current_context(resume_target["type"], resume_target["id"])
        StatusManager.write(self._active_project.status_file, status)
        return self._ok(None)
    except Exception as e:
        return self._err("AHWI_FAILURE", str(e), ErrorSeverity.CRITICAL)


def _get_ad_hoc_tasks(self) -> InterfaceResult:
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


def _create_snapshot(self, trigger_reason: str) -> InterfaceResult:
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


def _restore_snapshot(self, snapshot_id: str) -> InterfaceResult:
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
        StatusManager.write(self._active_project.status_file, status)
        return self._ok(None)
    except Exception as e:
        return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)


def _list_snapshots(self) -> InterfaceResult:
    if not self._active_project or not self._snapshot_manager:
        return self._ok([])
    try:
        snapshots = self._snapshot_manager.list_snapshots()
        result = [SnapshotDTO_v1(id=s.id, timestamp=s.timestamp, trigger=s.trigger) for s in snapshots]
        return self._ok(result)
    except Exception as e:
        return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)


def _resume_project(self, project_name: str) -> InterfaceResult:
    err = self._validate_str(project_name, "project_name", max_len=256)
    if err:
        return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
    try:
        project = self._project_loader.load(project_name)
        if not project:
            return self._err("PROJECT_NOT_FOUND", f"Project '{project_name}' not found", ErrorSeverity.WARNING)
        status = StatusManager.parse(project.status_file)
        ctx_type = status.current_context.get("type", "IDLE")
        ctx_id = status.current_context.get("id", "")
        metadata = ProjectMetadataManager.load(project.root_path)
        gov_dir = project.root_path / "ai-governance"
        ahwi_mgr = AHWIManager(gov_dir)
        active_count = len(ahwi_mgr.get_active())
        pending_agent = ""
        if metadata and metadata.agents:
            architect = metadata.agents.get("architect")
            if architect:
                pending_agent = f"{architect.name} ({architect.role})"
        return self._ok(ResumeContextDTO_v1(
            project_name=project_name,
            current_context_type=ctx_type,
            current_context_id=ctx_id,
            next_action=status.next_action.get("prompt", ""),
            pending_agent=pending_agent,
            last_checkpoint=metadata.last_checkpoint if metadata else "",
            active_adhoc_count=active_count,
        ))
    except Exception as e:
        return self._err("RESUME_FAILURE", str(e), ErrorSeverity.CRITICAL)


def _trigger_change_request(self, project_name: str, improvement_prd_path: str) -> InterfaceResult:
    err = self._validate_str(project_name, "project_name", max_len=256)
    if err:
        return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
    err = self._validate_str(improvement_prd_path, "improvement_prd_path", max_len=4096)
    if err:
        return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
    safe = self._check_safe()
    if safe:
        return safe
    try:
        project = self._project_loader.load(project_name)
        valid, errors = self._project_loader.validate(project)
        if not valid:
            return self._err("PROJECT_INVALID", f"Project '{project_name}' invalid",
                             ErrorSeverity.WARNING, errors)
        src = Path(improvement_prd_path)
        if not src.exists():
            return self._err("PRD_NOT_FOUND", f"File not found: {improvement_prd_path}",
                             ErrorSeverity.WARNING)
        req_dir = project.root_path / "requirements"
        req_dir.mkdir(parents=True, exist_ok=True)
        dest = req_dir / src.name
        counter = 1
        stem = dest.stem
        suffix = dest.suffix
        while dest.exists():
            dest = req_dir / f"{stem}-{counter:03d}{suffix}"
            counter += 1
        dest.write_text(src.read_text())
        raw_status = StatusManager.parse(project.status_file)
        status = Status(
            phase=(raw_status.phase or "").split("\n")[0].strip() or "init",
            workflow_step=(raw_status.workflow_step or "").split("\n")[0].strip(),
            validation_state=(raw_status.validation_state or "").split("\n")[0].strip() or ValidationState.PENDING,
            current_context=dict(raw_status.current_context) if raw_status.current_context else {"type": "IDLE", "id": ""},
            next_action=dict(raw_status.next_action) if raw_status.next_action else {},
        )
        status.workflow_step = "PROMPT-100"
        status.validation_state = ValidationState.PENDING
        status.set_next_prompt("PROMPT-100", "Analyze change request impact")
        StatusManager.write(project.status_file, status)
        self._active_project_name = project_name
        self._active_project = project
        return self._ok(None)
    except Exception as e:
        self._enter_safe_mode(OrchestratorError(
            "CR_FAILURE", f"trigger_change_request failed: {e}",
            ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
        ))
        return self._check_safe()


# Bind methods to OrchestratorInterface
OrchestratorInterface.trigger_change_request = _trigger_change_request
OrchestratorInterface.create_ad_hoc_task = _create_ad_hoc_task
OrchestratorInterface.complete_ad_hoc_task = _complete_ad_hoc_task
OrchestratorInterface.cancel_ad_hoc_task = _cancel_ad_hoc_task
OrchestratorInterface.get_ad_hoc_tasks = _get_ad_hoc_tasks
OrchestratorInterface.create_snapshot = _create_snapshot
OrchestratorInterface.restore_snapshot = _restore_snapshot
OrchestratorInterface.list_snapshots = _list_snapshots
OrchestratorInterface.resume_project = _resume_project
