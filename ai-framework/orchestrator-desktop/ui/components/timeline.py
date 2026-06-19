"""WorkflowTimeline component — hierarchical timeline with phase grouping.

V3.2 COMPONENT
Renders timeline items grouped by phase with:
- Collapsible phase accordions
- Visual hierarchy for tasks vs ad-hoc
- Current context highlighting
- Filter support

RULES:
- Receives List[TimelineItemDTO_v1] as dicts
- Groups by phase for presentation ONLY
- Never computes workflow states
- All workflow logic remains in TimelineEngine
"""
from collections import defaultdict
from typing import List, Dict, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea,
    QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts
from ..components.card import Card
from ..components.phase_group import PhaseGroup, PhaseHeader
from ..components.context_badge import ContextBadge, CurrentContextWrapper
from ..components.timeline_toolbar import TimelineToolbar, TimelineFilters


class TimelineTaskItem(QWidget):
    """Single task item within a phase (planned or ad-hoc)."""

    _STATUS_INDICATORS = {
        "COMPLETED": ("✓", c.SUCCESS),
        "CURRENT": ("●", c.ACCENT),
        "IN_PROGRESS": ("●", c.ACCENT),
        "INTERRUPTED": ("⏸", c.WARNING),
        "WAITING": ("⏸", c.WARNING),
        "BLOCKED": ("⚠", c.ERROR),
        "FAILED": ("✕", c.ERROR),
        "CANCELLED": ("⊘", c.TEXT_TERTIARY),
        "PENDING": ("○", c.TEXT_TERTIARY),
        "FUTURE": ("○", c.TEXT_TERTIARY),
    }

    def __init__(self, item: dict, parent=None):
        super().__init__(parent)
        self._item = item
        self._is_current = item.get("status") in ("CURRENT", "IN_PROGRESS")

        item_type = item.get("type", "PLANNED_TASK")
        status = item.get("status", "PENDING")
        origin = item.get("origin", "PLANNED")
        name = item.get("name", "")
        task_id = item.get("id", "")
        priority = item.get("priority", "")
        creator = item.get("creator", "")
        is_nested = item.get("is_nested", False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(8)

        # Status indicator
        indicator, indicator_color = self._STATUS_INDICATORS.get(
            status, ("○", c.TEXT_TERTIARY)
        )
        indicator_lbl = QLabel(indicator)
        indicator_lbl.setStyleSheet(f"color: {indicator_color}; font-size: 12px;")
        indicator_lbl.setFixedWidth(16)
        indicator_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(indicator_lbl)

        # Task ID
        if task_id and item_type != "PHASE":
            id_lbl = QLabel(task_id)
            id_lbl.setFont(Fonts.label(10))
            id_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
            id_lbl.setFixedWidth(80)
            layout.addWidget(id_lbl)

        # Name with origin-based styling
        prefix = ""
        if origin == "AD_HOC":
            prefix = "↳ " if is_nested else "⚡ "

        name_lbl = QLabel(prefix + name)
        name_lbl.setFont(Fonts.label(12))

        if origin == "AD_HOC":
            name_color = c.WARNING
            name_lbl.setStyleSheet(f"color: {name_color}; font-weight: 600;")
        elif self._is_current:
            name_lbl.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 600;")
        elif status == "COMPLETED":
            name_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY};")
        else:
            name_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY};")

        layout.addWidget(name_lbl, 1)

        # Priority badge (for ad-hoc)
        if priority and origin == "AD_HOC":
            priority_colors = {
                "CRITICAL": c.ERROR,
                "HIGH": c.WARNING,
                "MEDIUM": c.INFO,
                "LOW": c.TEXT_TERTIARY,
            }
            pcolor = priority_colors.get(priority, c.TEXT_TERTIARY)
            priority_lbl = QLabel(priority)
            priority_lbl.setFont(Fonts.label(9))
            priority_lbl.setStyleSheet(f"""
                color: {pcolor};
                background-color: {c.BG_QUATERNARY};
                padding: 2px 6px;
                border-radius: 3px;
            """)
            layout.addWidget(priority_lbl)

        # Status badge
        status_lbl = QLabel(status)
        status_lbl.setFont(Fonts.label(9))
        status_color = indicator_color
        status_lbl.setStyleSheet(f"color: {status_color};")
        status_lbl.setFixedWidth(80)
        status_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(status_lbl)

        # Creator (for ad-hoc)
        if creator:
            creator_lbl = QLabel(creator)
            creator_lbl.setFont(Fonts.label(9))
            creator_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
            layout.addWidget(creator_lbl)

    def is_current(self) -> bool:
        return self._is_current


