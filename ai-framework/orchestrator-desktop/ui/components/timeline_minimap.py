"""TimelineMiniMap — compact vertical navigation showing phase segments and viewport state."""
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush

from ..design import colors as c


class TimelineMiniMap(QWidget):
    """Compact vertical overview of phase boundaries.

    Handles:
    - Custom painting of proportional phase segments
    - Viewport drag/click to scroll
    - Active phase highlighting
    """

    scroll_to_ratio = Signal(float)  # Emits 0.0 to 1.0 scroll ratio

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._segments = []
        self._viewport_pos = 0.0
        self._viewport_size = 0.1
        self._dragging = False

    def set_segments(self, segments: list[dict]):
        """Set segments representing the visible phases.

        segments: list of dict:
        - "id": str (phase ID)
        - "weight": float (relative vertical size, e.g., task count + 1 for header)
        - "is_current": bool
        - "is_completed": bool
        """
        total_weight = sum(s["weight"] for s in segments)
        if total_weight == 0:
            self._segments = []
            self.update()
            return

        self._segments = []
        current_y = 0.0
        for s in segments:
            h = s["weight"] / total_weight
            self._segments.append({
                "id": s["id"],
                "y": current_y,
                "h": h,
                "is_current": s["is_current"],
                "is_completed": s["is_completed"],
            })
            current_y += h

        self.update()

    def set_viewport(self, position: float, size: float):
        """Update viewport position and size relative ratios (0.0 to 1.0)."""
        self._viewport_pos = max(0.0, min(1.0 - size, position))
        self._viewport_size = max(0.01, min(1.0, size))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background
        painter.fillRect(0, 0, w, h, QColor(c.BG_SECONDARY))

        # Draw Phase Segments
        for seg in self._segments:
            seg_y = int(seg["y"] * h)
            seg_h = max(2, int(seg["h"] * h))

            # Select color
            if seg["is_current"]:
                fill_color = QColor(c.ACCENT_SUBTLE)
                border_color = QColor(c.ACCENT)
            elif seg["is_completed"]:
                fill_color = QColor(c.SUCCESS_SUBTLE)
                border_color = QColor(c.SUCCESS)
            else:
                fill_color = QColor(c.BG_QUATERNARY)
                border_color = QColor(c.BORDER_SUBTLE)

            # Draw block
            painter.fillRect(4, seg_y + 1, w - 8, seg_h - 2, fill_color)
            painter.setPen(QPen(border_color, 1))
            painter.drawRect(4, seg_y + 1, w - 8, seg_h - 2)

            # Draw tiny label for phase ID
            painter.setPen(QColor(c.TEXT_SECONDARY))
            font = painter.font()
            font.setPointSize(8)
            font.setBold(True)
            painter.setFont(font)
            # Center label inside segment if there is enough height
            if seg_h > 14:
                painter.drawText(
                    QRectF(6, seg_y + 1, w - 12, seg_h - 2),
                    Qt.AlignmentFlag.AlignCenter,
                    seg["id"]
                )

        # Draw Viewport Frame Indicator
        vp_y = int(self._viewport_pos * h)
        vp_h = max(8, int(self._viewport_size * h))

        # Viewport tint overlay
        tint_brush = QBrush(QColor(16, 185, 129, 20))  # Accent tinted
        painter.fillRect(0, vp_y, w, vp_h, tint_brush)

        # Viewport border
        painter.setPen(QPen(QColor(c.ACCENT), 2, Qt.PenStyle.SolidLine))
        painter.drawRect(1, vp_y, w - 2, vp_h)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._handle_mouse(event.position().y())

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._handle_mouse(event.position().y())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False

    def _handle_mouse(self, y_pos):
        h = self.height()
        if h <= 0:
            return
        ratio = max(0.0, min(1.0, y_pos / h))
        # Center viewport around click if possible
        ratio_centered = ratio - (self._viewport_size / 2.0)
        self.scroll_to_ratio.emit(max(0.0, min(1.0 - self._viewport_size, ratio_centered)))
