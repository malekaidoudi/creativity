"""Workflow configuration loader — reads ai-framework/config/workflow.yaml.

LAYER: SYSTEM LAYER
RULES:
- No hardcoded workflow values anywhere else.
- All workflow behavior is driven by this config.
- Supports hot reload without restart.
"""
import logging
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Optional
import yaml

logger = logging.getLogger(__name__)


@dataclass
class AdHocConfig:
    max_nested_depth: int = 5
    default_priority: str = "MEDIUM"
    allowed_status_transitions: list[list[str]] = None

    def __post_init__(self):
        if self.allowed_status_transitions is None:
            self.allowed_status_transitions = [
                ["OPEN", "IN_PROGRESS"],
                ["IN_PROGRESS", "BLOCKED"],
                ["IN_PROGRESS", "COMPLETED"],
                ["BLOCKED", "IN_PROGRESS"],
                ["OPEN", "CANCELLED"],
            ]


@dataclass
class SnapshotConfig:
    auto_create_before: list[str] = None
    retention_count: int = 10

    def __post_init__(self):
        if self.auto_create_before is None:
            self.auto_create_before = [
                "change_request",
                "major_refactor",
                "mass_generation",
            ]


@dataclass
class CheckpointConfig:
    auto_save_interval_minutes: int = 5


@dataclass
class WorkflowConfig:
    version: str = "3.0"
    adhoc: AdHocConfig = None
    snapshots: SnapshotConfig = None
    checkpoint: CheckpointConfig = None

    def __post_init__(self):
        if self.adhoc is None:
            self.adhoc = AdHocConfig()
        if self.snapshots is None:
            self.snapshots = SnapshotConfig()
        if self.checkpoint is None:
            self.checkpoint = CheckpointConfig()


class WorkflowSettingsManager:
    """Loads and provides workflow configuration with hot reload support."""

    _instance: "WorkflowSettingsManager" = None
    _config: WorkflowConfig = None
    _config_path: Optional[Path] = None
    _last_mtime: float = 0

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        self._config_path = Path(__file__).resolve().parent.parent.parent.parent / "config" / "workflow.yaml"
        if self._config_path.exists():
            try:
                self._last_mtime = os.path.getmtime(self._config_path)
                raw = yaml.safe_load(self._config_path.read_text())
                self._config = self._parse(raw)
                logger.debug(f"Loaded workflow config from {self._config_path}")
            except Exception as e:
                logger.error(f"Failed to load workflow config: {e}")
                self._config = WorkflowConfig()
        else:
            logger.warning(f"Workflow config not found at {self._config_path}, using defaults")
            self._config = WorkflowConfig()

    def reload(self) -> bool:
        """Reload configuration from disk.

        Returns True if config was reloaded, False if unchanged or failed.
        """
        if not self._config_path or not self._config_path.exists():
            return False

        try:
            current_mtime = os.path.getmtime(self._config_path)
            if current_mtime == self._last_mtime:
                return False  # No changes

            raw = yaml.safe_load(self._config_path.read_text())
            self._config = self._parse(raw)
            self._last_mtime = current_mtime
            logger.info("Workflow configuration reloaded")
            return True
        except Exception as e:
            logger.error(f"Failed to reload workflow config: {e}")
            return False

    def has_changed(self) -> bool:
        """Check if config file has been modified since last load."""
        if not self._config_path or not self._config_path.exists():
            return False
        try:
            return os.path.getmtime(self._config_path) != self._last_mtime
        except OSError:
            return False

    def reload_if_changed(self) -> bool:
        """Reload only if the config file has changed."""
        if self.has_changed():
            return self.reload()
        return False

    def _parse(self, raw: dict) -> WorkflowConfig:
        workflow = raw.get("workflow", {})
        adhoc_raw = workflow.get("adhoc", {})
        snapshot_raw = workflow.get("snapshots", {})
        checkpoint_raw = workflow.get("checkpoint", {})

        return WorkflowConfig(
            version=workflow.get("version", "3.0"),
            adhoc=AdHocConfig(
                max_nested_depth=adhoc_raw.get("max_nested_depth", 5),
                default_priority=adhoc_raw.get("default_priority", "MEDIUM"),
                allowed_status_transitions=adhoc_raw.get("allowed_status_transitions"),
            ),
            snapshots=SnapshotConfig(
                auto_create_before=snapshot_raw.get("auto_create_before"),
                retention_count=snapshot_raw.get("retention_count", 10),
            ),
            checkpoint=CheckpointConfig(
                auto_save_interval_minutes=checkpoint_raw.get("auto_save_interval_minutes", 5),
            ),
        )

    @property
    def config(self) -> WorkflowConfig:
        return self._config

    def is_transition_allowed(self, from_status: str, to_status: str) -> bool:
        transitions = self._config.adhoc.allowed_status_transitions
        return [from_status, to_status] in transitions

    def get_max_nested_depth(self) -> int:
        return self._config.adhoc.max_nested_depth
