"""Workflow control buttons.

Uses Interface Layer ONLY. Receives StatusDTO_v1.
"""
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QLabel, QFrame
)
from PySide6.QtCore import Signal

from interface.api import StatusDTO_v1


class WorkflowControlsWidget(QFrame):
    advance_clicked = Signal()
    refresh_clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("card")

        layout = QHBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 16, 20, 16)

        # Title
        title = QLabel("Workflow Controls")
        title.setObjectName("subtitle")
        layout.addWidget(title)

        # State machine label
        self.state_label = QLabel("State Machine Enforcement Active")
        self.state_label.setStyleSheet("font-size: 11px; color: #64748b;")
        layout.addWidget(self.state_label)

        layout.addStretch()

        # Advance button
        self.advance_btn = QPushButton("Advance Workflow")
        self.advance_btn.clicked.connect(self._on_advance)
        self.advance_btn.setEnabled(False)
        layout.addWidget(self.advance_btn)

        # Refresh button
        refresh_btn = QPushButton("Refresh Status")
        refresh_btn.setObjectName("secondary")
        refresh_btn.clicked.connect(self._on_refresh)
        layout.addWidget(refresh_btn)

        # Status message
        self.status_msg = QLabel("")
        self.status_msg.setStyleSheet("font-size: 11px; color: #fbbf24;")
        layout.addWidget(self.status_msg)

    def set_status(self, status: StatusDTO_v1):
        can = status.can_advance if status else False
        self.advance_btn.setEnabled(can)

        # Use objectName + polish so QSS picks up #advance-active or default QPushButton
        self.advance_btn.setObjectName("advance-active" if can else "")
        self.advance_btn.style().unpolish(self.advance_btn)
        self.advance_btn.style().polish(self.advance_btn)

        if can:
            self.status_msg.setText("")
        else:
            state = status.validation_state if status else "UNKNOWN"
            self.status_msg.setText(f"Blocked: state={state}, need REVIEW_APPROVED or VALIDATED")

    def _on_advance(self):
        self.advance_clicked.emit()

    def _on_refresh(self):
        self.refresh_clicked.emit()
