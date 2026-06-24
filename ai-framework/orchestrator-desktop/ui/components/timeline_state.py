"""TimelineViewState manager — stores UI-only state like collapsed phases and search filters."""
from dataclasses import dataclass, field
from ui.components.timeline_toolbar import TimelineFilters


@dataclass
class TimelineViewState:
    """Stores temporary UI view state for timeline.

    Rules:
    - Lives strictly in UI layer.
    - Never saved to system core or project directories.
    """
    expanded_phases: dict[str, bool] = field(default_factory=dict)
    search_query: str = ""
    filters: TimelineFilters = field(default_factory=TimelineFilters)
    auto_follow_current: bool = True

    def is_phase_expanded(self, phase_id: str, default_expanded: bool = False) -> bool:
        """Check if accordion is expanded, falling back to default."""
        return self.expanded_phases.get(phase_id, default_expanded)

    def set_phase_expanded(self, phase_id: str, expanded: bool) -> None:
        """Set phase accordion expansion state."""
        self.expanded_phases[phase_id] = expanded

    def reset_for_project(self) -> None:
        """Reset all UI controls on project switch."""
        self.expanded_phases.clear()
        self.search_query = ""
        self.filters = TimelineFilters()
        self.auto_follow_current = True
