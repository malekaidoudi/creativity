"""Custom title bar for frameless window.

macOS-style with close/minimize/maximize traffic lights.
"""
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QSizePolicy, QFrame
)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QMouseEvent, QPaintEvent, QPainter, QColor, QFont

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts
from ..design.icons import Icons


class WindowControlButton(QPushButton):
    """Circular window control button (close/minimize/maximize)."""

    def __init__(self, color: str, hover_color: str, icon_color: str = "#1A1B1E", parent=None):
        super().__init__(parent)
        self._base_color = color
        self._hover_color = hover_color
        self._icon_color = icon_color
        self.setFixedSize(12, 12)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("border: none; background: transparent;")

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.underMouse():
            painter.setBrush(QColor(self._hover_color))
        else:
            painter.setBrush(QColor(self._base_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(self.rect())

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()


class TitleBar(QWidget):
    """Custom title bar for frameless main window."""

    window_move = Signal(QPoint)
    window_move_delta = Signal(QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos = None
        self.setFixedHeight(s.TITLE_BAR_HEIGHT)
        self.setCursor(Qt.CursorShape.ArrowCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)

        # ── Traffic lights (macOS style) ──
        lights = QHBoxLayout()
        lights.setSpacing(8)

        self.btn_close = WindowControlButton("#FF5F57", "#FF4444")
        self.btn_minimize = WindowControlButton("#FEBC2E", "#FFAA00")
        self.btn_maximize = WindowControlButton("#28C840", "#22AA33")

        lights.addWidget(self.btn_close)
        lights.addWidget(self.btn_minimize)
        lights.addWidget(self.btn_maximize)
        layout.addLayout(lights)

        # ── Spacer / Drag area ──
        drag_area = QWidget()
        drag_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(drag_area, 1)

        # ── App title ──
        self.title_label = QLabel("AI Orchestrator")
        self.title_label.setFont(Fonts.label(12))
        self.title_label.setStyleSheet(f"color: {c.TEXT_SECONDARY};")
        layout.addWidget(self.title_label)

        # ── Project pill ──
        self.project_pill = QFrame()
        self.project_pill.setStyleSheet(f"""
            QFrame {{
                background-color: {c.BG_TERTIARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: {s.RADIUS_SM}px;
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                font-size: 12px;
                font-weight: 500;
            }}
        """)
        pill_layout = QHBoxLayout(self.project_pill)
        pill_layout.setContentsMargins(8, 4, 12, 4)
        pill_layout.setSpacing(6)

        self.project_icon = QLabel()
        self.project_icon.setPixmap(Icons.folder(14, c.TEXT_SECONDARY).pixmap(14, 14))
        pill_layout.addWidget(self.project_icon)

        self.project_name_label = QLabel("")
        self.project_name_label.setFont(Fonts.label(12))
        pill_layout.addWidget(self.project_name_label)

        self.project_pill.hide()
        layout.addWidget(self.project_pill)

        # ── Right spacer ──
        layout.addStretch()

        # ── Command palette hint ──
        cmd_hint = QLabel("⌘K")
        cmd_hint.setFont(Fonts.caption(11))
        cmd_hint.setStyleSheet(
            f"color: {c.TEXT_TERTIARY};"
            f"background: {c.BG_TERTIARY};"
            f"border: 1px solid {c.BORDER_SUBTLE};"
            f"border-radius: {s.RADIUS_SM}px;"
            f"padding: 2px 6px;"
        )
        layout.addWidget(cmd_hint)

        self.setStyleSheet(f"background-color: {c.BG_SECONDARY};")

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            self.window().move(new_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_maximize()

    def _toggle_maximize(self):
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()

    def set_project_name(self, name: str):
        """Show or hide the project pill with the given name."""
        if name:
            self.project_name_label.setText(name)
            self.project_pill.show()
            self.title_label.setText("AI Orchestrator")
        else:
            self.project_pill.hide()
            self.title_label.setText("AI Orchestrator")
