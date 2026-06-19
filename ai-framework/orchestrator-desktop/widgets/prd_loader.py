"""PRD loader widget.

Uses Interface Layer ONLY. No direct file system access.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QFrame, QFileDialog, QMessageBox
)
from PySide6.QtCore import Signal

from interface.api import OrchestratorInterface


class PrdLoaderWidget(QFrame):
    """PRD detection and loading panel.

    All file operations go through Interface Layer.
    """
    prd_loaded = Signal(str, str)  # type, path

    def __init__(self, api: OrchestratorInterface):
        super().__init__()
        self.setObjectName("card")
        self.api = api

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QHBoxLayout()
        title = QLabel("PRD Loader")
        title.setObjectName("subtitle")
        header.addWidget(title)

        self.prd_count_label = QLabel("0 files detected")
        self.prd_count_label.setStyleSheet("font-size: 11px; color: #64748b;")
        header.addWidget(self.prd_count_label)
        header.addStretch()

        layout.addLayout(header)

        # PRD selector row
        selector = QHBoxLayout()
        selector.setSpacing(12)

        self.prd_combo = QComboBox()
        self.prd_combo.setMinimumWidth(300)
        selector.addWidget(self.prd_combo, 1)

        self.load_btn = QPushButton("Load Selected PRD")
        self.load_btn.clicked.connect(self._load_selected)
        selector.addWidget(self.load_btn)

        self.browse_btn = QPushButton("Browse...")
        self.browse_btn.setObjectName("secondary")
        self.browse_btn.clicked.connect(self._browse_prd)
        selector.addWidget(self.browse_btn)

        layout.addLayout(selector)

        # Info row
        info = QHBoxLayout()
        self.prd_info_label = QLabel("Select a PRD from requirements/ or browse for a new one.")
        self.prd_info_label.setStyleSheet("font-size: 12px; color: #94a3b8; font-style: italic;")
        info.addWidget(self.prd_info_label)
        layout.addLayout(info)

        # Action buttons
        actions = QHBoxLayout()
        actions.setSpacing(8)

        self.new_prd_btn = QPushButton("+ New PRD")
        self.new_prd_btn.setObjectName("secondary")
        self.new_prd_btn.setToolTip("Load a completely new PRD (resets workflow to initial)")
        self.new_prd_btn.clicked.connect(lambda: self._load_prd("new"))
        actions.addWidget(self.new_prd_btn)

        self.improvement_btn = QPushButton("+ Improvement PRD")
        self.improvement_btn.setObjectName("secondary")
        self.improvement_btn.setToolTip("Load an improvement PRD (continues current workflow)")
        self.improvement_btn.clicked.connect(lambda: self._load_prd("improvement"))
        actions.addWidget(self.improvement_btn)

        actions.addStretch()
        layout.addLayout(actions)

    def refresh(self):
        """Refresh PRD list via Interface Layer."""
        self.prd_combo.clear()
        result = self.api.get_prd_files()
        if not result.ok:
            self.prd_count_label.setText("PRD scan failed")
            return

        files = result.data or []
        if not files:
            self.prd_count_label.setText("No PRD files detected")
            self.prd_info_label.setText("No PRD files found. Use 'Browse...' to add one.")
            return

        for f in files:
            prefix = f"[{f.category}]"
            self.prd_combo.addItem(f"{prefix} {f.name}", f.path)

        self.prd_count_label.setText(f"{len(files)} file{'s' if len(files) != 1 else ''} detected in requirements/")

        if files:
            first = files[0]
            self.prd_info_label.setText(f"{first.name} — {first.size:,} bytes")

    def _load_selected(self):
        path = self.prd_combo.currentData()
        if not path:
            return
        text = self.prd_combo.currentText()
        if "[MAIN]" in text:
            prd_type = "new"
        elif "[IMPROVEMENT]" in text:
            prd_type = "improvement"
        else:
            prd_type = "other"
        self._process_prd(prd_type, path)

    def _browse_prd(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select PRD File", "", "Markdown Files (*.md);;All Files (*.*)"
        )
        if not path:
            return

        result = self.api.copy_prd_to_requirements(path)
        if result.ok and result.data:
            self.refresh()
            self._process_prd("new", result.data)
        else:
            self._process_prd("new", path)

    def _load_prd(self, prd_type):
        path = self.prd_combo.currentData()
        if not path:
            QMessageBox.warning(self, "No PRD Selected", "Please select a PRD file first.")
            return
        self._process_prd(prd_type, path)

    def _process_prd(self, prd_type, prd_path):
        if prd_type == "new":
            reply = QMessageBox.question(
                self,
                "Confirm New PRD Load",
                "Loading a new PRD may reset the workflow to initial state.\n\n"
                "This is intended for new projects or major rewrites.\n\n"
                "Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        self.prd_loaded.emit(prd_type, prd_path)
        QMessageBox.information(self, "PRD Loaded", f"Successfully loaded PRD\n\nType: {prd_type.upper()}\nPath: {prd_path}")
