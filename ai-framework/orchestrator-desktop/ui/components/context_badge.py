"""ContextBadge component — highlights current execution context.

V3.2 COMPONENT
Visual indicator for the currently active workflow item.

Features:
- Purple accent border/glow
- "CURRENT" badge
- Automatic scroll into view on load
- Respects manual user scrolling
"""
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt, QTimer, QRectF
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


class TaskProgressTimeline(QWidget):
    """Elegant horizontal timeline widget representing task workflow stages."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self._current_step_idx = -1
        self._steps = [
            {"id": "plan", "label": "Planification"},
            {"id": "validation_plan", "label": "Validation Plan"},
            {"id": "dev", "label": "Implémentation"},
            {"id": "revue", "label": "Revue & Correction"},
            {"id": "finalisation", "label": "Finalisation"}
        ]

    def set_workflow_step(self, step_id: str):
        if not step_id:
            self._current_step_idx = -1
        elif step_id in ("PROMPT-001", "PROMPT-001_CORRECTION"):
            self._current_step_idx = 0
        elif step_id == "PROMPT-002":
            self._current_step_idx = 1
        elif step_id in ("PROMPT-003", "PROMPT-003_CORRECTION"):
            self._current_step_idx = 2
        elif step_id == "PROMPT-004":
            self._current_step_idx = 3
        elif step_id in ("PROMPT-005", "PROMPT-005_CORRECTION"):
            self._current_step_idx = 4
        else:
            self._current_step_idx = -1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        
        left_margin = 50
        right_margin = 50
        node_y = 12
        
        num_steps = len(self._steps)
        if num_steps <= 1:
            return

        dx = (w - (left_margin + right_margin)) / (num_steps - 1)

        # 1. Draw connection line
        # Draw background line (future/subtle)
        pen_bg = QPen(QColor(c.BORDER_SUBTLE), 2)
        painter.setPen(pen_bg)
        painter.drawLine(left_margin, node_y, w - right_margin, node_y)

        # Draw active/completed progress line
        if self._current_step_idx >= 0:
            pen_active = QPen(QColor(c.ACCENT), 2)
            painter.setPen(pen_active)
            active_end_x = left_margin + min(self._current_step_idx, num_steps - 1) * dx
            painter.drawLine(left_margin, node_y, active_end_x, node_y)

        # 2. Draw nodes and labels
        for i, step in enumerate(self._steps):
            cx = left_margin + i * dx
            
            is_completed = i < self._current_step_idx
            is_current = i == self._current_step_idx
            is_future = i > self._current_step_idx

            # Draw circle
            if is_completed:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(c.ACCENT))
                painter.drawEllipse(cx - 5, node_y - 5, 10, 10)
            elif is_current:
                painter.setPen(Qt.PenStyle.NoPen)
                # Outer glow
                painter.setBrush(QColor(99, 102, 241, 50))
                painter.drawEllipse(cx - 9, node_y - 9, 18, 18)
                # Inner active circle
                painter.setBrush(QColor(c.ACCENT))
                painter.drawEllipse(cx - 5, node_y - 5, 10, 10)
            else:
                pen_future = QPen(QColor(c.BORDER_DEFAULT), 2)
                painter.setPen(pen_future)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(cx - 5, node_y - 5, 10, 10)

            # Draw label text
            label_text = step["label"]
            font = Fonts.caption(9)
            if is_current:
                font.setBold(True)
                painter.setPen(QColor(c.TEXT_PRIMARY))
            elif is_completed:
                painter.setPen(QColor(c.TEXT_SECONDARY))
            else:
                painter.setPen(QColor(c.TEXT_TERTIARY))
                
            painter.setFont(font)
            fm = painter.fontMetrics()
            text_w = fm.horizontalAdvance(label_text)
            painter.drawText(cx - text_w // 2, node_y + 20, label_text)


class CurrentTaskIndicator(QWidget):
    """Standalone indicator showing current task info."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(85)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 8, 12, 8)
        self.main_layout.setSpacing(6)

        # Top row: Task name and badge
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)

        # Icon
        icon = QLabel("●")
        icon.setStyleSheet(f"color: {c.ACCENT}; font-size: 10px;")
        top_row.addWidget(icon)

        # Label
        label = QLabel("Current:")
        label.setFont(Fonts.label(11))
        label.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
        top_row.addWidget(label)

        # Task name
        self._task_label = QLabel("—")
        self._task_label.setFont(Fonts.label(12))
        self._task_label.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 600;")
        top_row.addWidget(self._task_label, 1)

        # Badge
        self._badge = ContextBadge()
        top_row.addWidget(self._badge)

        self.main_layout.addLayout(top_row)

        # Divider line
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet(f"background-color: rgba(99, 102, 241, 0.15); max-height: 1px;")
        self.main_layout.addWidget(divider)

        # TaskProgressTimeline
        self.timeline = TaskProgressTimeline()
        self.main_layout.addWidget(self.timeline)

        self.setStyleSheet(f"""
            CurrentTaskIndicator {{
                background-color: {c.ACCENT_SUBTLE};
                border: 1px solid {c.ACCENT};
                border-radius: 6px;
            }}
        """)

    def set_task(self, task_id: str, task_name: str, workflow_step: str = ""):
        display = f"{task_id} — {task_name}" if task_id else task_name
        self._task_label.setText(display)
        self.timeline.set_workflow_step(workflow_step)

    def clear(self):
        self._task_label.setText("—")
        self.timeline.set_workflow_step("")
