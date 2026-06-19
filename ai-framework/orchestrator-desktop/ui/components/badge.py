"""Status badge / pill component."""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel
from PySide6.QtCore import Qt

from ..design import colors as c
from ..design import spacing as s


class Badge(QFrame):
    """Colored status badge."""

    VARIANTS = {
        "default": (c.TEXT_SECONDARY, c.SURFACE_DEFAULT),
        "success": (c.SUCCESS, c.SUCCESS_SUBTLE),
        "warning": (c.WARNING, c.WARNING_SUBTLE),
        "error": (c.ERROR, c.ERROR_SUBTLE),
        "info": (c.INFO, c.INFO_SUBTLE),
        "accent": (c.ACCENT, c.ACCENT_SUBTLE),
    }

    def __init__(self, text: str = "", variant: str = "default", parent=None):
        super().__init__(parent)
        self.setObjectName("badge")
        self._text = text
        self._variant = variant
        self._setup_ui()
        self._refresh_style()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(0)
        self._label = QLabel(self._text)
        self._label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self._label)

    def _refresh_style(self):
        fg, bg = self.VARIANTS.get(self._variant, self.VARIANTS["default"])
        self.setStyleSheet(f"""
            QFrame#badge {{
                background-color: {bg};
                color: {fg};
                border-radius: {s.RADIUS_SM}px;
                font-size: 11px;
                font-weight: 600;
            }}
            QLabel {{
                color: {fg};
                font-size: 11px;
                font-weight: 600;
            }}
        """)

    def set_text(self, text: str):
        self._text = text
        self._label.setText(text)

    def set_variant(self, variant: str):
        self._variant = variant
        self._refresh_style()
