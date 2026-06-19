"""Main dashboard page.

Displays status cards, workflow controls, prompt viewer, and response panel.

V3.2: Refactored to use hierarchical WorkflowTimelineV2 with phase grouping.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PySide6.QtCore import Signal

from ..design import colors as c
from ..design.typography import Fonts
from ..design.icons import Icons
from ..components.card import Card
from ..components.badge import Badge
from ..components.button import Button
from ..components.input import Input, TextArea
from ..components.timeline import WorkflowTimelineV2
from ..components.context_badge import CurrentTaskIndicator


class StatusCard(Card):
    """Read-only card displaying a single status metric."""

    def __init__(self, title: str, parent=None):
        super().__init__(title=title, parent=parent)
        self._title = title
        self._value_label = QLabel("—")
        self._value_label.setFont(Fonts.heading(18))
        self._value_label.setStyleSheet(f"color: {c.TEXT_PRIMARY};")
        self.add_widget(self._value_label)
        self.add_stretch()

    def set_value(self, text: str):
        self._value_label.setText(text)


class RequirementsPanel(Card):
    """Panel displaying project requirements (PRD + improvements)."""

    add_improvement_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(title="Requirements", subtitle="PRD & Improvements", parent=parent)
        self._list = QWidget()
        self._list_layout = QVBoxLayout(self._list)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(4)
        self.add_widget(self._list)
        self.add_stretch()

        actions = QHBoxLayout()
        self._add_btn = Button("Add Improvement", variant="secondary", size="sm")
        self._add_btn.clicked.connect(self.add_improvement_clicked.emit)
        actions.addWidget(self._add_btn)
        actions.addStretch()
        self.add_layout(actions)

    def set_files(self, files: list):
        """files: list of dicts with keys: name, category, size"""
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for f in files:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)

            category = f.get("category", "OTHER")
            variant = "success" if category == "MAIN" else "warning" if category == "IMPROVEMENT" else "default"
            badge = Badge(category, variant)
            row_layout.addWidget(badge)

            name_lbl = QLabel(f.get("name", ""))
            name_lbl.setFont(Fonts.label(12))
            name_lbl.setStyleSheet(f"color: {c.TEXT_PRIMARY};")
            row_layout.addWidget(name_lbl)

            size_lbl = QLabel(f"{f.get('size', 0) // 1024} KB")
            size_lbl.setFont(Fonts.label(11))
            size_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
            row_layout.addWidget(size_lbl)

            row_layout.addStretch()
            self._list_layout.addWidget(row)

        if not files:
            empty = QLabel("No requirements uploaded yet.")
            empty.setFont(Fonts.label(12))
            empty.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
            self._list_layout.addWidget(empty)


class PromptPanel(Card):
    """Prompt viewer panel."""

    copy_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(title="Current Prompt", parent=parent)
        self._title_label = QLabel("No prompt loaded")
        self._title_label.setFont(Fonts.label(12))
        self._title_label.setStyleSheet(f"color: {c.TEXT_SECONDARY};")
        self.add_widget(self._title_label)

        self._text = TextArea(placeholder="Select a project to view the next prompt...")
        self._text.setReadOnly(True)
        self._text.setMinimumHeight(200)
        self.add_widget(self._text)

        actions = QHBoxLayout()
        self._copy_btn = Button("Copy to Clipboard", variant="secondary", size="sm")
        self._copy_btn.clicked.connect(self.copy_clicked.emit)
        actions.addWidget(self._copy_btn)
        actions.addStretch()
        self.add_layout(actions)

    def set_prompt(self, title: str, rendered: str):
        self._title_label.setText(title)
        self._text.setPlainText(rendered)

    def clear(self):
        self._title_label.setText("No prompt loaded")
        self._text.clear()


class ResponsePanel(Card):
    """Response submission panel."""

    submit_clicked = Signal(str)

    def __init__(self, parent=None):
        super().__init__(title="Response", subtitle="Submit AI response", parent=parent)
        self._text = TextArea(placeholder="Paste AI response here...")
        self._text.setMinimumHeight(200)
        self.add_widget(self._text)

        actions = QHBoxLayout()
        self._submit_btn = Button("Submit Response", variant="primary", size="md")
        self._submit_btn.clicked.connect(self._on_submit)
        actions.addWidget(self._submit_btn)
        actions.addStretch()
        self.add_layout(actions)

        self._feedback = QLabel("")
        self._feedback.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 12px;")
        self.add_widget(self._feedback)

    def _on_submit(self):
        text = self._text.toPlainText().strip()
        if text:
            self.submit_clicked.emit(text)

    def set_feedback(self, message: str, error: bool = False):
        color = c.ERROR if error else c.SUCCESS
        self._feedback.setStyleSheet(f"color: {color}; font-size: 12px;")
        self._feedback.setText(message)

    def clear_feedback(self):
        self._feedback.clear()


class WorkflowControls(QWidget):
    """Workflow action controls."""

    advance_clicked = Signal()
    refresh_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._advance_btn = Button("Advance Workflow", variant="primary", size="md")
        self._advance_btn.setIcon(Icons.play(size=16, color="#FFFFFF"))
        self._advance_btn.clicked.connect(self.advance_clicked.emit)
        layout.addWidget(self._advance_btn)

        self._refresh_btn = Button("Refresh", variant="ghost", size="md")
        self._refresh_btn.setIcon(Icons.refresh(size=16))
        self._refresh_btn.clicked.connect(self.refresh_clicked.emit)
        layout.addWidget(self._refresh_btn)

        self._status_label = QLabel("")
        self._status_label.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 12px;")
        layout.addWidget(self._status_label)

        layout.addStretch()

    def set_can_advance(self, can: bool):
        self._advance_btn.setEnabled(can)
        if can:
            self._advance_btn.set_variant("primary")
            self._status_label.setText("")
        else:
            self._advance_btn.set_variant("secondary")
            self._status_label.setText("Waiting for validation...")


class DashboardPage(QWidget):
    """Main dashboard with all panels."""

    advance_requested = Signal()
    refresh_requested = Signal()
    response_submitted = Signal(str)
    prompt_copy_requested = Signal()
    add_improvement_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(24)

        # Header
        header = QLabel("Dashboard")
        header.setFont(Fonts.display())
        layout.addWidget(header)

        # Current task indicator (V3.2)
        self.current_task_indicator = CurrentTaskIndicator()
        layout.addWidget(self.current_task_indicator)

        # Top row: Status cards + Timeline
        top = QHBoxLayout()
        top.setSpacing(16)

        # Status column
        status_col = QVBoxLayout()
        status_col.setSpacing(12)

        self.phase_card = StatusCard("Phase")
        self.task_card = StatusCard("Task")
        self.role_card = StatusCard("Current Role")
        self.validation_card = StatusCard("Validation")

        status_col.addWidget(self.phase_card)
        status_col.addWidget(self.task_card)
        status_col.addWidget(self.role_card)
        status_col.addWidget(self.validation_card)
        status_col.addStretch()
        top.addLayout(status_col, 1)

        # Timeline (V3.2 - Hierarchical with phase grouping)
        self.timeline = WorkflowTimelineV2()
        top.addWidget(self.timeline, 2)

        # Requirements panel
        self.requirements_panel = RequirementsPanel()
        self.requirements_panel.add_improvement_clicked.connect(self.add_improvement_requested.emit)
        top.addWidget(self.requirements_panel, 1)

        layout.addLayout(top)

        # Middle: Prompt + Response
        middle = QHBoxLayout()
        middle.setSpacing(16)

        self.prompt_panel = PromptPanel()
        self.prompt_panel.copy_clicked.connect(self.prompt_copy_requested.emit)
        middle.addWidget(self.prompt_panel, 1)

        self.response_panel = ResponsePanel()
        self.response_panel.submit_clicked.connect(self.response_submitted.emit)
        middle.addWidget(self.response_panel, 1)
        layout.addLayout(middle, 1)

        # Bottom: Controls
        self.controls = WorkflowControls()
        self.controls.advance_clicked.connect(self.advance_requested.emit)
        self.controls.refresh_clicked.connect(self.refresh_requested.emit)
        layout.addWidget(self.controls)
