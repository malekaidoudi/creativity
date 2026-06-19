"""Main application window.

Uses Interface Layer ONLY. No direct core imports.
"""
import os
import time

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QStackedWidget, QLabel, QFrame
)
from PySide6.QtCore import Qt, QTimer, QFileSystemWatcher

from interface.api import (
    OrchestratorInterface, InterfaceResult,
    StatusDTO_v1, PromptDTO_v1,
)

from widgets.sidebar import SidebarWidget
from widgets.status_panel import StatusPanelWidget
from widgets.prd_loader import PrdLoaderWidget
from widgets.prompt_viewer import PromptViewerWidget
from widgets.response_panel import ResponsePanelWidget
from widgets.workflow_controls import WorkflowControlsWidget


DARK_STYLESHEET = """
QMainWindow {
    background-color: #020617;
}
QWidget {
    background-color: #020617;
    color: #e2e8f0;
    font-size: 13px;
}
QFrame {
    border: 1px solid #1e293b;
    border-radius: 8px;
    background-color: #0f172a;
}
QFrame#sidebar {
    border: none;
    border-right: 1px solid #1e293b;
    border-radius: 0;
    background-color: #0f172a;
}
QFrame#card {
    background-color: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 16px;
}
QFrame#card:hover {
    border-color: #334155;
}
QLabel {
    color: #e2e8f0;
    background: transparent;
}
QLabel#title {
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
}
QLabel#subtitle {
    font-size: 11px;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
QLabel#badge {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#badge-green {
    background-color: rgba(16, 185, 129, 0.15);
    color: #34d399;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#badge-blue {
    background-color: rgba(99, 102, 241, 0.15);
    color: #818cf8;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#badge-amber {
    background-color: rgba(245, 158, 11, 0.15);
    color: #fbbf24;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton {
    background-color: #4f46e5;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
    min-height: 36px;
}
QPushButton:hover {
    background-color: #6366f1;
}
QPushButton:pressed {
    background-color: #4338ca;
}
QPushButton:disabled {
    background-color: #1e293b;
    color: #475569;
    border: 1px solid #334155;
}
QPushButton#secondary {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
}
QPushButton#secondary:hover {
    background-color: #334155;
    border-color: #475569;
}
QPushButton#danger {
    background-color: #dc2626;
}
QPushButton#danger:hover {
    background-color: #ef4444;
}
QPushButton#advance-active {
    background-color: #10b981;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
    min-height: 36px;
}
QPushButton#advance-active:hover {
    background-color: #34d399;
}
QPushButton#advance-active:disabled {
    background-color: #1e293b;
    color: #475569;
    border: 1px solid #334155;
}
QPushButton#copy-success {
    background-color: #10b981;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
    min-height: 36px;
}
QPushButton#copy-success:hover {
    background-color: #34d399;
}
QLineEdit {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 2px solid #475569;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 13px;
    min-height: 20px;
    selection-background-color: #4f46e5;
    selection-color: #ffffff;
}
QLineEdit::placeholder {
    color: #64748b;
    font-style: italic;
}
QLineEdit:focus {
    border: 2px solid #6366f1;
    background-color: #0f172a;
}
QLineEdit:disabled {
    background-color: #0f172a;
    color: #475569;
    border-color: #1e293b;
}
QTextEdit {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 2px solid #475569;
    border-radius: 8px;
    padding: 12px;
    font-family: "Menlo", "Consolas", "Monaco", monospace;
    font-size: 12px;
    line-height: 1.6;
    selection-background-color: #4f46e5;
    selection-color: #ffffff;
}
QTextEdit::placeholder {
    color: #64748b;
    font-style: italic;
}
QTextEdit:focus {
    border: 2px solid #6366f1;
    background-color: #0f172a;
}
QComboBox {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 2px solid #475569;
    border-radius: 8px;
    padding: 10px 14px;
    min-width: 120px;
    min-height: 20px;
    selection-background-color: #4f46e5;
}
QComboBox:focus {
    border: 2px solid #6366f1;
}
QComboBox::drop-down {
    border: none;
    width: 30px;
    subcontrol-origin: padding;
    subcontrol-position: top right;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #94a3b8;
    width: 0;
    height: 0;
}
QComboBox::down-arrow:on {
    border-top: none;
    border-bottom: 5px solid #94a3b8;
}
QComboBox QAbstractItemView {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    selection-background-color: #4f46e5;
    selection-color: #ffffff;
    padding: 4px;
}
QScrollBar:vertical {
    background-color: #0f172a;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background-color: #334155;
    border-radius: 3px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background-color: #475569;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background-color: #0f172a;
    height: 6px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal {
    background-color: #334155;
    border-radius: 3px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background-color: #475569;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget::item {
    background-color: transparent;
    color: #cbd5e1;
    padding: 10px 14px;
    border-radius: 8px;
    margin: 2px 4px;
}
QListWidget::item:selected {
    background-color: rgba(99, 102, 241, 0.18);
    color: #e0e7ff;
    border: 1px solid rgba(99, 102, 241, 0.4);
}
QListWidget::item:hover:!selected {
    background-color: #1e293b;
}
QSplitter::handle {
    background-color: #1e293b;
}
QSplitter::handle:horizontal {
    width: 2px;
}
QMessageBox {
    background-color: #0f172a;
}
QMessageBox QLabel {
    color: #e2e8f0;
}
QMessageBox QPushButton {
    min-width: 80px;
}
"""


