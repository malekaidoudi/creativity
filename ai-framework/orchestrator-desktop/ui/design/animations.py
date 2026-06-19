"""Animation presets and utilities."""

from PySide6.QtCore import QPropertyAnimation, QEasingCurve, QParallelAnimationGroup, QSequentialAnimationGroup
from PySide6.QtCore import Property, QObject
from PySide6.QtGui import QColor


class Easing:
    """Standard easing curves."""
    STANDARD = QEasingCurve.Type.OutCubic
    DECELERATE = QEasingCurve.Type.OutExpo
    ACCELERATE = QEasingCurve.Type.InExpo
    BOUNCE = QEasingCurve.Type.OutBack
    SMOOTH = QEasingCurve.Type.InOutCubic


class Duration:
    """Standard durations in ms."""
    INSTANT = 80
    FAST = 150
    NORMAL = 250
    SLOW = 400
    PAGE = 500


def fade_in(widget, duration: int = Duration.NORMAL, parent=None):
    """Fade widget from 0 to full opacity."""
    from PySide6.QtCore import QTimer
    widget.setWindowOpacity(0.0)
    widget.show()
    anim = QPropertyAnimation(widget, b"windowOpacity", parent)
    anim.setDuration(duration)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(Easing.STANDARD)
    anim.start()
    return anim


def fade_out(widget, duration: int = Duration.FAST, parent=None):
    """Fade widget from full to 0 opacity."""
    anim = QPropertyAnimation(widget, b"windowOpacity", parent)
    anim.setDuration(duration)
    anim.setStartValue(1.0)
    anim.setEndValue(0.0)
    anim.setEasingCurve(Easing.STANDARD)
    anim.finished.connect(widget.hide)
    anim.start()
    return anim


def slide_in(widget, target_y: int, duration: int = Duration.NORMAL, parent=None):
    """Slide widget vertically to target position."""
    anim = QPropertyAnimation(widget, b"pos", parent)
    anim.setDuration(duration)
    anim.setStartValue(widget.pos())
    end_pos = widget.pos()
    end_pos.setY(target_y)
    anim.setEndValue(end_pos)
    anim.setEasingCurve(Easing.BOUNCE)
    anim.start()
    return anim


class StyleAnimator(QObject):
    """Utility to animate style properties (color transitions)."""

    def __init__(self, target, property_name: bytes, parent=None):
        super().__init__(parent)
        self._target = target
        self._prop = property_name
        self._anim = QPropertyAnimation(self, b"_interpolated_color")
        self._anim.setEasingCurve(Easing.STANDARD)
        self._anim.setDuration(Duration.FAST)
        self._anim.valueChanged.connect(self._apply)

    def animate_to(self, color: QColor):
        self._anim.setStartValue(getattr(self._target, self._prop.decode()))
        self._anim.setEndValue(color)
        self._anim.start()

    def _apply(self, color):
        setattr(self._target, self._prop.decode(), color)
        self._target.update()
