"""Timeline reconstruction engine.

LAYER: SYSTEM LAYER
RULES:
- Reconstructs unified timeline from: phases.md, ad-hoc/*.md, timeline-events.jsonl, status.md
- Pure function: all inputs are explicit, no side effects.
"""
from dataclasses import dataclass
from typing import Any

from orchestrator.models.phase import PhaseDTO_v1, PhaseTaskDTO_v1
from orchestrator.models.adhoc_task import AdHocTask
from orchestrator.models.timeline_event import TimelineEvent


@dataclass
class TimelineItem:
    """Unified timeline entry for both planned and ad-hoc work."""
    id: str
    type: str              # PHASE | PLANNED_TASK | AD_HOC_TASK
    name: str
    status: str            # PENDING | IN_PROGRESS | CURRENT | COMPLETED | INTERRUPTED | BLOCKED | CANCELLED
    priority: str
    origin: str            # PLANNED | AD_HOC
    creator: str = ""       # Agent that created it (for AD_HOC)
    parent_id: str = ""     # Parent AHWI if nested
    linked_task: str = ""   # Interrupted planned task (for AHWI)
    is_nested: bool = False


class TimelineEngine:
    """Generates unified timeline from all project sources."""

    @staticmethod
    def generate(
        phases: list[PhaseDTO_v1],
        adhoc_tasks: list[AdHocTask],
        events: list[TimelineEvent],
        current_context: dict[str, str],
    ) -> list[TimelineItem]:
        """Build unified timeline with correct status resolution."""

        # Build flat planned items from phases
        planned_items: list[TimelineItem] = []
        for phase in phases:
            planned_items.append(TimelineItem(
                id=phase.id,
                type="PHASE",
                name=phase.name,
                status="PENDING",
                priority="",
                origin="PLANNED",
            ))
            for task in phase.tasks:
                planned_items.append(TimelineItem(
                    id=task.id,
                    type="PLANNED_TASK",
                    name=task.name,
                    status="PENDING",
                    priority=task.priority,
                    origin="PLANNED",
                ))

        # Resolve planned task states from events
        event_lookup = {(e.event_type, e.task_id): e for e in events}
        for item in planned_items:
            if item.type == "PLANNED_TASK":
                if ("TASK_COMPLETED", item.id) in event_lookup:
                    item.status = "COMPLETED"
                elif ("TASK_INTERRUPTED", item.id) in event_lookup:
                    item.status = "INTERRUPTED"
                elif ("TASK_STARTED", item.id) in event_lookup:
                    item.status = "IN_PROGRESS"

        # Resolve phase states from task states
        for i, item in enumerate(planned_items):
            if item.type == "PHASE":
                # Find all tasks in this phase
                phase_tasks = []
                j = i + 1
                while j < len(planned_items) and planned_items[j].type == "PLANNED_TASK":
                    phase_tasks.append(planned_items[j])
                    j += 1
                if all(t.status == "COMPLETED" for t in phase_tasks):
                    item.status = "COMPLETED"
                elif any(t.status == "IN_PROGRESS" or t.status == "INTERRUPTED" for t in phase_tasks):
                    item.status = "IN_PROGRESS"

        # Insert ad-hoc tasks at their creation points
        for ahwi in adhoc_tasks:
            ahwi_item = TimelineItem(
                id=ahwi.id,
                type="AD_HOC_TASK",
                name=f"⚡ {ahwi.reason}",
                status=ahwi.status,
                priority=ahwi.priority,
                origin="AD_HOC",
                creator=ahwi.creator,
                parent_id=ahwi.parent_context,
                linked_task=ahwi.linked_task,
                is_nested=bool(ahwi.parent_context),
            )

            # Determine insertion point
            insert_after = ahwi.parent_context or ahwi.linked_task
            if insert_after:
                idx = next((i for i, p in enumerate(planned_items) if p.id == insert_after), -1)
                if idx >= 0:
                    # Insert after the referenced item, but before any siblings
                    # Find the end of the referenced item's subtree
                    insert_at = idx + 1
                    planned_items.insert(insert_at, ahwi_item)
                else:
                    planned_items.append(ahwi_item)
            else:
                planned_items.append(ahwi_item)

        # Mark current from checkpoint
        current_id = current_context.get("id", "")
        for item in planned_items:
            if item.id == current_id:
                item.status = "CURRENT"
                break

        return planned_items
