"""Toast notification component.

Slides in from the top-right, auto-dismisses.
"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint, QEasingCurve
from PySide6.QtGui import QPaintEvent, QPainter, QColor

from ..design import colors as c
from ..design import spacing as s
from ..design.icons import Icons


class Toast(QFrame):
    """Elegant toast notification."""

    VARIANTS = {
        "success": (c.SUCCESS, c.SUCCESS_SUBTLE, "✓"),
        "warning": (c.WARNING, c.WARNING_SUBTLE, "!"),
        "error": (c.ERROR, c.ERROR_SUBTLE, "✕"),
        "info": (c.INFO, c.INFO_SUBTLE, "i"),
    }

    def __init__(self, message: str, variant: str = "info", duration: int = None, parent=None):
        super().__init__(parent)
        self.setObjectName("toast")
        self._message = message
        self._variant = variant
        if duration is None:
            self._duration = max(3000, 2000 + len(message) * 35)
        else:
            self._duration = duration
        self._setup_ui()
        self._setup_animations()
        
        # Sizing: Compute dynamic height based on wrapped text length at 320px width
        self.setFixedWidth(320)
        fm = self.fontMetrics()
        # Available text width = 320 - margins(14*2) - spacing/close/icon(52) = 240
        rect = fm.boundingRect(0, 0, 240, 10000, Qt.TextFlag.TextWordWrap, self._message)
        self.setFixedHeight(max(48, rect.height() + 24))

    def _setup_ui(self):
        fg, bg, icon_text = self.VARIANTS.get(self._variant, self.VARIANTS["info"])

        self.setStyleSheet(f"""
            QFrame#toast {{
                background-color: {c.BG_TERTIARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-left: 3px solid {fg};
                border-radius: {s.RADIUS_MD}px;
                padding: 2px;
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                background-color: transparent;
                font-size: 13px;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        # Icon
        icon = QLabel(icon_text)
        icon.setStyleSheet(f"color: {fg}; font-size: 14px; font-weight: bold;")
        layout.addWidget(icon)

        # Message
        msg = QLabel(self._message)
        msg.setWordWrap(True)
        layout.addWidget(msg, 1)

        # Close button
        close_btn = QPushButton("✕")
        close_btn.setStyleSheet(f"""
            QPushButton {{
                color: {c.TEXT_TERTIARY};
                background: transparent;
                border: none;
                font-size: 12px;
                padding: 2px 6px;
            }}
            QPushButton:hover {{
                color: {c.TEXT_PRIMARY};
            }}
        """)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.dismiss)
        layout.addWidget(close_btn)

    def _setup_animations(self):
        self._show_anim = QPropertyAnimation(self, b"pos")
        self._show_anim.setDuration(300)
        self._show_anim.setEasingCurve(QEasingCurve.Type.OutBack)

        self._hide_anim = QPropertyAnimation(self, b"pos")
        self._hide_anim.setDuration(200)
        self._hide_anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self._hide_anim.finished.connect(self.deleteLater)

        # Auto dismiss
        QTimer.singleShot(self._duration, self.dismiss)

    def show_at(self, pos: QPoint):
        self.move(pos)
        self.show()
        self.raise_()

    def dismiss(self):
        if self._hide_anim.state() == QPropertyAnimation.State.Running:
            return
        end_pos = self.pos()
        end_pos.setX(end_pos.x() + 40)
        self._hide_anim.setStartValue(self.pos())
        self._hide_anim.setEndValue(end_pos)
        self._hide_anim.start()


class ToastManager:
    """Manages toast positioning and queue."""

    def __init__(self, parent_widget):
        self._parent = parent_widget
        self._toasts = []
        self._y_offset = 60
        self._gap = 12

    def show(self, message: str, variant: str = "info", duration: int = None):
        toast = Toast(message, variant, duration, self._parent)
        toast.adjustSize()
        toast.show()
        toast.raise_()

        # Position at top-right
        parent_rect = self._parent.rect()
        x = parent_rect.width() - toast.width() - 20
        y = self._y_offset + len(self._toasts) * (toast.height() + self._gap)
        toast.move(x, y)

        self._toasts.append(toast)
        toast._hide_anim.finished.connect(lambda: self._remove_toast(toast))

        # Slide in
        start_pos = QPoint(x + 40, y)
        end_pos = QPoint(x, y)
        toast._show_anim.setStartValue(start_pos)
        toast._show_anim.setEndValue(end_pos)
        toast._show_anim.start()

    def _remove_toast(self, toast):
        if toast in self._toasts:
            self._toasts.remove(toast)
        self._reposition()

    def _reposition(self):
        for i, toast in enumerate(self._toasts):
            y = self._y_offset + i * (toast.height() + self._gap)
            toast.move(toast.pos().x(), y)
