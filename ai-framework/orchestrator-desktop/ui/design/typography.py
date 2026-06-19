"""Typography system.

Uses native system font (macOS SF Pro, Windows Segoe UI, Linux Cantarell)
with monospace fallback for code.
"""
from PySide6.QtGui import QFont


class Fonts:
    """Font presets."""

    @staticmethod
    def display() -> QFont:
        font = QFont()
        font.setPointSize(24)
        font.setWeight(QFont.Weight.Bold)
        return font

    @staticmethod
    def heading(size: int = 16) -> QFont:
        font = QFont()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.Bold)
        return font

    @staticmethod
    def body(size: int = 13) -> QFont:
        font = QFont()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.Normal)
        return font

    @staticmethod
    def caption(size: int = 11) -> QFont:
        font = QFont()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.Normal)
        return font

    @staticmethod
    def code(size: int = 12) -> QFont:
        font = QFont("Menlo", size)
        if not QFont("Menlo").exactMatch():
            font = QFont("Consolas", size)
        if not font.exactMatch():
            font = QFont("Monaco", size)
        if not font.exactMatch():
            font = QFont("monospace", size)
        font.setStyleHint(QFont.StyleHint.Monospace)
        return font

    @staticmethod
    def label(size: int = 11) -> QFont:
        font = QFont()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.Medium)
        return font

    @staticmethod
    def button(size: int = 13) -> QFont:
        font = QFont()
        font.setPointSize(size)
        font.setWeight(QFont.Weight.Medium)
        return font
