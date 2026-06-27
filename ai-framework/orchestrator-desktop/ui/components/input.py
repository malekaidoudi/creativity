"""Premium text input component."""
from PySide6.QtWidgets import QLineEdit, QTextEdit
from PySide6.QtCore import Qt

from ..design import colors as c
from ..design import spacing as s


class Input(QLineEdit):
    """Single-line text input."""

    def __init__(self, placeholder: str = "", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self._setup_style()

    def _setup_style(self):
        self.setStyleSheet(f"""
            QLineEdit {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 2px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 6px 10px;
                font-size: 13px;
                max-height: 24px;
                width: 200px;
                selection-background-color: {c.ACCENT};
                selection-color: #FFFFFF;
            }}
            QLineEdit::placeholder {{
                color: {c.TEXT_TERTIARY};
                font-style: italic;
            }}
            QLineEdit:focus {{
                border: 2px solid {c.ACCENT};
                background-color: {c.BG_PRIMARY};
            }}
            QLineEdit:disabled {{
                background-color: {c.BG_SECONDARY};
                color: {c.TEXT_DISABLED};
                border-color: {c.BORDER_SUBTLE};
            }}
        """)


class TextArea(QTextEdit):
    """Multi-line text area."""

    def __init__(self, placeholder: str = "", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self._setup_style()

    def _setup_style(self):
        self.setStyleSheet(f"""
            QTextEdit {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 2px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 12px;
                font-family: Menlo, Consolas, Monaco, monospace;
                font-size: 12px;
                line-height: 1.5;
                selection-background-color: {c.ACCENT};
                selection-color: #FFFFFF;
            }}
            QTextEdit::placeholder {{
                color: {c.TEXT_TERTIARY};
                font-style: italic;
            }}
            QTextEdit:focus {{
                border: 2px solid {c.ACCENT};
                background-color: {c.BG_PRIMARY};
            }}
        """)
