"""TimelineToolbar component — search and filter controls.

V3.2 COMPONENT
Provides search and filtering for the workflow timeline.

Features:
- Search by task ID, name, AHWI ID
- Filter by origin (Planned, Ad-Hoc)
- Filter by status (Completed, Current, Pending, Blocked)
- Filter by priority (LOW, MEDIUM, HIGH, CRITICAL)
- Quick actions (Jump to Current, Expand/Collapse All)

RULES:
- Filtering is a VIEW operation only
- Never modifies TimelineEngine output
- Emits filter changed signals for parent to handle
"""
from dataclasses import dataclass, field
from typing import Set
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QLineEdit,
    QMenu, QCheckBox, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction

from ..design import colors as c
from ..design.typography import Fonts
from ..components.button import Button
from ..components.input import Input


@dataclass
class TimelineFilters:
    """Current filter state."""
    search_text: str = ""
    origins: Set[str] = field(default_factory=lambda: {"PLANNED", "AD_HOC"})
    statuses: Set[str] = field(default_factory=lambda: {
        "COMPLETED", "CURRENT", "IN_PROGRESS", "PENDING", "BLOCKED", "CANCELLED"
    })
    priorities: Set[str] = field(default_factory=lambda: {
        "LOW", "MEDIUM", "HIGH", "CRITICAL"
    })

    def matches(self, item: dict) -> bool:
        """Check if a timeline item matches current filters."""
        # Search text match
        if self.search_text:
            search_lower = self.search_text.lower()
            item_id = item.get("id", "").lower()
            item_name = item.get("name", "").lower()
            if search_lower not in item_id and search_lower not in item_name:
                return False

        # Origin match
        origin = item.get("origin", "PLANNED")
        if origin not in self.origins:
            return False

        # Status match
        status = item.get("status", "PENDING")
        if status not in self.statuses:
            return False

        # Priority match (only for items that have priority)
        priority = item.get("priority", "")
        if priority and priority not in self.priorities:
            return False

        return True

    def is_default(self) -> bool:
        """Check if filters are at default state."""
        return (
            not self.search_text
            and self.origins == {"PLANNED", "AD_HOC"}
            and self.statuses == {"COMPLETED", "CURRENT", "IN_PROGRESS", "PENDING", "BLOCKED", "CANCELLED"}
            and self.priorities == {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        )


class FilterDropdown(QPushButton):
    """Dropdown button for multi-select filters."""

    filter_changed = Signal()

    def __init__(self, label: str, options: list[tuple[str, str]], parent=None):
        """
        Args:
            label: Button label
            options: List of (value, display_text) tuples
        """
        super().__init__(label, parent)
        self._label = label
        self._options = options
        self._selected: Set[str] = {opt[0] for opt in options}  # All selected by default

        self.setFont(Fonts.label(11))
        self._update_style()

        self._menu = QMenu(self)
        self._menu.setStyleSheet(f"""
            QMenu {{
                background-color: {c.BG_TERTIARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: 6px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 12px;
                color: {c.TEXT_PRIMARY};
            }}
            QMenu::item:selected {{
                background-color: {c.BG_QUATERNARY};
            }}
        """)

        # Add checkable actions
        for value, display in options:
            action = QAction(display, self)
            action.setCheckable(True)
            action.setChecked(True)
            action.setData(value)
            action.triggered.connect(self._on_action_triggered)
            self._menu.addAction(action)

        self.setMenu(self._menu)

    def _on_action_triggered(self):
        action = self.sender()
        value = action.data()
        if action.isChecked():
            self._selected.add(value)
        else:
            self._selected.discard(value)
        self._update_style()
        self.filter_changed.emit()

    def _update_style(self):
        all_selected = len(self._selected) == len(self._options)
        none_selected = len(self._selected) == 0

        if all_selected:
            text = f"{self._label}: All"
            bg = c.BG_TERTIARY
            border = c.BORDER_SUBTLE
        elif none_selected:
            text = f"{self._label}: None"
            bg = c.ERROR_SUBTLE
            border = c.ERROR
        else:
            count = len(self._selected)
            text = f"{self._label}: {count}"
            bg = c.ACCENT_SUBTLE
            border = c.ACCENT

        self.setText(text)
        self.setStyleSheet(f"""
            FilterDropdown {{
                background-color: {bg};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {border};
                border-radius: 4px;
                padding: 4px 12px;
                text-align: left;
            }}
            FilterDropdown:hover {{
                background-color: {c.BG_QUATERNARY};
            }}
            FilterDropdown::menu-indicator {{
                image: none;
            }}
        """)

    def get_selected(self) -> Set[str]:
        return self._selected.copy()

    def set_selected(self, values: Set[str]):
        self._selected = values.copy()
        for action in self._menu.actions():
            action.setChecked(action.data() in self._selected)
        self._update_style()

    def select_all(self):
        self._selected = {opt[0] for opt in self._options}
        for action in self._menu.actions():
            action.setChecked(True)
        self._update_style()
        self.filter_changed.emit()


class TimelineToolbar(QFrame):
    """Toolbar for timeline search and filtering."""

    filter_changed = Signal(TimelineFilters)
    jump_to_current = Signal()
    expand_all = Signal()
    collapse_all = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filters = TimelineFilters()

        self.setFixedHeight(44)
        self.setStyleSheet(f"""
            TimelineToolbar {{
                background-color: {c.BG_SECONDARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: 8px;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(8)

        # Search input
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search tasks...")
        self._search.setFont(Fonts.label(11))
        self._search.setFixedWidth(200)
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background-color: {c.BG_TERTIARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: 4px;
                padding: 4px 8px;
            }}
            QLineEdit:focus {{
                border-color: {c.ACCENT};
            }}
            QLineEdit::placeholder {{
                color: {c.TEXT_TERTIARY};
            }}
        """)
        self._search.textChanged.connect(self._on_search_changed)
        layout.addWidget(self._search)

        # Separator
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.VLine)
        sep1.setStyleSheet(f"color: {c.BORDER_SUBTLE};")
        layout.addWidget(sep1)

        # Origin filter
        self._origin_filter = FilterDropdown("Origin", [
            ("PLANNED", "Planned"),
            ("AD_HOC", "Ad-Hoc"),
        ])
        self._origin_filter.filter_changed.connect(self._on_filter_changed)
        layout.addWidget(self._origin_filter)

        # Status filter
        self._status_filter = FilterDropdown("Status", [
            ("COMPLETED", "Completed"),
            ("CURRENT", "Current"),
            ("IN_PROGRESS", "In Progress"),
            ("PENDING", "Pending"),
            ("BLOCKED", "Blocked"),
            ("CANCELLED", "Cancelled"),
        ])
        self._status_filter.filter_changed.connect(self._on_filter_changed)
        layout.addWidget(self._status_filter)

        # Priority filter
        self._priority_filter = FilterDropdown("Priority", [
            ("LOW", "Low"),
            ("MEDIUM", "Medium"),
            ("HIGH", "High"),
            ("CRITICAL", "Critical"),
        ])
        self._priority_filter.filter_changed.connect(self._on_filter_changed)
        layout.addWidget(self._priority_filter)

        layout.addStretch()

        # Quick actions
        self._jump_btn = QPushButton("⎯⊙ Jump to Current")
        self._jump_btn.setFont(Fonts.label(10))
        self._jump_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._jump_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {c.ACCENT};
                border: none;
                padding: 4px 8px;
            }}
            QPushButton:hover {{
                color: {c.ACCENT_HOVER};
                text-decoration: underline;
            }}
        """)
        self._jump_btn.clicked.connect(self.jump_to_current.emit)
        layout.addWidget(self._jump_btn)

        # Clear filters button (hidden when no filters active)
        self._clear_btn = QPushButton("✕ Clear Filters")
        self._clear_btn.setFont(Fonts.label(10))
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {c.TEXT_TERTIARY};
                border: none;
                padding: 4px 8px;
            }}
            QPushButton:hover {{
                color: {c.TEXT_PRIMARY};
            }}
        """)
        self._clear_btn.clicked.connect(self._clear_filters)
        self._clear_btn.setVisible(False)
        layout.addWidget(self._clear_btn)

    def _on_search_changed(self, text: str):
        self._filters.search_text = text
        self._update_clear_button()
        self.filter_changed.emit(self._filters)

    def _on_filter_changed(self):
        self._filters.origins = self._origin_filter.get_selected()
        self._filters.statuses = self._status_filter.get_selected()
        self._filters.priorities = self._priority_filter.get_selected()
        self._update_clear_button()
        self.filter_changed.emit(self._filters)

    def _update_clear_button(self):
        self._clear_btn.setVisible(not self._filters.is_default())

    def _clear_filters(self):
        self._search.clear()
        self._origin_filter.select_all()
        self._status_filter.select_all()
        self._priority_filter.select_all()
        self._filters = TimelineFilters()
        self._update_clear_button()
        self.filter_changed.emit(self._filters)

    def get_filters(self) -> TimelineFilters:
        return self._filters