class WorkflowTimelineV2(QWidget):
    """Hierarchical workflow timeline with phase grouping.

    V3.2-A.1: Added project identity tracking and filter reset on project switch.
    """

    jump_to_current_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: List[dict] = []
        self._phase_groups: Dict[str, PhaseGroup] = {}
        self._current_widget: Optional[QWidget] = None
        self._filters = TimelineFilters()
        self._user_scrolled = False
        self._current_project_id: Optional[str] = None

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Toolbar
        self._toolbar = TimelineToolbar()
        self._toolbar.filter_changed.connect(self._on_filter_changed)
        self._toolbar.jump_to_current.connect(self._jump_to_current)
        layout.addWidget(self._toolbar)

        # Scroll area for timeline content
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background-color: {c.BG_SECONDARY};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {c.SCROLLBAR_THUMB};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {c.SCROLLBAR_THUMB_HOVER};
            }}
        """)

        # Track user scrolling
        self._scroll.verticalScrollBar().valueChanged.connect(self._on_user_scroll)

        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(4)
        self._content_layout.addStretch()

        self._scroll.setWidget(self._content)
        layout.addWidget(self._scroll, 1)

    def set_items(self, items: List[dict], project_id: Optional[str] = None):
        """Set timeline items and rebuild the view.

        Args:
            items: List of TimelineItemDTO_v1 as dicts
            project_id: Optional project identifier for filter reset detection
        """
        # Reset filters if project changed (V3.2-A.1)
        if project_id is not None and project_id != self._current_project_id:
            self.reset_filters()
            self._current_project_id = project_id

        self._items = items
        self._user_scrolled = False
        self._rebuild()

    def reset_filters(self):
        """Reset all filters to default state.

        Called automatically when switching projects.
        Filters are session UI state and belong to the currently viewed project.
        """
        self._filters = TimelineFilters()
        self._toolbar._clear_filters()

    def _rebuild(self):
        """Rebuild the timeline view from items."""
        # Clear existing content
        while self._content_layout.count() > 1:  # Keep stretch
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._phase_groups.clear()
        self._current_widget = None

        # Group items by phase
        grouped = self._group_by_phase(self._items)

        # Apply filters
        filtered_grouped = self._apply_filters(grouped)

        # Render phase groups
        for phase_id, phase_items in filtered_grouped.items():
            if not phase_items:
                continue

            # Determine phase state
            is_current = any(
                item.get("status") in ("CURRENT", "IN_PROGRESS")
                for item in phase_items
            )
            is_completed = all(
                item.get("status") == "COMPLETED"
                for item in phase_items
                if item.get("type") != "PHASE"
            )

            # Create phase group
            phase_group = PhaseGroup(
                phase_id=phase_id,
                phase_name=phase_id,
                is_current=is_current,
                is_completed=is_completed,
            )

            # Add task widgets
            for item in phase_items:
                if item.get("type") == "PHASE":
                    continue  # Skip phase markers, header handles it

                task_widget = TimelineTaskItem(item)

                # Wrap current item with highlight
                if task_widget.is_current():
                    wrapper = CurrentContextWrapper(task_widget)
                    phase_group.add_task_widget(wrapper, is_completed=False)
                    self._current_widget = wrapper
                else:
                    is_done = item.get("status") == "COMPLETED"
                    phase_group.add_task_widget(task_widget, is_completed=is_done)

            phase_group.finalize()
            self._phase_groups[phase_id] = phase_group

            # Insert before stretch
            self._content_layout.insertWidget(
                self._content_layout.count() - 1,
                phase_group
            )

        # Auto-scroll to current after layout
        if self._current_widget and not self._user_scrolled:
            QTimer.singleShot(150, self._scroll_to_current)

    def _group_by_phase(self, items: List[dict]) -> Dict[str, List[dict]]:
        """Group timeline items by their phase."""
        grouped = defaultdict(list)
        current_phase = "Unknown"

        for item in items:
            if item.get("type") == "PHASE":
                current_phase = item.get("id", item.get("name", "Unknown"))

            phase = item.get("phase_id", current_phase)
            grouped[phase].append(item)

        return dict(grouped)

    def _apply_filters(
        self, grouped: Dict[str, List[dict]]
    ) -> Dict[str, List[dict]]:
        """Apply current filters to grouped items."""
        if self._filters.is_default():
            return grouped

        result = {}
        for phase_id, items in grouped.items():
            filtered = [
                item for item in items
                if self._filters.matches(item)
            ]
            if filtered:
                result[phase_id] = filtered

        return result

    def _on_filter_changed(self, filters: TimelineFilters):
        self._filters = filters
        self._rebuild()

    def _on_user_scroll(self):
        """Track that user has manually scrolled."""
        self._user_scrolled = True

    def _jump_to_current(self):
        """Jump to and highlight current task."""
        self._user_scrolled = False
        self._scroll_to_current()

    def _scroll_to_current(self):
        """Scroll current item into view."""
        if self._current_widget:
            self._scroll.ensureWidgetVisible(self._current_widget, 50, 100)
            if isinstance(self._current_widget, CurrentContextWrapper):
                self._current_widget.scroll_into_view()

    def expand_all(self):
        for group in self._phase_groups.values():
            group.expand()

    def collapse_all(self):
        for group in self._phase_groups.values():
            group.collapse()

    def get_current_phase(self) -> Optional[str]:
        """Return the ID of the phase containing the current task."""
        for phase_id, group in self._phase_groups.items():
            if group._is_current:
                return phase_id
        return None
