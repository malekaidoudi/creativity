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


class PhaseHeader(QFrame):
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
        self.setObjectName("phaseHeader")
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
        self._dot = QLabel("●")
        self._dot.setFixedWidth(16)
        self._dot.setFont(Fonts.label(12))
        layout.addWidget(self._dot)

        # Phase ID
        self._id_label = QLabel(phase_id)
        self._id_label.setFont(Fonts.label(11))
        self._id_label.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        self._id_label.setFixedWidth(80)
        layout.addWidget(self._id_label)

        # Phase name
        self._name_label = QLabel(phase_name)
        self._name_label.setFont(Fonts.heading(13))
        layout.addWidget(self._name_label, 1)

        # Progress
        self._progress_label = QLabel("")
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
        self._progress_fill.setStyleSheet(f"""
            border-radius: 2px;
        """)
        layout.addWidget(self._progress_bar)

        # Percentage
        self._pct_label = QLabel("")
        self._pct_label.setFont(Fonts.label(11))
        self._pct_label.setFixedWidth(36)
        self._pct_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self._pct_label)

        # Initialize bind cache
        self._bound_phase_id = None
        self._bound_completed = None
        self._bound_total = None
        self._bound_is_current = None
        self._bound_expanded = None
        self._bound_fill_color = None
        self._rendered_as_current = None

        # Bind initial content
        self.bind(phase_id, phase_name, completed, total, is_current, False)

    def bind(
        self,
        phase_id: str,
        phase_name: str,
        completed: int,
        total: int,
        is_current: bool = False,
        expanded: bool = False,
        depth: int = 0
    ):
        from PySide6.QtGui import QColor, QPalette
        
        # Check if values changed (O(1) exit check)
        if (
            self._bound_phase_id == phase_id
            and self._bound_completed == completed
            and self._bound_total == total
            and self._bound_is_current == is_current
            and self._bound_expanded == expanded
            and getattr(self, "_bound_depth", None) == depth
        ):
            return

        self._bound_phase_id = phase_id
        self._bound_completed = completed
        self._bound_total = total
        self._bound_is_current = is_current
        self._bound_expanded = expanded
        self._bound_depth = depth

        left_margin = 12 + depth * 20
        self.layout().setContentsMargins(left_margin, 0, 12, 0)

        self._phase_id = phase_id
        self._is_current = is_current
        self._id_label.setText(phase_id)
        self._name_label.setText(phase_name)

        progress = int((completed / total) * 100) if total > 0 else 0
        self._progress_label.setText(f"{completed}/{total}")

        # Update progress bar
        fill_width = int(60 * progress / 100)
        self._progress_fill.setFixedSize(fill_width, 4)
        fill_color = c.SUCCESS if progress == 100 else c.ACCENT if is_current else c.TEXT_TERTIARY
        
        if self._bound_fill_color != fill_color:
            self._bound_fill_color = fill_color
            self._progress_fill.setStyleSheet(f"background-color: {fill_color}; border-radius: 2px;")

        # Update percent label
        self._pct_label.setText(f"{progress}%")
        pct_color = c.SUCCESS if progress == 100 else c.ACCENT if is_current else c.TEXT_TERTIARY
        
        pal = self._pct_label.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(pct_color))
        self._pct_label.setPalette(pal)

        # Update indicator dot
        dot_color = c.ACCENT if is_current else c.SUCCESS if completed == total else c.TEXT_TERTIARY
        pal = self._dot.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(dot_color))
        self._dot.setPalette(pal)

        name_color = c.TEXT_PRIMARY if is_current else c.TEXT_SECONDARY
        pal = self._name_label.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(name_color))
        self._name_label.setPalette(pal)

        # Only update stylesheet when is_current changes
        if self._rendered_as_current != is_current:
            self._rendered_as_current = is_current
            self._update_style()
            
        self.set_expanded(expanded)
        self._update_column_visibilities()

    def _update_style(self):
        border_color = c.ACCENT if self._is_current else c.BORDER_SUBTLE
        bg = c.BG_TERTIARY if self._is_current else c.BG_SECONDARY
        self.setStyleSheet(f"""
            QFrame#phaseHeader {{
                background-color: {bg};
                border: 1px solid {border_color};
                border-radius: 6px;
            }}
            QFrame#phaseHeader:hover {{
                background-color: {c.BG_QUATERNARY};
            }}
        """)

    def set_expanded(self, expanded: bool):
        self._expanded = expanded
        self._chevron.setText("▼" if expanded else "▶")

    def _update_column_visibilities(self):
        w = self.width()
        show_details = w > s.BREAKPOINT_NARROW
        show_medium = w > s.BREAKPOINT_ULTRA_NARROW

        self._id_label.setVisible(show_details)
        self._progress_label.setVisible(show_details)
        self._progress_bar.setVisible(show_medium)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_column_visibilities()

    def minimumSizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(100, 48)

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
