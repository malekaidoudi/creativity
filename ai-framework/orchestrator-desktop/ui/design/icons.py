"""Icon service using QPainter primitives.

Draws clean vector icons without QtSvg dependency.
"""
from PySide6.QtGui import QPainter, QPixmap, QIcon, QColor, QPen
from PySide6.QtCore import Qt, QSize, QRectF, QPointF


def _draw_icon(draw_fn, size: int = 16, color: str = "#A1A1AA") -> QPixmap:
    """Render a draw function to a QPixmap."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidth(2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    draw_fn(painter, size)
    painter.end()
    return pixmap


class Icons:
    """Icon factory. Returns QIcon for common UI elements."""

    SIZE_SM = 14
    SIZE_MD = 16
    SIZE_LG = 20
    SIZE_XL = 24

    @classmethod
    def home(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(4*m), int(12*m), int(12*m), int(4*m))
            p.drawLine(int(12*m), int(4*m), int(20*m), int(12*m))
            p.drawLine(int(20*m), int(12*m), int(20*m), int(20*m))
            p.drawLine(int(20*m), int(20*m), int(16*m), int(20*m))
            p.drawLine(int(16*m), int(20*m), int(16*m), int(15*m))
            p.drawLine(int(16*m), int(15*m), int(8*m), int(15*m))
            p.drawLine(int(8*m), int(15*m), int(8*m), int(20*m))
            p.drawLine(int(8*m), int(20*m), int(4*m), int(20*m))
            p.drawLine(int(4*m), int(20*m), int(4*m), int(12*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def folder(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(3*m), int(6*m), int(10*m), int(6*m))
            p.drawLine(int(10*m), int(6*m), int(12*m), int(4*m))
            p.drawLine(int(12*m), int(4*m), int(21*m), int(4*m))
            p.drawLine(int(21*m), int(4*m), int(21*m), int(20*m))
            p.drawLine(int(21*m), int(20*m), int(3*m), int(20*m))
            p.drawLine(int(3*m), int(20*m), int(3*m), int(6*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def clipboard(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawRect(int(6*m), int(4*m), int(12*m), int(16*m))
            p.drawLine(int(9*m), int(4*m), int(9*m), int(2*m))
            p.drawLine(int(15*m), int(4*m), int(15*m), int(2*m))
            p.drawLine(int(9*m), int(2*m), int(15*m), int(2*m))
            p.drawLine(int(8*m), int(9*m), int(16*m), int(9*m))
            p.drawLine(int(8*m), int(13*m), int(16*m), int(13*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def send(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(3*m), int(12*m), int(21*m), int(3*m))
            p.drawLine(int(21*m), int(3*m), int(16*m), int(21*m))
            p.drawLine(int(16*m), int(21*m), int(12*m), int(13*m))
            p.drawLine(int(12*m), int(13*m), int(3*m), int(12*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def play(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(5*m), int(4*m), int(19*m), int(12*m))
            p.drawLine(int(19*m), int(12*m), int(5*m), int(20*m))
            p.drawLine(int(5*m), int(20*m), int(5*m), int(4*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def refresh(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawArc(int(3*m), int(3*m), int(18*m), int(18*m), 45*16, 270*16)
            p.drawLine(int(20*m), int(6*m), int(20*m), int(10*m))
            p.drawLine(int(20*m), int(6*m), int(16*m), int(6*m))
            p.drawLine(int(4*m), int(18*m), int(4*m), int(14*m))
            p.drawLine(int(4*m), int(18*m), int(8*m), int(18*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def check(cls, size: int = SIZE_MD, color: str = "#22C55E") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(5*m), int(12*m), int(10*m), int(17*m))
            p.drawLine(int(10*m), int(17*m), int(19*m), int(7*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def warning(cls, size: int = SIZE_MD, color: str = "#F59E0B") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(12*m), int(4*m), int(21*m), int(20*m))
            p.drawLine(int(21*m), int(20*m), int(3*m), int(20*m))
            p.drawLine(int(3*m), int(20*m), int(12*m), int(4*m))
            p.drawLine(int(12*m), int(10*m), int(12*m), int(14*m))
            p.drawPoint(int(12*m), int(17*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def x_close(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(6*m), int(6*m), int(18*m), int(18*m))
            p.drawLine(int(18*m), int(6*m), int(6*m), int(18*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def minus(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(5*m), int(12*m), int(19*m), int(12*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def maximize(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawRect(int(5*m), int(5*m), int(14*m), int(14*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def search(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawEllipse(int(5*m), int(5*m), int(10*m), int(10*m))
            p.drawLine(int(14*m), int(14*m), int(20*m), int(20*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def chevron_right(cls, size: int = SIZE_SM, color: str = "#71717A") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(9*m), int(6*m), int(15*m), int(12*m))
            p.drawLine(int(15*m), int(12*m), int(9*m), int(18*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def chevron_down(cls, size: int = SIZE_SM, color: str = "#71717A") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(6*m), int(9*m), int(12*m), int(15*m))
            p.drawLine(int(12*m), int(15*m), int(18*m), int(9*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def settings(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawEllipse(int(10*m), int(10*m), int(4*m), int(4*m))
            p.drawArc(int(6*m), int(6*m), int(12*m), int(12*m), 0, 360*16)
            p.drawLine(int(12*m), int(2*m), int(12*m), int(6*m))
            p.drawLine(int(12*m), int(18*m), int(12*m), int(22*m))
            p.drawLine(int(2*m), int(12*m), int(6*m), int(12*m))
            p.drawLine(int(18*m), int(12*m), int(22*m), int(12*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def activity(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(3*m), int(18*m), int(8*m), int(18*m))
            p.drawLine(int(8*m), int(18*m), int(11*m), int(8*m))
            p.drawLine(int(11*m), int(8*m), int(15*m), int(16*m))
            p.drawLine(int(15*m), int(16*m), int(18*m), int(5*m))
            p.drawLine(int(18*m), int(5*m), int(21*m), int(14*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def sparkle(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawLine(int(12*m), int(2*m), int(12*m), int(22*m))
            p.drawLine(int(2*m), int(12*m), int(22*m), int(12*m))
            p.drawLine(int(6*m), int(6*m), int(18*m), int(18*m))
            p.drawLine(int(18*m), int(6*m), int(6*m), int(18*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def command(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            p.drawRect(int(3*m), int(3*m), int(6*m), int(6*m))
            p.drawRect(int(15*m), int(3*m), int(6*m), int(6*m))
            p.drawRect(int(3*m), int(15*m), int(6*m), int(6*m))
            p.drawRect(int(15*m), int(15*m), int(6*m), int(6*m))
            p.drawLine(int(10*m), int(6*m), int(14*m), int(6*m))
            p.drawLine(int(10*m), int(18*m), int(14*m), int(18*m))
            p.drawLine(int(6*m), int(10*m), int(6*m), int(14*m))
            p.drawLine(int(18*m), int(10*m), int(18*m), int(14*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def eye(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            # Eye outline (oval)
            p.drawEllipse(int(2*m), int(8*m), int(20*m), int(8*m))
            # Pupil
            p.drawEllipse(int(10*m), int(10*m), int(4*m), int(4*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def eye_slash(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            # Eye outline (oval)
            p.drawEllipse(int(2*m), int(8*m), int(20*m), int(8*m))
            # Diagonal slash
            p.drawLine(int(5*m), int(5*m), int(19*m), int(19*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def link(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            # Two chain links
            p.drawEllipse(int(4*m), int(8*m), int(8*m), int(8*m))
            p.drawEllipse(int(12*m), int(8*m), int(8*m), int(8*m))
            p.drawLine(int(10*m), int(9*m), int(14*m), int(9*m))
            p.drawLine(int(10*m), int(15*m), int(14*m), int(15*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def download(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            # Arrow pointing down
            p.drawLine(int(12*m), int(4*m), int(12*m), int(16*m))
            p.drawLine(int(8*m), int(12*m), int(12*m), int(16*m))
            p.drawLine(int(16*m), int(12*m), int(12*m), int(16*m))
            # Base line
            p.drawLine(int(6*m), int(18*m), int(18*m), int(18*m))
        return QIcon(_draw_icon(draw, size, color))

    @classmethod
    def bell(cls, size: int = SIZE_MD, color: str = "#A1A1AA") -> QIcon:
        def draw(p, s):
            m = s / 24
            # Bell body
            p.drawArc(int(6*m), int(5*m), int(12*m), int(12*m), 0, 180*16)
            p.drawLine(int(5*m), int(12*m), int(5*m), int(14*m))
            p.drawLine(int(19*m), int(12*m), int(19*m), int(14*m))
            p.drawLine(int(5*m), int(14*m), int(19*m), int(14*m))
            # Clapper
            p.drawEllipse(int(10*m), int(16*m), int(4*m), int(4*m))
        return QIcon(_draw_icon(draw, size, color))