class OrchestratorWindow(QMainWindow):
    """Main window. All system access goes through Interface Layer.

    ERROR HANDLING:
    - All API calls return InterfaceResult (ok/data/error)
    - Errors are displayed in the error_banner
    - SAFE MODE blocks mutating actions and shows banner
    - QFileSystemWatcher is PRIMARY; QTimer fallback is WARNING-ONLY
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Orchestrator")
        self.setMinimumSize(1400, 900)
        self.setStyleSheet(DARK_STYLESHEET)

        # SINGLE system access point — Interface Layer
        self.api = OrchestratorInterface()

        self._build_ui()
        self._setup_file_watcher()
        self._setup_fallback_timer()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        self.sidebar = SidebarWidget(self.api)
        self.sidebar.project_selected.connect(self._on_project_selected)
        layout.addWidget(self.sidebar)

        # Main content area
        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(12)

        # Error banner (hidden by default)
        self.error_banner = QLabel("")
        self.error_banner.setStyleSheet(
            "background-color: rgba(220, 38, 38, 0.15); color: #f87171; "
            "padding: 10px 16px; border-radius: 8px; border: 1px solid rgba(220, 38, 38, 0.3); "
            "font-size: 12px; font-weight: 500;"
        )
        self.error_banner.setWordWrap(True)
        self.error_banner.hide()
        main_layout.addWidget(self.error_banner)

        # Header
        header = QFrame()
        header.setObjectName("card")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 16, 12)

        self.header_title = QLabel("Select a project to begin")
        self.header_title.setObjectName("title")
        header_layout.addWidget(self.header_title)

        self.header_badge = QLabel("SYSTEM LAYER")
        self.header_badge.setObjectName("badge")
        header_layout.addWidget(self.header_badge)

        self.header_context = QLabel("")
        self.header_context.setStyleSheet("color: #64748b; font-size: 12px;")
        header_layout.addStretch()
        header_layout.addWidget(self.header_context)

        main_layout.addWidget(header)

        # Content stack
        self.content_stack = QStackedWidget()

        # Page 1: Empty state
        self.empty_page = self._build_empty_page()
        self.content_stack.addWidget(self.empty_page)

        # Page 2: Project dashboard
        self.dashboard_page = self._build_dashboard_page()
        self.content_stack.addWidget(self.dashboard_page)

        main_layout.addWidget(self.content_stack, 1)
        layout.addWidget(main, 1)

    def _build_empty_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignCenter)

        icon = QLabel("◈")
        icon.setStyleSheet("font-size: 48px; color: #334155; margin-bottom: 16px;")
        icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon)

        msg = QLabel("Select a project from the sidebar")
        msg.setStyleSheet("font-size: 14px; color: #64748b;")
        msg.setAlignment(Qt.AlignCenter)
        layout.addWidget(msg)

        return page

    def _build_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        # Status cards row
        self.status_panel = StatusPanelWidget()
        self.status_panel.status_changed.connect(self._on_status_changed)
        layout.addWidget(self.status_panel)

        # PRD Loader
        self.prd_loader = PrdLoaderWidget(self.api)
        self.prd_loader.prd_loaded.connect(self._on_prd_loaded)
        layout.addWidget(self.prd_loader)

        # Prompt + Response split
        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        self.prompt_viewer = PromptViewerWidget()
        bottom.addWidget(self.prompt_viewer, 1)

        self.response_panel = ResponsePanelWidget(self.api)
        self.response_panel.response_submitted.connect(self._on_response_submitted)
        bottom.addWidget(self.response_panel, 1)

        layout.addLayout(bottom, 1)

        # Workflow controls
        self.workflow_controls = WorkflowControlsWidget()
        self.workflow_controls.advance_clicked.connect(self._on_advance)
        self.workflow_controls.refresh_clicked.connect(self._on_manual_refresh)
        layout.addWidget(self.workflow_controls)

        return page

    # ── Error Banner ──

    def _show_error(self, code: str, message: str):
        self.error_banner.setText(f"[{code}] {message}")
        self.error_banner.show()

    def _hide_error(self):
        self.error_banner.clear()
        self.error_banner.hide()

    def _handle_result(self, result: InterfaceResult) -> Optional[object]:
        """Process InterfaceResult. Returns data if ok, shows banner if error."""
        if not result.ok:
            err = result.error
            if err:
                self._show_error(err.code, err.message)
            return None
        self._hide_error()
        return result.data

    # ── File Sync: QFileSystemWatcher PRIMARY, QTimer FALLBACK ──

    def _setup_file_watcher(self):
        """PRIMARY sync mechanism: native OS file change events."""
        self.watcher = QFileSystemWatcher()
        self.watcher.fileChanged.connect(self._on_file_changed)

    def _setup_fallback_timer(self):
        """FALLBACK: timer checks if file changed on disk but watcher missed it."""
        self.fallback_timer = QTimer()
        self.fallback_timer.timeout.connect(self._on_fallback_tick)
        self.fallback_timer.start(5000)
        self._fallback_warned = False
        self._last_sync_time = time.time()

    def _on_fallback_tick(self):
        """Compare file mtime to last known sync. Warn only if file changed silently."""
        status_path = self.api.get_status_file_path()
        if not status_path or not os.path.exists(status_path):
            return
        try:
            mtime = os.path.getmtime(status_path)
        except OSError:
            return
        # If file modified on disk more recently than our last sync, watcher missed it
        if mtime > self._last_sync_time + 1 and not self._fallback_warned:
            self._show_error("SYNC_WARNING", "File watcher may have missed changes. Click Refresh to sync.")
            self._fallback_warned = True

    def _on_file_changed(self, path):
        """PRIMARY trigger: file changed on disk."""
        status_path = self.api.get_status_file_path()
        if status_path == path:
            self._last_sync_time = time.time()
            self._fallback_warned = False
            if path not in self.watcher.files():
                self.watcher.addPath(path)
            self._refresh()

    def _on_manual_refresh(self):
        """Manual refresh button: user explicitly requests sync."""
        self._last_sync_time = time.time()
        self._fallback_warned = False
        self._hide_error()
        self._refresh()

    def _on_project_selected(self, project_name):
        """Select project via Interface Layer."""
        result = self.api.select_project(project_name)
        if not self._handle_result(result):
            return

        self.header_title.setText(project_name)
        self.header_context.setText(f"Runtime Context: {project_name}")
        self.content_stack.setCurrentIndex(1)

        status_path = self.api.get_status_file_path()
        if status_path:
            if self.watcher.files():
                self.watcher.removePaths(self.watcher.files())
            self.watcher.addPath(status_path)

        self._refresh()

    def _refresh(self):
        """Refresh all dashboard data through Interface Layer."""
        try:
            # Status
            status_result = self.api.get_status()
            status = self._handle_result(status_result)
            if status:
                self.status_panel.set_status(status)
                self.workflow_controls.set_status(status)

            # Prompt
            prompt_result = self.api.get_next_prompt()
            prompt = self._handle_result(prompt_result)
            if prompt:
                self.prompt_viewer.set_prompt(prompt)
            else:
                self.prompt_viewer.clear()

            # PRD
            self.prd_loader.refresh()
            self.response_panel.set_project(self.api.get_active_project_name())

            # Safe mode indicator
            if self.api.is_safe_mode():
                err = self.api.get_last_error()
                if err:
                    self._show_error(f"SAFE_MODE | {err.code}", err.message)

        except Exception as e:
            self._show_error("UI_EXCEPTION", f"Refresh failed: {e}")
        finally:
            self._last_sync_time = time.time()

    def _on_status_changed(self, phase, task):
        """UI → Interface API → Core Engine → Status.md"""
        result = self.api.update_status(phase, task)
        self._handle_result(result)
        self._refresh()

    def _on_prd_loaded(self, prd_type, prd_path):
        self._hide_error()
        self._refresh()

    def _on_response_submitted(self, result):
        self._hide_error()
        self._refresh()

    def _on_advance(self):
        """UI → Interface API → Core Engine → Status.md"""
        result = self.api.advance_workflow()
        self._handle_result(result)
        self._refresh()
