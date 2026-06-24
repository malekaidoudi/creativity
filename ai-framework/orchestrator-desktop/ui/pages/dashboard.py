"""Main dashboard page.

Displays status cards, workflow controls, prompt viewer, and response panel.

V3.2: Refactored to use hierarchical WorkflowTimelineV2 with phase grouping.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PySide6.QtCore import Qt, Signal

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
        from PySide6.QtWidgets import QScrollArea
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self._list = QWidget()
        self._list.setStyleSheet("background-color: transparent;")
        self._list_layout = QVBoxLayout(self._list)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(4)

        self._scroll.setWidget(self._list)
        self.add_widget(self._scroll)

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

    launch_agent_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(title="Current Prompt", parent=parent)
        self._title_label = QLabel("No prompt loaded")
        self._title_label.setFont(Fonts.label(12))
        self._title_label.setStyleSheet(f"color: {c.TEXT_SECONDARY}; font-weight: bold;")
        self.add_widget(self._title_label)

        self._meta_label = QLabel("")
        self._meta_label.setFont(Fonts.label(11))
        self._meta_label.setStyleSheet(f"color: {c.TEXT_TERTIARY}; margin-bottom: 4px;")
        self._meta_label.hide()
        self.add_widget(self._meta_label)

        self._text = TextArea(placeholder="Select a project to view the next prompt...")
        self._text.setReadOnly(True)
        self._text.setMinimumHeight(200)
        self.add_widget(self._text)

        actions = QHBoxLayout()
        self._launch_btn = Button("Lancer l'Agent", variant="secondary", size="sm")
        self._launch_btn.clicked.connect(self.launch_agent_clicked.emit)
        actions.addWidget(self._launch_btn)
        actions.addStretch()
        self.add_layout(actions)

    def set_prompt(self, title: str, rendered: str, phase: str = "", task: str = ""):
        self._title_label.setText(title)
        self._text.setPlainText(rendered)
        if phase or task:
            self._meta_label.setText(f"Current Phase: {phase}  |  Current Task: {task}")
            self._meta_label.show()
        else:
            self._meta_label.setText("")
            self._meta_label.hide()

    def clear(self):
        self._title_label.setText("No prompt loaded")
        self._text.clear()
        self._meta_label.setText("")
        self._meta_label.hide()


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

    def set_watching_state(self, is_watching: bool, file_path: str = ""):
        if is_watching:
            import os
            filename = os.path.basename(file_path) if file_path else ""
            
            doc_type = "du document attendu"
            upper_name = filename.upper()
            if "PLAN-REVIEW" in upper_name:
                doc_type = "de la revue de plan (CTO)"
            elif "IMPLEMENTATION-PLAN" in upper_name or "PLAN" in upper_name:
                doc_type = "du plan d'implémentation (Developer)"
            elif "DEVELOPMENT-REVIEW" in upper_name or "DEV-REVIEW" in upper_name:
                doc_type = "de la revue de développement (CTO)"
            elif "DEVELOPMENT-REPORT" in upper_name or "DEV-REPORT" in upper_name or "DEVELOPEMENT" in upper_name:
                doc_type = "du rapport de développement (Developer)"
            elif "GOVERNANCE" in upper_name:
                doc_type = "des fichiers de gouvernance (.ai-governance/)"
                
            self.set_feedback(f"👁 En attente de l'Agent... (Surveillance de {filename})", error=False)
            self._text.setPlaceholderText(
                f"⏳ EN ATTENTE DE L'AGENT...\n\n"
                f"Le système attend la création ou la modification {doc_type}.\n"
                f"Fichier surveillé : {filename}\n"
                f"Chemin de surveillance : {file_path}\n\n"
                f"Dès que l'Agent aura enregistré le fichier dans le projet, son contenu sera chargé ici automatiquement.\n\n"
                f"Note : La zone de texte RESTE modifiable — vous pouvez toujours taper ou coller votre réponse manuellement ici."
            )
        else:
            self.clear_feedback()
            self._text.setPlaceholderText("Paste AI response here...")


class WorkflowControls(QWidget):
    """Workflow action controls."""

    advance_clicked = Signal()
    refresh_clicked = Signal()
    approve_clicked = Signal()
    reject_clicked = Signal()
    add_ahwi_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._advance_btn = Button("Advance Workflow", variant="primary", size="md")
        self._advance_btn.setIcon(Icons.play(size=16, color="#FFFFFF"))
        self._advance_btn.clicked.connect(self.advance_clicked.emit)
        layout.addWidget(self._advance_btn)

        self._approve_btn = Button("Approve Task", variant="primary", size="md")
        self._approve_btn.clicked.connect(self.approve_clicked.emit)
        self._approve_btn.setEnabled(False)
        layout.addWidget(self._approve_btn)

        self._reject_btn = Button("Reject Task", variant="danger", size="md")
        self._reject_btn.clicked.connect(self.reject_clicked.emit)
        self._reject_btn.setEnabled(False)
        layout.addWidget(self._reject_btn)

        self._add_ahwi_btn = Button("+ Ad-Hoc Task", variant="secondary", size="md")
        self._add_ahwi_btn.clicked.connect(self.add_ahwi_clicked.emit)
        layout.addWidget(self._add_ahwi_btn)

        self._refresh_btn = Button("Refresh", variant="ghost", size="md")
        self._refresh_btn.setIcon(Icons.refresh(size=16))
        self._refresh_btn.clicked.connect(self.refresh_clicked.emit)
        layout.addWidget(self._refresh_btn)

        self._status_label = QLabel("")
        self._status_label.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 12px;")
        layout.addWidget(self._status_label)

        layout.addStretch()

    def update_states(self, can_advance: bool, is_submitted: bool, workflow_step: str = ""):
        self._advance_btn.setEnabled(can_advance)
        if can_advance:
            self._advance_btn.set_variant("primary")
            self._status_label.setText("")
        else:
            self._advance_btn.set_variant("secondary")
            if is_submitted:
                self._status_label.setText("Response submitted, pending review.")
            else:
                self._status_label.setText("Waiting for validation...")

        is_review_step = workflow_step in ("PROMPT-002", "PROMPT-004")
        self._approve_btn.setEnabled(is_submitted or is_review_step)
        self._reject_btn.setEnabled(is_submitted or is_review_step)


class DashboardPage(QWidget):
    """Main dashboard with all panels."""

    advance_requested = Signal()
    refresh_requested = Signal()
    response_submitted = Signal(str)
    launch_agent_requested = Signal()
    add_improvement_requested = Signal()
    add_ahwi_requested = Signal()
    approve_requested = Signal()
    reject_requested = Signal()
    github_link_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(24)

        # Header layout
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        header = QLabel("Dashboard")
        header.setFont(Fonts.display())
        header_layout.addWidget(header)
        
        header_layout.addSpacing(16)
        
        # GitHub remote button/label
        self.github_btn = Button("Link GitHub", variant="ghost", size="sm")
        self.github_btn.setIcon(Icons.settings(size=14))
        self.github_btn.setStyleSheet(f"color: {c.TEXT_SECONDARY};")
        self.github_btn.clicked.connect(self.github_link_requested.emit)
        header_layout.addWidget(self.github_btn)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Current task indicator (V3.2)
        self.current_task_indicator = CurrentTaskIndicator()
        layout.addWidget(self.current_task_indicator)

        # Top row: Status cards laid out horizontally
        status_row = QHBoxLayout()
        status_row.setSpacing(16)

        self.phase_card = StatusCard("Phase")
        self.task_card = StatusCard("Task")
        self.role_card = StatusCard("Current Role")
        self.validation_card = StatusCard("Validation")

        status_row.addWidget(self.phase_card, 1)
        status_row.addWidget(self.task_card, 1)
        status_row.addWidget(self.role_card, 1)
        status_row.addWidget(self.validation_card, 1)
        layout.addLayout(status_row, 0)

        # Main splitter (Horizontal)
        from PySide6.QtWidgets import QSplitter
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: transparent;
                width: 4px;
            }}
            QSplitter::handle:hover {{
                background-color: {c.ACCENT};
            }}
        """)

        # Left side: Timeline workflow (full height)
        self.timeline = WorkflowTimelineV2()
        self.main_splitter.addWidget(self.timeline)

        # Right side container
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(16)

        self.prompt_panel = PromptPanel()
        self.prompt_panel.launch_agent_clicked.connect(self.launch_agent_requested.emit)
        right_layout.addWidget(self.prompt_panel, 1)

        self.response_panel = ResponsePanel()
        self.response_panel.submit_clicked.connect(self.response_submitted.emit)
        right_layout.addWidget(self.response_panel, 1)

        self.requirements_panel = RequirementsPanel()
        self.requirements_panel.add_improvement_clicked.connect(self.add_improvement_requested.emit)
        self.requirements_panel.setFixedHeight(160)
        right_layout.addWidget(self.requirements_panel, 0)

        # Wrap right_container in a scroll area
        from PySide6.QtWidgets import QScrollArea
        self.right_scroll = QScrollArea()
        self.right_scroll.setWidgetResizable(True)
        self.right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.right_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.right_scroll.setWidget(right_container)

        self.main_splitter.addWidget(self.right_scroll)

        # Set initial columns width proportions
        self.main_splitter.setSizes([550, 450])

        layout.addWidget(self.main_splitter, 1)

        # Bottom: Controls
        self.controls = WorkflowControls()
        self.controls.advance_clicked.connect(self.advance_requested.emit)
        self.controls.refresh_clicked.connect(self.refresh_requested.emit)
        self.controls.approve_clicked.connect(self.approve_requested.emit)
        self.controls.reject_clicked.connect(self.reject_requested.emit)
        self.controls.add_ahwi_clicked.connect(self.add_ahwi_requested.emit)
        layout.addWidget(self.controls, 0)

    def set_github_remote(self, url: str):
        if url:
            cleaned = url
            if url.endswith(".git"):
                cleaned = url[:-4]
            if "github.com/" in cleaned:
                parts = cleaned.split("github.com/")[-1].split("/")
                if len(parts) >= 2:
                    cleaned = f"{parts[0]}/{parts[1]}"
            self.github_btn.setText(f"GitHub: {cleaned}")
            self.github_btn.setToolTip(url)
        else:
            self.github_btn.setText("Link GitHub")
            self.github_btn.setToolTip("Click to link this project to a GitHub repository")
