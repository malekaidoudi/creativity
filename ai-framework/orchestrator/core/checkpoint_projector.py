"""Checkpoint projection — derive the scalar checkpoint from the event journal.

LAYER: SYSTEM LAYER

UNIFIED-STATE MODEL:
- The append-only timeline journal (timeline-events.jsonl) is the SINGLE SOURCE
  OF TRUTH for project state.
- status.md is a regenerable CACHE that mirrors the latest CHECKPOINT_SAVED
  event in the journal.

This module folds the journal back into a Status object so the cache can be
rebuilt at any time: on resume, on corruption recovery, or after an explicit
cache clear ("vider le cache").

RULES:
- Pure functions: all inputs explicit, no side effects, no file IO.
- Never mutates events.
"""
from typing import Optional

from orchestrator.models.status import Status, ValidationState
from orchestrator.models.timeline_event import TimelineEvent

# Event type that carries a full checkpoint snapshot in its `details`.
CHECKPOINT_EVENT_TYPE = "CHECKPOINT_SAVED"


class CheckpointProjector:
    """Reconstructs the scalar checkpoint (Status) from the event journal."""

    CHECKPOINT_EVENT_TYPE = CHECKPOINT_EVENT_TYPE

    @staticmethod
    def build_details(status: Status) -> dict:
        """Serialize a Status into the `details` payload of a CHECKPOINT_SAVED event.

        Only the resumable scalar checkpoint is stored; the prompt *text* is never
        persisted here (it is always re-fetched from the PromptEngine by id).
        """
        ctx = dict(status.current_context) if status.current_context else {"type": "IDLE", "id": ""}
        next_prompt = ""
        if status.next_action:
            next_prompt = status.next_action.get("prompt", "") or ""
        return {
            "phase": status.phase,
            "workflow_step": status.workflow_step,
            "validation_state": status.validation_state,
            "current_context": ctx,
            "next_prompt": next_prompt,
        }

    @staticmethod
    def project(events: list[TimelineEvent]) -> Optional[Status]:
        """Fold the journal into the current checkpoint.

        Returns the Status reconstructed from the most recent CHECKPOINT_SAVED
        event, or None if the journal contains no checkpoint snapshot yet.
        """
        for ev in reversed(events):
            if ev.event_type == CHECKPOINT_EVENT_TYPE:
                d = ev.details or {}
                status = Status(
                    phase=d.get("phase", "init") or "init",
                    workflow_step=d.get("workflow_step", "") or "",
                    validation_state=(
                        d.get("validation_state", ValidationState.PENDING)
                        or ValidationState.PENDING
                    ),
                    current_context=dict(
                        d.get("current_context") or {"type": "IDLE", "id": ""}
                    ),
                )
                next_prompt = d.get("next_prompt", "")
                if next_prompt:
                    status.next_action = {"prompt": next_prompt}
                return status
        return None
