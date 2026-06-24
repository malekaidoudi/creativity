#!/usr/bin/env python3
"""Smoke tests for Workflow V3 components.

Run from project root:
    python scripts/test_v3_components.py
"""

import sys
from pathlib import Path

# Add project root to path so orchestrator package is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tempfile


def test_workflow_lock():
    from orchestrator.core.workflow_lock import WorkflowLockManager

    with tempfile.NamedTemporaryFile(delete=False) as f:
        lock_path = Path(f.name)

    mgr = WorkflowLockManager(lock_path)
    assert mgr.acquire("test-agent", "test-action")
    assert mgr.is_locked()
    owner = mgr.get_owner()
    assert owner["agent_id"] == "test-agent"
    assert mgr.release()
    assert not mgr.is_locked()
    print("  workflow_lock: PASS")


def test_timeline_event_store():
    from orchestrator.core.timeline_event_store import TimelineEventStore
    from orchestrator.models.timeline_event import TimelineEvent

    with tempfile.TemporaryDirectory() as tmpdir:
        store = TimelineEventStore(Path(tmpdir))
        event = TimelineEvent.create(
            event_type="TEST_EVENT",
            task_id="TASK-001",
            origin="PLANNED",
            details={"foo": "bar"},
        )
        store.append(event)
        events = store.read_all()
        assert len(events) == 1
        assert events[0].event_type == "TEST_EVENT"
        assert events[0].task_id == "TASK-001"
        assert store.get_last_event_index() == 0
        print("  timeline_event_store: PASS")


def test_ahwi_manager():
    from orchestrator.core.ahwi_manager import AHWIManager

    with tempfile.TemporaryDirectory() as tmpdir:
        mgr = AHWIManager(Path(tmpdir))
        task = mgr.create(
            creator="test",
            reason="fix bug",
            expected_impact="high",
            priority="HIGH",
            linked_task="TASK-01-01",
        )
        assert task.status == "OPEN"
        assert task.linked_task == "TASK-01-01"
        assert not task.is_nested()

        all_tasks = mgr.list_all()
        assert len(all_tasks) == 1

        active = mgr.get_active()
        assert len(active) == 1

        # Valid transition: OPEN -> IN_PROGRESS -> COMPLETED
        mgr.update_status(task.id, "IN_PROGRESS", "")
        mgr.update_status(task.id, "COMPLETED", "done")
        active2 = mgr.get_active()
        assert len(active2) == 0

        resume = task.get_resume_target()
        assert resume["type"] == "PLANNED_TASK"
        assert resume["id"] == "TASK-01-01"
        print("  ahwi_manager: PASS")


def test_snapshot_manager():
    from orchestrator.core.snapshot_manager import SnapshotManager

    with tempfile.TemporaryDirectory() as tmpdir:
        mgr = SnapshotManager(Path(tmpdir))
        snap = mgr.create(
            trigger="test",
            status={
                "phase": "init",
                "current_context": {
                    "type": "IDLE",
                    "id": ""
                }
            },
            active_ahwi=[],
            last_event_index=-1,
            workflow_version="3.0",
            agents={},
        )
        assert snap.trigger == "test"

        snaps = mgr.list_snapshots()
        assert len(snaps) == 1

        restored = mgr.restore(snap.id)
        assert restored is not None
        assert restored.trigger == "test"
        print("  snapshot_manager: PASS")


def test_timeline_engine():
    from orchestrator.core.timeline_engine import TimelineEngine
    from orchestrator.models.adhoc_task import AdHocTask

    # Minimal phase mock
    class FakePhase:
        def __init__(self, id_, name, tasks, status="PENDING"):
            self.id = id_
            self.name = name
            self.tasks = tasks
            self.status = status

    class FakeTask:
        def __init__(self, id_, name, priority):
            self.id = id_
            self.name = name
            self.priority = priority

    phases = [
        FakePhase("PHASE-1", "Setup", [FakeTask("T1", "Init", "HIGH")]),
    ]
    adhoc = [
        AdHocTask(
            id="AHWI-1", creator="me", created_at="now", priority="MEDIUM",
            status="PENDING", reason="hotfix", expected_impact="low",
            resolution="", linked_task="T1", parent_context="",
        ),
    ]
    events = []
    items = TimelineEngine.generate(
        phases=phases,
        adhoc_tasks=adhoc,
        events=events,
        current_context={"type": "AD_HOC_TASK", "id": "AHWI-1"},
    )
    types = [i.type for i in items]
    assert "PHASE" in types
    assert "PLANNED_TASK" in types
    assert "AD_HOC_TASK" in types
    print("  timeline_engine: PASS")


def test_project_metadata():
    from orchestrator.core.project_metadata import ProjectMetadataManager

    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        mgr = ProjectMetadataManager()
        mgr.create(root, "TestProject")
        mgr.update_checkpoint(root, "PLANNED_TASK", "TASK-01")
        meta = mgr.load(root)
        assert meta is not None
        assert meta.last_checkpoint is not None
        print("  project_metadata: PASS")


# ── V3.1 Reliability Tests (V3.2-A.1) ──

