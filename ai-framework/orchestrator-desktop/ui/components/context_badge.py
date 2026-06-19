"""ContextBadge component — highlights current execution context.

V3.2 COMPONENT
Visual indicator for the currently active workflow item.

Features:
- Purple accent border/glow
- "CURRENT" badge
- Automatic scroll into view on load
- Respects manual user scrolling
"""
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QPen

from ..design import colors as c
from ..design.typography import Fonts


class ContextBadge(QLabel):
    """Small badge indicating current context."""

    def __init__(self, text: str = "CURRENT", parent=None):
        super().__init__(text, parent)
        self.setFont(Fonts.label(9))
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(18)
        self.setContentsMargins(6, 2, 6, 2)
        self.setStyleSheet(f"""
            ContextBadge {{
                background-color: {c.ACCENT};
                color: {c.TEXT_PRIMARY};
                border-radius: 4px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }}
        """)


class CurrentContextWrapper(QFrame):
    """Wrapper that adds current context highlighting to any widget."""

    def __init__(self, child_widget: QWidget, parent=None):
        super().__init__(parent)
        self._child = child_widget
        self._auto_scrolled = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Container for the child + badge
        inner = QWidget()
        inner_layout = QHBoxLayout(inner)
        inner_layout.setContentsMargins(8, 4, 8, 4)
        inner_layout.setSpacing(8)

        inner_layout.addWidget(child_widget, 1)

        self._badge = ContextBadge()
        inner_layout.addWidget(self._badge)

        layout.addWidget(inner)

        # Styling with accent border
        self.setStyleSheet(f"""
            CurrentContextWrapper {{
                background-color: rgba(99, 102, 241, 0.08);
                border: 2px solid {c.ACCENT};
                border-radius: 8px;
            }}
        """)

    def scroll_into_view(self):
        """Scroll this widget into view if not already visible."""
        if self._auto_scrolled:
            return

        # Use a timer to ensure layout is complete
        QTimer.singleShot(100, self._do_scroll)

    def _do_scroll(self):
        if self._auto_scrolled:
            return

        # Find scroll area parent
        parent = self.parent()
        while parent:
            if hasattr(parent, 'ensureWidgetVisible'):
                parent.ensureWidgetVisible(self, 50, 50)
                self._auto_scrolled = True
                break
            parent = parent.parent() if hasattr(parent, 'parent') else None

    def mark_user_scrolled(self):
        """Mark that user has manually scrolled, disable auto-scroll."""
        self._auto_scrolled = True


class CurrentTaskIndicator(QWidget):
    """Standalone indicator showing current task info."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(32)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)

        # Icon
        icon = QLabel("●")
        icon.setStyleSheet(f"color: {c.ACCENT}; font-size: 10px;")
        layout.addWidget(icon)

        # Label
        label = QLabel("Current:")
        label.setFont(Fonts.label(11))
        label.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        layout.addWidget(label)

        # Task name
        self._task_label = QLabel("—")
        self._task_label.setFont(Fonts.label(12))
        self._task_label.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 600;")
        layout.addWidget(self._task_label, 1)

        # Badge
        self._badge = ContextBadge()
        layout.addWidget(self._badge)

        self.setStyleSheet(f"""
            CurrentTaskIndicator {{
                background-color: {c.ACCENT_SUBTLE};
                border: 1px solid {c.ACCENT};
                border-radius: 6px;
            }}
        """)

    def set_task(self, task_id: str, task_name: str):
        display = f"{task_id} — {task_name}" if task_id else task_name
        self._task_label.setText(display)

    def clear(self):
        self._task_label.setText("—")
