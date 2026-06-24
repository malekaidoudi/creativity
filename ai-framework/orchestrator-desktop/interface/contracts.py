"""Shared interface contracts: result wrapper and error model.

These types live in their own module (instead of inside api.py) so that both
the OrchestratorInterface facade AND the per-domain service mixins can import
them without creating a circular import.

LAYER: INTERFACE LAYER
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


# ── Error Model ──

class ErrorSeverity(Enum):
    WARNING = "warning"
    CRITICAL = "critical"
    FATAL = "fatal"


@dataclass(frozen=True)
class OrchestratorError:
    """Structured error for UI consumption."""
    code: str
    message: str
    severity: ErrorSeverity
    details: list[str]


# ── Interface Result Wrapper ──

@dataclass(frozen=True)
class InterfaceResult:
    """Every interface method returns this wrapper."""
    ok: bool
    data: Optional[object] = None
    error: Optional[OrchestratorError] = None
