"""Premium button component.

Variants: primary, secondary, ghost, danger.
Sizes: sm, md, lg.
"""
from PySide6.QtWidgets import QPushButton, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPaintEvent, QPainter, QColor, QFont

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts


class Button(QPushButton):
    """Custom premium button."""

    def __init__(
        self,
        text: str = "",
        variant: str = "secondary",  # primary | secondary | ghost | danger
        size: str = "md",             # sm | md | lg
        icon=None,
        parent=None,
    ):
        super().__init__(text, parent)
        self._variant = variant
        self._size = size
        self._icon = icon
        self._hover = False

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Size
        heights = {"sm": s.BUTTON_HEIGHT_SM, "md": s.BUTTON_HEIGHT_MD, "lg": s.BUTTON_HEIGHT_LG}
        self.setMinimumHeight(heights.get(size, s.BUTTON_HEIGHT_MD))

        # Padding
        paddings = {"sm": "4px 10px", "md": "8px 16px", "lg": "10px 20px"}
        self._padding = paddings.get(size, "8px 16px")

        self._refresh_style()

    def _refresh_style(self):
        v = self._variant
        bg = {
            "primary": c.ACCENT,
            "secondary": c.SURFACE_DEFAULT,
            "ghost": "transparent",
            "danger": c.ERROR_SUBTLE,
        }.get(v, c.SURFACE_DEFAULT)

        bg_hover = {
            "primary": c.ACCENT_HOVER,
            "secondary": c.SURFACE_HOVER,
            "ghost": "rgba(255,255,255,0.05)",
            "danger": "rgba(239,68,68,0.25)",
        }.get(v, c.SURFACE_HOVER)

        fg = {
            "primary": "#FFFFFF",
            "secondary": c.TEXT_SECONDARY,
            "ghost": c.TEXT_SECONDARY,
            "danger": c.ERROR,
        }.get(v, c.TEXT_SECONDARY)

        border = {
            "primary": "none",
            "secondary": f"1px solid {c.BORDER_SUBTLE}",
            "ghost": "none",
            "danger": f"1px solid {c.ERROR}",
        }.get(v, f"1px solid {c.BORDER_SUBTLE}")

        radius = s.RADIUS_MD if self._size == "md" else s.RADIUS_SM

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {fg};
                border: {border};
                border-radius: {radius}px;
                padding: {self._padding};
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {bg_hover};
            }}
            QPushButton:pressed {{
                background-color: {c.ACCENT_PRESSED if v == "primary" else c.BG_QUATERNARY};
            }}
            QPushButton:disabled {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_DISABLED};
                border: 1px solid {c.BORDER_SUBTLE};
            }}
            QPushButton:focus {{
                outline: none;
                border: 2px solid {c.ACCENT};
            }}
        """)

    def set_variant(self, variant: str):
        self._variant = variant
        self._refresh_style()

    def set_loading(self, loading: bool):
        if loading:
            self.setEnabled(False)
            self.setText("Loading...")
        else:
            self.setEnabled(True)
