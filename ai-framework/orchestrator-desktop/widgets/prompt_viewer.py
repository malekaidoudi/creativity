"""Prompt viewer with copy functionality.

Uses Interface Layer ONLY. Receives PromptDTO_v1.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QFrame
)
from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication

from interface.api import PromptDTO_v1


class PromptViewerWidget(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QHBoxLayout()
        self.id_label = QLabel("—")
        self.id_label.setObjectName("badge-blue")
        header.addWidget(self.id_label)

        self.title_label = QLabel("No active prompt")
        self.title_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #f8fafc;")
        header.addWidget(self.title_label)
        header.addStretch()

        self.copy_btn = QPushButton("Copy Prompt")
        self.copy_btn.clicked.connect(self._copy_to_clipboard)
        header.addWidget(self.copy_btn)

        layout.addLayout(header)

        # Prompt text
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setPlaceholderText("Select a project to view the next prompt...")
        self.text_edit.setMinimumHeight(160)
        layout.addWidget(self.text_edit, 1)

    def set_prompt(self, prompt: PromptDTO_v1):
        self.id_label.setText(prompt.id)
        self.title_label.setText(prompt.title)
        self.text_edit.setText(prompt.rendered)
        self.copy_btn.setEnabled(True)

    def clear(self):
        self.id_label.setText("—")
        self.id_label.setObjectName("badge")
        self.title_label.setText("No active prompt")
        self.text_edit.clear()
        self.text_edit.setPlaceholderText("Workflow complete or no prompt available.")
        self.copy_btn.setEnabled(False)

    def _copy_to_clipboard(self):
        text = self.text_edit.toPlainText()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.copy_btn.setText("Copied!")
            self.copy_btn.setObjectName("copy-success")
            self.copy_btn.style().unpolish(self.copy_btn)
            self.copy_btn.style().polish(self.copy_btn)
            QTimer.singleShot(1500, lambda: (
                self.copy_btn.setText("Copy Prompt"),
                self.copy_btn.setObjectName(""),
                self.copy_btn.style().unpolish(self.copy_btn),
                self.copy_btn.style().polish(self.copy_btn),
            ))
