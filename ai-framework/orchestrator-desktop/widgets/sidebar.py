"""Sidebar widget with project list.

Uses Interface Layer ONLY. No direct core imports.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QFrame
)
from PySide6.QtCore import Qt, Signal

from interface.api import OrchestratorInterface


class SidebarWidget(QFrame):
    project_selected = Signal(str)

    def __init__(self, api: OrchestratorInterface):
        super().__init__()
        self.api = api
        self.setObjectName("sidebar")
        self.setFixedWidth(260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Brand
        brand = QWidget()
        brand_layout = QVBoxLayout(brand)
        brand_layout.setContentsMargins(20, 20, 20, 16)

        title = QLabel("Orchestrator")
        title.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        brand_layout.addWidget(title)

        version = QLabel("v2.0 Desktop")
        version.setStyleSheet("font-size: 10px; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px;")
        brand_layout.addWidget(version)

        layout.addWidget(brand)

        # Section label
        section = QLabel("Product Layer — Projects/")
        section.setStyleSheet(
            "font-size: 10px; font-weight: 600; color: #64748b; "
            "text-transform: uppercase; letter-spacing: 0.5px; "
            "padding: 16px 20px 8px 20px;"
        )
        layout.addWidget(section)

        # Project list
        self.list_widget = QListWidget()
        self.list_widget.setSpacing(4)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.list_widget, 1)

        # Footer
        footer = QLabel("System: ai-framework/\nRuntime: Projects/")
        footer.setStyleSheet(
            "font-size: 10px; color: #475569; padding: 16px 20px; line-height: 1.6;"
        )
        layout.addWidget(footer)

        self._load_projects()

    def _load_projects(self):
        self.list_widget.clear()
        result = self.api.list_projects()
        if not result.ok:
            return
        projects = result.data or []
        for p in projects:
            item = QListWidgetItem(f"  {p.name}")
            item.setData(Qt.UserRole, p.name)
            self.list_widget.addItem(item)

    def _on_item_clicked(self, item):
        name = item.data(Qt.UserRole)
        if name:
            self.project_selected.emit(name)
