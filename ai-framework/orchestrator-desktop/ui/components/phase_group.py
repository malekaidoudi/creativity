"""PhaseGroup component — collapsible accordion for workflow phases.

V3.2 COMPONENT
Renders a single phase as a collapsible accordion with:
- Phase name and identifier
- Progress percentage
- Completion count
- Current status indicator
- Nested task list

RULES:
- Completed phases: collapsed by default
- Current phase: expanded automatically
- Future phases: collapsed by default
- UI state only — no workflow data modification
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton
)
from PySide6.QtCore import Qt, Signal, Property, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts


class PhaseHeader(QWidget):
    """Clickable header for phase accordion."""

    clicked = Signal()

    def __init__(
        self,
        phase_id: str,
        phase_name: str,
        completed: int,
        total: int,
        is_current: bool = False,
        parent=None
    ):
        super().__init__(parent)
        self._expanded = False
        self._is_current = is_current
        self._phase_id = phase_id

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(48)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(12)

        # Expand/collapse chevron
        self._chevron = QLabel("▶")
        self._chevron.setFixedWidth(16)
        self._chevron.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 10px;")
        layout.addWidget(self._chevron)

        # Phase indicator dot
        dot_color = c.ACCENT if is_current else c.SUCCESS if completed == total else c.TEXT_TERTIARY
        self._dot = QLabel("●")
        self._dot.setStyleSheet(f"color: {dot_color}; font-size: 12px;")
        self._dot.setFixedWidth(16)
        layout.addWidget(self._dot)

        # Phase ID
        id_label = QLabel(phase_id)
        id_label.setFont(Fonts.label(11))
        id_label.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        id_label.setFixedWidth(80)
        layout.addWidget(id_label)

        # Phase name
        name_label = QLabel(phase_name)
        name_label.setFont(Fonts.heading(13))
        name_style = f"color: {c.TEXT_PRIMARY};" if is_current else f"color: {c.TEXT_SECONDARY};"
        name_label.setStyleSheet(name_style)
        layout.addWidget(name_label, 1)

        # Progress
        progress = int((completed / total) * 100) if total > 0 else 0
        progress_text = f"{completed}/{total}"

        self._progress_label = QLabel(progress_text)
        self._progress_label.setFont(Fonts.label(11))
        self._progress_label.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        layout.addWidget(self._progress_label)

        # Progress bar
        self._progress_bar = QWidget()
        self._progress_bar.setFixedSize(60, 4)
        self._progress_bar.setStyleSheet(f"""
            background-color: {c.BG_QUATERNARY};
            border-radius: 2px;
        """)

        self._progress_fill = QWidget(self._progress_bar)
        fill_width = int(60 * progress / 100)
        fill_color = c.SUCCESS if progress == 100 else c.ACCENT if is_current else c.TEXT_TERTIARY
        self._progress_fill.setFixedSize(fill_width, 4)
        self._progress_fill.setStyleSheet(f"""
            background-color: {fill_color};
            border-radius: 2px;
        """)
        layout.addWidget(self._progress_bar)

        # Percentage
        pct_label = QLabel(f"{progress}%")
        pct_label.setFont(Fonts.label(11))
        pct_color = c.SUCCESS if progress == 100 else c.ACCENT if is_current else c.TEXT_TERTIARY
        pct_label.setStyleSheet(f"color: {pct_color};")
        pct_label.setFixedWidth(36)
        pct_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(pct_label)

        # Styling
        self._update_style()

    def _update_style(self):
        border_color = c.ACCENT if self._is_current else c.BORDER_SUBTLE
        bg = c.BG_TERTIARY if self._is_current else c.BG_SECONDARY
        self.setStyleSheet(f"""
            PhaseHeader {{
                background-color: {bg};
                border: 1px solid {border_color};
                border-radius: 6px;
            }}
            PhaseHeader:hover {{
                background-color: {c.BG_QUATERNARY};
            }}
        """)

    def set_expanded(self, expanded: bool):
        self._expanded = expanded
        self._chevron.setText("▼" if expanded else "▶")

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class PhaseGroup(QWidget):
    """Collapsible accordion container for a workflow phase."""

    def __init__(
        self,
        phase_id: str,
        phase_name: str,
        is_current: bool = False,
        is_completed: bool = False,
        parent=None
    ):
        super().__init__(parent)
        self._phase_id = phase_id
        self._is_current = is_current
        self._is_completed = is_completed
        self._task_widgets = []
        self._completed_count = 0
        self._total_count = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(0)

        # Header (will be created after tasks are added)
        self._header = None

        # Content container (collapsible)
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(28, 8, 0, 0)
        self._content_layout.setSpacing(0)

        self._layout = layout

    def add_task_widget(self, widget: QWidget, is_completed: bool = False):
        """Add a task widget to this phase."""
        self._task_widgets.append(widget)
        self._content_layout.addWidget(widget)
        self._total_count += 1
        if is_completed:
            self._completed_count += 1

    def finalize(self):
        """Call after all tasks are added to create the header."""
        # Create header with counts
        self._header = PhaseHeader(
            phase_id=self._phase_id,
            phase_name=self._phase_id,  # Will be overridden if we have a proper name
            completed=self._completed_count,
            total=self._total_count,
            is_current=self._is_current,
        )
        self._header.clicked.connect(self._toggle)

        # Insert header at top
        self._layout.insertWidget(0, self._header)
        self._layout.addWidget(self._content)

        # Set initial state
        should_expand = self._is_current or (not self._is_completed and self._total_count > 0)
        self._set_expanded(should_expand)

    def _toggle(self):
        self._set_expanded(not self._content.isVisible())

    def _set_expanded(self, expanded: bool):
        self._content.setVisible(expanded)
        if self._header:
            self._header.set_expanded(expanded)

    def expand(self):
        self._set_expanded(True)

    def collapse(self):
        self._set_expanded(False)

    def is_expanded(self) -> bool:
        return self._content.isVisible()

    def scroll_to_current(self):
        """Ensure this phase is visible and expanded if it contains current task."""
        if self._is_current:
            self.expand()
