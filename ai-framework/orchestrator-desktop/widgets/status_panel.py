"""Status panel with editable phase and task.

Uses Interface Layer ONLY. Receives StatusDTO_v1 (no direct core imports).
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QFrame, QComboBox, QPushButton
)
from PySide6.QtCore import Qt, Signal

from interface.api import StatusDTO_v1


class StatusPanelWidget(QFrame):
    """Editable status dashboard. Phase and task changes are emitted as signals.

    The parent (App) routes changes through Interface Layer to status.md.
    """
    status_changed = Signal(str, str)  # phase, task

    def __init__(self):
        super().__init__()
        self.setObjectName("card")

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Header
        header = QLabel("Status Dashboard")
        header.setObjectName("subtitle")
        layout.addWidget(header)

        # Cards grid 2x2 — more room per card
        cards = QGridLayout()
        cards.setSpacing(16)
        cards.setColumnStretch(0, 1)
        cards.setColumnStretch(1, 1)

        # Phase card (editable)
        self.phase_card = self._build_editable_card("Phase")
        cards.addWidget(self.phase_card["widget"], 0, 0)

        # Task card (editable)
        self.task_card = self._build_editable_card("Task")
        cards.addWidget(self.task_card["widget"], 0, 1)

        # Step card (read-only)
        self.step_card = self._build_readonly_card("Workflow Step")
        cards.addWidget(self.step_card["widget"], 1, 0)

        # Validation state card (read-only with color)
        self.validation_card = self._build_readonly_card("Validation State")
        cards.addWidget(self.validation_card["widget"], 1, 1)

        layout.addLayout(cards)

        # Next action + controls
        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        # Next prompt display
        next_widget = QFrame()
        next_widget.setObjectName("card")
        next_layout = QVBoxLayout(next_widget)
        next_layout.setContentsMargins(20, 16, 20, 16)

        next_label = QLabel("Next Action")
        next_label.setObjectName("subtitle")
        next_layout.addWidget(next_label)

        self.next_prompt_label = QLabel("N/A")
        self.next_prompt_label.setStyleSheet("font-family: 'Menlo', monospace; font-size: 13px; color: #cbd5e1;")
        self.next_prompt_label.setWordWrap(True)
        next_layout.addWidget(self.next_prompt_label)

        self.advance_ready_label = QLabel("Waiting for review/approval")
        self.advance_ready_label.setStyleSheet("font-size: 12px; color: #fbbf24; margin-top: 10px;")
        next_layout.addWidget(self.advance_ready_label)

        bottom.addWidget(next_widget, 1)

        # Active actor
        actor_widget = QFrame()
        actor_widget.setObjectName("card")
        actor_widget.setMaximumWidth(220)
        actor_layout = QVBoxLayout(actor_widget)
        actor_layout.setContentsMargins(20, 16, 20, 16)

        actor_label = QLabel("Active Actor")
        actor_label.setObjectName("subtitle")
        actor_layout.addWidget(actor_label)

        self.actor_combo = QComboBox()
        self.actor_combo.addItems(["Claude (Architect)", "Developer AI"])
        actor_layout.addWidget(self.actor_combo)
        actor_layout.addStretch()

        bottom.addWidget(actor_widget)

        layout.addLayout(bottom)

    def _build_editable_card(self, label_text):
        widget = QFrame()
        widget.setObjectName("card")
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setAlignment(Qt.AlignTop)

        label = QLabel(label_text)
        label.setObjectName("subtitle")
        layout.addWidget(label)

        input_field = QLineEdit()
        input_field.setPlaceholderText(f"Enter {label_text.lower()}...")
        input_field.setMinimumHeight(36)
        layout.addWidget(input_field)

        layout.addStretch()

        save_btn = QPushButton(f"Update {label_text}")
        save_btn.setObjectName("secondary")
        save_btn.setMinimumHeight(34)
        save_btn.clicked.connect(self._on_save)
        layout.addWidget(save_btn)

        return {"widget": widget, "input": input_field, "label": label_text}

    def _build_readonly_card(self, label_text):
        widget = QFrame()
        widget.setObjectName("card")
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setAlignment(Qt.AlignTop)

        label = QLabel(label_text)
        label.setObjectName("subtitle")
        layout.addWidget(label)

        value_label = QLabel("—")
        value_label.setStyleSheet("font-size: 15px; font-weight: 600; color: #f8fafc;")
        layout.addWidget(value_label)
        layout.addStretch()

        return {"widget": widget, "label": value_label}

    def _on_save(self):
        phase = self.phase_card["input"].text().strip()
        task = self.task_card["input"].text().strip()
        if phase or task:
            self.status_changed.emit(phase, task)

    def set_status(self, status: StatusDTO_v1):
        """Populate UI from a StatusDTO_v1 (interface-safe object)."""
        self.phase_card["input"].setText(status.phase)
        context_display = f"{status.current_context_type}: {status.current_context_id}" if status.current_context_id else status.current_context_type
        self.task_card["input"].setText(context_display)
        self.step_card["label"].setText(status.workflow_step or "—")

        state = status.validation_state or "PENDING"
        self.validation_card["label"].setText(state)

        badge_styles = {
            "PENDING": "background-color: rgba(245, 158, 11, 0.15); color: #fbbf24; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600;",
            "SUBMITTED": "background-color: rgba(99, 102, 241, 0.15); color: #818cf8; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600;",
            "REVIEW_APPROVED": "background-color: rgba(16, 185, 129, 0.15); color: #34d399; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600;",
            "VALIDATED": "background-color: rgba(16, 185, 129, 0.15); color: #34d399; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600;",
            "COMPLETE": "background-color: #1e293b; color: #94a3b8; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600;",
        }
        self.validation_card["label"].setStyleSheet(badge_styles.get(state, badge_styles["COMPLETE"]))

        self.next_prompt_label.setText(status.next_prompt)

        if status.can_advance:
            self.advance_ready_label.setText("Ready to advance")
            self.advance_ready_label.setStyleSheet("font-size: 11px; color: #34d399; margin-top: 8px;")
        else:
            self.advance_ready_label.setText("Waiting for review/approval")
            self.advance_ready_label.setStyleSheet("font-size: 11px; color: #fbbf24; margin-top: 8px;")