def test_atomic_writer():
    """Test AtomicWriter crash-safe file operations."""
    import os
    from orchestrator.core.atomic_writer import AtomicWriter

    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = Path(tmpdir) / "test.txt"

        # Test text write
        AtomicWriter.write_text(test_file, "hello world")
        assert test_file.exists()
        assert test_file.read_text() == "hello world"

        # Test overwrite
        AtomicWriter.write_text(test_file, "updated content")
        assert test_file.read_text() == "updated content"

        # Test bytes write
        bytes_file = Path(tmpdir) / "test.bin"
        AtomicWriter.write_bytes(bytes_file, b"\x00\x01\x02")
        assert bytes_file.read_bytes() == b"\x00\x01\x02"

        # Test JSON write
        json_file = Path(tmpdir) / "test.json"
        AtomicWriter.write_json(json_file, {"key": "value", "num": 42})
        import json
        assert json.loads(json_file.read_text()) == {"key": "value", "num": 42}

        # Test YAML write
        yaml_file = Path(tmpdir) / "test.yaml"
        AtomicWriter.write_yaml(yaml_file, {"name": "test", "enabled": True})
        import yaml
        assert yaml.safe_load(yaml_file.read_text()) == {"name": "test", "enabled": True}

        # Verify no orphan temp files remain
        tmp_files = list(Path(tmpdir).glob(".*tmp*"))
        assert len(tmp_files) == 0, f"Orphan temp files: {tmp_files}"

        print("  atomic_writer: PASS")


def test_recovery_manager():
    """Test RecoveryManager crash recovery operations."""
    import os
    import json
    from orchestrator.core.recovery_manager import RecoveryManager

    with tempfile.TemporaryDirectory() as tmpdir:
        gov_dir = Path(tmpdir)

        # Test 1: Clean state (no issues)
        mgr = RecoveryManager(gov_dir)
        report = mgr.run_recovery()
        assert not report.had_issues
        assert report.stale_locks_cleared == 0
        assert report.temp_files_cleaned == 0
        assert not report.timeline_corruption_detected

        # Test 2: Stale lock detection
        import time
        lock_file = gov_dir / "workflow.lock"
        lock_data = {
            "owner": "dead-agent",
            "operation": "test",
            "process_id": 99999,  # Non-existent PID
            "instance_id": "old-instance",
            "created_at": time.time() - 3600,
            "expires_at": time.time() - 1,  # Expired
        }
        lock_file.write_text(json.dumps(lock_data))

        mgr2 = RecoveryManager(gov_dir)
        report2 = mgr2.run_recovery()
        assert report2.stale_locks_cleared == 1
        assert not lock_file.exists()

        # Test 3: Orphan temp file cleanup
        temp_file = gov_dir / ".test_file.tmp"
        temp_file.write_text("orphan")
        another_temp = gov_dir / "data.yaml.tmp"
        another_temp.write_text("orphan2")

        mgr3 = RecoveryManager(gov_dir)
        report3 = mgr3.run_recovery()
        assert report3.temp_files_cleaned >= 1
        assert not temp_file.exists() or not another_temp.exists()

        # Test 4: Timeline corruption detection
        timeline_file = gov_dir / "timeline-events.jsonl"
        timeline_file.write_text('{"valid": "json"}\n{invalid json\n{"also": "valid"}\n')

        mgr4 = RecoveryManager(gov_dir)
        report4 = mgr4.run_recovery()
        assert report4.timeline_corruption_detected
        assert 2 in report4.corrupted_event_lines  # Second line is invalid JSON

        # Test 5: Empty lock file
        lock_file = gov_dir / "workflow.lock"
        lock_file.write_text("")
        mgr5 = RecoveryManager(gov_dir)
        report5 = mgr5.run_recovery()
        assert report5.stale_locks_cleared == 1
        assert not lock_file.exists()

        # Test 6: Invalid JSON lock file
        lock_file = gov_dir / "workflow.lock"
        lock_file.write_text("{invalid json")
        mgr6 = RecoveryManager(gov_dir)
        report6 = mgr6.run_recovery()
        assert report6.stale_locks_cleared == 1
        assert not lock_file.exists()

        # Test 7: Partially written JSON lock file
        lock_file = gov_dir / "workflow.lock"
        lock_file.write_text('{"owner": "test"')
        mgr7 = RecoveryManager(gov_dir)
        report7 = mgr7.run_recovery()
        assert report7.stale_locks_cleared == 1
        assert not lock_file.exists()

        print("  recovery_manager: PASS")


def test_workflow_settings_manager():
    """Test WorkflowSettingsManager configuration loading."""
    from orchestrator.core.workflow_settings import WorkflowSettingsManager

    # Get singleton instance
    mgr = WorkflowSettingsManager()

    # Test config access
    config = mgr.config
    assert config is not None

    # Test adhoc settings
    assert config.adhoc.max_nested_depth >= 1
    assert config.adhoc.default_priority in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
    assert config.adhoc.allowed_status_transitions is not None

    # Test transition validation
    # OPEN -> IN_PROGRESS should be allowed (default config)
    assert mgr.is_transition_allowed("OPEN", "IN_PROGRESS")
    # IN_PROGRESS -> COMPLETED should be allowed
    assert mgr.is_transition_allowed("IN_PROGRESS", "COMPLETED")
    # Invalid transition
    assert not mgr.is_transition_allowed("COMPLETED", "PENDING")

    # Test snapshot settings
    assert config.snapshots.retention_count >= 1

    # Test reload
    initial_mtime = mgr._last_mtime
    reloaded = mgr.reload()
    # Should return False if file hasn't changed
    # (may return True if file was just modified)

    # Test has_changed
    changed = mgr.has_changed()
    # Result depends on file state

    print("  workflow_settings_manager: PASS")


def main():
    print("Running Workflow V3 component tests...")
    print("\n-- Core Components --")
    test_workflow_lock()
    test_timeline_event_store()
    test_ahwi_manager()
    test_snapshot_manager()
    test_timeline_engine()
    test_project_metadata()
    print("\n-- V3.1 Reliability (V3.2-A.1) --")
    test_atomic_writer()
    test_recovery_manager()
    test_workflow_settings_manager()
    print("\nAll tests passed.")


if __name__ == "__main__":
    main()
