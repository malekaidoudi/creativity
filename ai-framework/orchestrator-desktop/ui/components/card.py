"""Card container component."""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel
from PySide6.QtCore import Qt

from ..design import colors as c
from ..design import spacing as s


class Card(QFrame):
    """Elevated card with optional header."""

    def __init__(self, title: str = "", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._setup_style()

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(s.LG, s.LG, s.LG, s.LG)
        self._layout.setSpacing(s.SM)

        if title:
            header = QHBoxLayout()
            title_lbl = QLabel(title)
            title_lbl.setStyleSheet(
                f"color: {c.TEXT_SECONDARY}; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;"
            )
            header.addWidget(title_lbl)
            if subtitle:
                sub_lbl = QLabel(subtitle)
                sub_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 11px;")
                header.addWidget(sub_lbl)
            header.addStretch()
            self._layout.addLayout(header)

    def _setup_style(self):
        self.setStyleSheet(f"""
            QFrame#card {{
                background-color: {c.BG_TERTIARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: {s.RADIUS_LG}px;
            }}
        """)

    def add_widget(self, widget):
        self._layout.addWidget(widget)

    def add_layout(self, layout):
        self._layout.addLayout(layout)

    def add_stretch(self):
        self._layout.addStretch()
