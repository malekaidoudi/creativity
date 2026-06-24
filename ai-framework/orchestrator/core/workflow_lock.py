"""Workflow lock — prevents concurrent project mutation.

LAYER: SYSTEM LAYER
RULES:
- Every mutation MUST acquire lock first.
- Lock auto-expires after configurable timeout.
- Stale locks are recovered automatically.
- Only the owner (process_id + instance_id) can release a lock.
"""
import json
import logging
import os
import time
import uuid
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from orchestrator.core.atomic_writer import AtomicWriter

logger = logging.getLogger(__name__)


@dataclass
class WorkflowLock:
    owner: str          # Agent ID
    operation: str      # What is being done
    process_id: int     # OS process ID
    instance_id: str    # UUID for this instance
    created_at: float   # Unix timestamp
    expires_at: float   # Unix timestamp


class WorkflowLockManager:
    """Manages ai-governance/workflow.lock with ownership verification."""

    DEFAULT_TIMEOUT_SECONDS = 1800  # 30 minutes

    def __init__(self, lock_path: Path, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS):
        self._path = lock_path
        self._timeout = timeout_seconds
        self._process_id = os.getpid()
        self._instance_id = str(uuid.uuid4())
        self._holding_lock = False

    def acquire(self, owner: str, operation: str) -> bool:
        """Try to acquire lock. Returns True if acquired, False if already active."""
        existing = self._read()
        if existing and time.time() < existing.expires_at:
            # Check if we already own it
            if existing.process_id == self._process_id and existing.instance_id == self._instance_id:
                logger.debug(f"Lock already owned by this instance: {operation}")
                return True
            logger.warning(f"Lock held by pid={existing.process_id} instance={existing.instance_id[:8]}")
            return False  # Lock is active and owned by another process

        lock = WorkflowLock(
            owner=owner,
            operation=operation,
            process_id=self._process_id,
            instance_id=self._instance_id,
            created_at=time.time(),
            expires_at=time.time() + self._timeout,
        )
        self._write(lock)
        self._holding_lock = True
        return True

    def release(self) -> bool:
        """Release lock only if owned by this process/instance.

        Returns True if released, False if not owned or doesn't exist.
        """
        if not self._path.exists():
            self._holding_lock = False
            return True

        existing = self._read()
        if not existing:
            self._holding_lock = False
            return True

        # Verify ownership
        if existing.process_id != self._process_id or existing.instance_id != self._instance_id:
            logger.warning(
                f"Cannot release lock: owned by pid={existing.process_id} "
                f"instance={existing.instance_id[:8]}, we are pid={self._process_id} "
                f"instance={self._instance_id[:8]}"
            )
            return False

        self._path.unlink()
        self._holding_lock = False
        return True

    def force_release(self) -> None:
        """Force release lock regardless of ownership. Use only for recovery."""
        if self._path.exists():
            self._path.unlink()
        self._holding_lock = False
        logger.warning("Force released lock (recovery mode)")

    def is_locked(self) -> bool:
        """Check if lock is currently active (not stale)."""
        existing = self._read()
        if not existing:
            return False
        if time.time() >= existing.expires_at:
            # Auto-cleanup stale lock
            logger.info(f"Cleaning up stale lock from pid={existing.process_id}")
            self._path.unlink()
            return False
        return True

    def get_owner(self) -> Optional[dict]:
        """Return current lock owner info, or None if no active lock."""
        existing = self._read()
        if existing and time.time() < existing.expires_at:
            return {
                "agent_id": existing.owner,
                "operation": existing.operation,
                "process_id": existing.process_id,
                "instance_id": existing.instance_id,
            }
        return None

    def is_owned_by_me(self) -> bool:
        """Check if the current lock is owned by this process/instance."""
        existing = self._read()
        if not existing:
            return False
        return (
            existing.process_id == self._process_id
            and existing.instance_id == self._instance_id
            and time.time() < existing.expires_at
        )

    def _read(self) -> Optional[WorkflowLock]:
        if not self._path.exists():
            return None
        try:
            data = json.loads(self._path.read_text())
            return WorkflowLock(
                owner=data["owner"],
                operation=data["operation"],
                process_id=data.get("process_id", 0),
                instance_id=data.get("instance_id", ""),
                created_at=data["created_at"],
                expires_at=data["expires_at"],
            )
        except Exception as e:
            logger.error(f"Failed to read lock file: {e}")
            return None

    def _write(self, lock: WorkflowLock) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        AtomicWriter.write_json(self._path, {
            "owner": lock.owner,
            "operation": lock.operation,
            "process_id": lock.process_id,
            "instance_id": lock.instance_id,
            "created_at": lock.created_at,
            "expires_at": lock.expires_at,
        })
