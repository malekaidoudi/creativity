# Technical Debt & Legacy Items

## Overview

This document tracks known technical debt and legacy items in the Orchestrator Desktop application following the V3.1 Production Hardening effort.

---

## Completed Hardening (V3.1)

### Phase 1: Data Corruption Fix
- [x] Fixed invalid JSON in `timeline-events.jsonl`
- [x] Added corruption detection and logging to `TimelineEventStore`

### Phase 2: Monkey Patching Removal
- [x] Merged V3 methods from `v3_patch.py` into `api.py`
- [x] Removed runtime monkey patching from `interface/__init__.py`

### Phase 3: Layer Separation
- [x] Moved `PhaseDTO_v1` and `PhaseTaskDTO_v1` to `orchestrator/models/phase.py`
- [x] Fixed cross-layer import in `timeline_engine.py`

### Phase 4: Lock Safety
- [x] Added process_id and instance_id to workflow lock
- [x] Lock release now verifies ownership

### Phase 5: Atomic File Operations
- [x] Created `AtomicWriter` utility
- [x] Updated `StatusManager`, `ProjectMetadataManager`, `AHWIManager`, `SnapshotManager`

### Phase 6: Concurrent Append Safety
- [x] Added cross-platform file locking to `TimelineEventStore.append()`

### Phase 7: State Machine Enforcement
- [x] `AHWIManager.update_status()` validates transitions against `workflow.yaml`

### Phase 8: Status Parsing Robustness
- [x] Refactored `StatusManager` to use section-based parsing

### Phase 9: Recovery Manager
- [x] Created `RecoveryManager` for startup recovery

### Phase 10: Snapshot Restoration Hardening
- [x] Added validation to `SnapshotManager.restore()`
- [x] Added `create_pre_restore_snapshot()` for safety

### Phase 11: Config Hot Reload
- [x] Added `reload()`, `has_changed()`, `reload_if_changed()` to `WorkflowSettingsManager`

---

## Remaining Legacy Items

### Files to Delete

The following files are no longer used and should be deleted:

```
orchestrator-desktop/interface/v3_patch.py
orchestrator-desktop/interface/_v3_methods_append.py
orchestrator-desktop/interface/api_v3_methods.py (if exists)
```

### UI Layer Signals

Current signal naming is appropriate. No changes needed.

| Widget | Signal | Status |
|--------|--------|--------|
| `DashboardPage` | `advance_requested` | OK |
| `DashboardPage` | `refresh_requested` | OK |
| `DashboardPage` | `response_submitted` | OK |
| `WorkflowControls` | `advance_clicked` | OK |
| `WorkflowControls` | `refresh_clicked` | OK |

---

## Web Layer Migration Notes

When migrating to a web-based UI, consider:

### Architecture Considerations

1. **Interface Layer Preservation**
   - The `interface/api.py` should remain the sole contract
   - Web handlers should call `OrchestratorInterface` methods directly
   - DTOs remain the data transfer format

2. **Signal Replacement**
   - Qt Signals → WebSocket events or Server-Sent Events
   - Consider event-driven architecture with pub/sub pattern

3. **State Management**
   - Current: Qt state in widgets
   - Web: Consider Redux/Zustand pattern for frontend
   - Backend remains stateless per-request

4. **File Watching**
   - Current: Manual refresh
   - Web: Consider `watchdog` for file changes → WebSocket push

### API Surface for Web

Endpoints needed (REST or GraphQL):

```
GET  /api/projects                    → list_projects_with_status()
GET  /api/projects/:name              → select_project() + get_status()
GET  /api/projects/:name/timeline     → get_workflow_timeline()
POST /api/projects/:name/advance      → advance_workflow()
POST /api/projects/:name/ahwi         → create_ad_hoc_task()
PUT  /api/projects/:name/ahwi/:id     → complete_ad_hoc_task() / cancel_ad_hoc_task()
GET  /api/projects/:name/snapshots    → list_snapshots()
POST /api/projects/:name/snapshots    → create_snapshot()
POST /api/projects/:name/restore      → restore_snapshot()
```

### Security Considerations

1. All API endpoints require authentication
2. Project access scoped to user permissions
3. File operations sandboxed to project directories
4. Rate limiting on mutation endpoints

---

## Testing Gaps

### Unit Tests Needed

- [ ] `TimelineEventStore` corruption handling
- [ ] `WorkflowLockManager` ownership verification
- [ ] `AtomicWriter` crash recovery
- [ ] `StatusManager` section parsing edge cases
- [ ] `RecoveryManager` full recovery flow
- [ ] `AHWIManager` state machine transitions

### Integration Tests Needed

- [ ] Full transaction flow with snapshot + event + status
- [ ] Concurrent access scenarios
- [ ] Recovery after simulated crash

---

## Performance Considerations

### Current Bottlenecks

1. **Timeline Reconstruction**: Full re-read on every refresh
   - Consider: Incremental updates from last event index

2. **Snapshot Cleanup**: Synchronous on every create
   - Consider: Background cleanup task

3. **Config Reload**: Manual trigger
   - Consider: Background polling or file watcher

### Future Optimizations

1. Event sourcing with materialized views
2. Caching layer for frequently accessed data
3. Lazy loading of phase/task details

---

*Last Updated: 2026-06-18*
*Version: V3.1 Production Hardening*
