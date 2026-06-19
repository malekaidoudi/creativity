"""Response input panel with validation and storage.

Uses Interface Layer ONLY. All submission logic delegated to api.py.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QFrame, QMessageBox
)
from PySide6.QtCore import Signal

from interface.api import OrchestratorInterface


class ResponsePanelWidget(QFrame):
    response_submitted = Signal(dict)

    def __init__(self, api: OrchestratorInterface):
        super().__init__()
        self.setObjectName("card")
        self.api = api

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QHBoxLayout()
        title = QLabel("AI Response")
        title.setStyleSheet("font-size: 14px; font-weight: 600; color: #f8fafc;")
        header.addWidget(title)

        self.status_label = QLabel("Paste AI response here")
        self.status_label.setStyleSheet("font-size: 11px; color: #64748b;")
        header.addWidget(self.status_label)
        header.addStretch()

        layout.addLayout(header)

        # Text area
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "Paste the AI's response here...\n\n"
            "The response will be validated before storage."
        )
        layout.addWidget(self.text_edit, 1)

        # Submit button
        self.submit_btn = QPushButton("Submit Response")
        self.submit_btn.clicked.connect(self._submit)
        layout.addWidget(self.submit_btn)

        # Result label
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("font-size: 11px; padding: 8px; border-radius: 6px;")
        self.result_label.setWordWrap(True)
        layout.addWidget(self.result_label)

    def set_project(self, project_name):
        self.text_edit.clear()
        self.result_label.clear()

    def _submit(self):
        text = self.text_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Empty Response", "Paste a response before submitting.")
            return

        self.submit_btn.setEnabled(False)
        self.submit_btn.setText("Validating...")
        self.result_label.clear()

        try:
            result = self.api.submit_response(text)

            if not result.ok:
                err = result.error
                err_text = err.message if err else "Unknown error"
                if err and err.details:
                    err_text += f"\n{chr(10).join(err.details)}"
                self._show_error(err_text)
                return

            saved_path = result.data or "unknown"
            self._show_success(f"Response validated & saved to:\n{saved_path}")
            self.text_edit.clear()
            self.response_submitted.emit({"saved_to": saved_path})

        except Exception as e:
            self._show_error(f"Submission failed: {str(e)}")
        finally:
            self.submit_btn.setEnabled(True)
            self.submit_btn.setText("Submit Response")

    def _show_success(self, msg):
        self.result_label.setText(msg)
        self.result_label.setStyleSheet(
            "font-size: 11px; padding: 8px; border-radius: 6px; "
            "background-color: rgba(16, 185, 129, 0.1); color: #34d399;"
        )

    def _show_error(self, msg):
        self.result_label.setText(msg)
        self.result_label.setStyleSheet(
            "font-size: 11px; padding: 8px; border-radius: 6px; "
            "background-color: rgba(239, 68, 68, 0.1); color: #f87171;"
        )
