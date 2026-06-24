"""Main application window — frameless, premium shell.

Connects to Interface Layer (interface/api.py) exclusively.
"""
import sys
import os

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QLabel, QFrame, QSizePolicy, QApplication, QPushButton
)
from PySide6.QtCore import Qt, QTimer, QFileSystemWatcher, QPoint, QRect
from PySide6.QtGui import QMouseEvent, QCursor, QPainter, QColor, QPen

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from interface.api import OrchestratorInterface, InterfaceResult

from ..design import colors as c
from ..design import spacing as s
from ..design.theme import generate_stylesheet
from .title_bar import TitleBar
from ..pages.dashboard import DashboardPage
from ..pages.diagnostics import DiagnosticsPage
from ..components.toast import ToastManager


class MainWindow(QMainWindow):
    """Premium frameless main window."""

    def __init__(self):
        super().__init__()
        self.api = OrchestratorInterface()
        self._current_project_name: str = ""  # V3.2-A.1: Track for filter reset

        # ── Frameless setup ──
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setMinimumSize(900, 600)
        self.resize(1280, 800)

        # ── Central widget ──
        central = QWidget()
        central.setObjectName("mainContainer")
        central.setStyleSheet(f"""
            QWidget#mainContainer {{
                background-color: {c.BG_PRIMARY};
                border-radius: 12px;
                border: 1px solid {c.BORDER_SUBTLE};
            }}
        """)
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Title bar ──
        self.title_bar = TitleBar()
        self.title_bar.btn_close.clicked.connect(self.close)
        self.title_bar.btn_minimize.clicked.connect(self.showMinimized)
        self.title_bar.btn_maximize.clicked.connect(self._toggle_maximize)
        main_layout.addWidget(self.title_bar)

        # ── Body ──
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        main_layout.addWidget(body, 1)

        # ── Sidebar ──
        self.sidebar = self._build_sidebar()
        body_layout.addWidget(self.sidebar)

        # ── Content area ──
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet(f"background-color: {c.BG_PRIMARY};")
        body_layout.addWidget(self.content_stack, 1)

        # ── Pages ──
        self.empty_page = self._build_empty_page()
        self.content_stack.addWidget(self.empty_page)

        self.dashboard_page = DashboardPage()
        self.dashboard_page.advance_requested.connect(self._on_advance)
        self.dashboard_page.refresh_requested.connect(self._on_manual_refresh)
        self.dashboard_page.response_submitted.connect(self._on_response_submitted)
        self.dashboard_page.launch_agent_requested.connect(self._on_launch_agent)
        self.dashboard_page.add_improvement_requested.connect(self._on_add_improvement)
        self.dashboard_page.add_ahwi_requested.connect(self._on_add_ahwi)
        self.dashboard_page.approve_requested.connect(self._on_approve_task)
        self.dashboard_page.reject_requested.connect(self._on_reject_task)
        self.dashboard_page.github_link_requested.connect(self._on_github_link_clicked)
        self.dashboard_page.github_btn.hide()
        self.content_stack.addWidget(self.dashboard_page)

        self.diagnostics_page = DiagnosticsPage(self.api)
        self.content_stack.addWidget(self.diagnostics_page)

        # ── Toast manager ──
        self.toast = ToastManager(self)

        # ── Watcher timer ──
        self._watch_timer = QTimer(self)
        self._watch_timer.setInterval(1000)
        self._watch_timer.timeout.connect(self._on_watch_tick)
        self._watching_file_path = None
        self._watching_initial_mtime = None

        # ── Resize state (handled via eventFilter on central widget) ──
        self._resize_margin = 5
        self._resizing = False
        self._resize_dir = None
        self._resize_start_geom = None
        self._resize_start_pos = None
        central.installEventFilter(self)

        # ── File sync ──
        self._setup_file_watcher()
        self._setup_fallback_timer()

    # ── Window controls ──

    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def eventFilter(self, watched, event):
        """Handle window edge resize and project item clicks."""
        etype = event.type()

        # Handle clicks on project list items
        if etype == event.Type.MouseButtonPress:
            w = watched
            proj_name = None
            while w:
                proj_name = w.property("project_name")
                if proj_name:
                    break
                w = w.parentWidget() if hasattr(w, "parentWidget") else None
            if proj_name:
                self._on_project_selected(proj_name)
                return True

        if watched is not self.centralWidget():
            return False

        if etype == event.Type.MouseMove:
            pos = event.position().toPoint()
            w = self.centralWidget().width()
            h = self.centralWidget().height()
            left = pos.x() < self._resize_margin
            right = pos.x() > w - self._resize_margin
            top = pos.y() < self._resize_margin
            bottom = pos.y() > h - self._resize_margin

            if self._resizing and self._resize_dir:
                delta = event.globalPosition().toPoint() - self._resize_start_pos
                geom = QRect(self._resize_start_geom)
                if "left" in self._resize_dir:
                    geom.setLeft(geom.left() + delta.x())
                if "right" in self._resize_dir:
                    geom.setRight(geom.right() + delta.x())
                if "top" in self._resize_dir:
                    geom.setTop(geom.top() + delta.y())
                if "bottom" in self._resize_dir:
                    geom.setBottom(geom.bottom() + delta.y())
                min_w, min_h = 900, 600
                if geom.width() < min_w:
                    if "left" in self._resize_dir:
                        geom.setLeft(geom.right() - min_w)
                    else:
                        geom.setRight(geom.left() + min_w)
                if geom.height() < min_h:
                    if "top" in self._resize_dir:
                        geom.setTop(geom.bottom() - min_h)
                    else:
                        geom.setBottom(geom.top() + min_h)
                self.setGeometry(geom)
                return True

            # Update cursor but allow event through
            if top and left or bottom and right:
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif top and right or bottom and left:
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            elif top or bottom:
                self.setCursor(Qt.CursorShape.SizeVerCursor)
            elif left or right:
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
            return False

        if etype == event.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                pos = event.position().toPoint()
                w = self.centralWidget().width()
                h = self.centralWidget().height()
                left = pos.x() < self._resize_margin
                right = pos.x() > w - self._resize_margin
                top = pos.y() < self._resize_margin
                bottom = pos.y() > h - self._resize_margin
                if left or right or top or bottom:
                    self._resizing = True
                    self._resize_start_geom = self.geometry()
                    self._resize_start_pos = event.globalPosition().toPoint()
                    dirs = []
                    if top: dirs.append("top")
                    if bottom: dirs.append("bottom")
                    if left: dirs.append("left")
                    if right: dirs.append("right")
                    self._resize_dir = tuple(dirs)
                    return True
            return False

        if etype == event.Type.MouseButtonRelease:
            if self._resizing:
                self._resizing = False
                self._resize_dir = None
                return True
            return False

        return False

    def showEvent(self, event):
        super().showEvent(event)
        # Initialize sidebar with projects
        self._refresh_projects()

        # Auto-select the first project if available to ensure active context is loaded immediately
        result = self.api.list_projects_with_status()
        if result.ok and result.data:
            first_project = result.data[0].name
            self._on_project_selected(first_project)

    # ── Sidebar ──

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setFixedWidth(s.SIDEBAR_WIDTH)
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {c.BG_SECONDARY};
                border: none;
                border-right: 1px solid {c.BORDER_SUBTLE};
                border-radius: 0px;
            }}
        """)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(8)

        # Logo
        logo = QLabel("◈  AI Orchestrator")
        logo.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-size: 15px; font-weight: 600;")
        layout.addWidget(logo)

        # Divider
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background-color: {c.BORDER_SUBTLE};")
        layout.addWidget(divider)

        # Section: Projects
        section = QLabel("PROJECTS")
        section.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 10px; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(section)

        # New project button
        new_project_btn = QPushButton("+ New Project")
        new_project_btn.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: 8px 12px;
                border-radius: {s.RADIUS_SM}px;
                color: {c.ACCENT};
                background: {c.ACCENT_SUBTLE};
                border: 1px solid {c.ACCENT};
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: {c.ACCENT};
                color: #FFFFFF;
            }}
        """)
        new_project_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_project_btn.clicked.connect(self._show_new_project_dialog)
        layout.addWidget(new_project_btn)

        # Project list container
        self.project_list = QWidget()
        self.project_list_layout = QVBoxLayout(self.project_list)
        self.project_list_layout.setContentsMargins(0, 0, 0, 0)
        self.project_list_layout.setSpacing(4)
        self.project_list_layout.addStretch()
        layout.addWidget(self.project_list)

        # Section: System
        system_section = QLabel("SYSTEM")
        system_section.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 10px; font-weight: 600; letter-spacing: 0.5px; margin-top: 12px;")
        layout.addWidget(system_section)

        # Diagnostics button
        self.diagnostics_btn = QPushButton("⚙  Diagnostics")
        self.diagnostics_btn.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: 8px 12px;
                border-radius: {s.RADIUS_SM}px;
                color: {c.TEXT_SECONDARY};
                background: transparent;
                border: none;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: {c.SURFACE_HOVER};
                color: {c.TEXT_PRIMARY};
            }}
        """)
        self.diagnostics_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.diagnostics_btn.clicked.connect(self._show_diagnostics_page)
        layout.addWidget(self.diagnostics_btn)

        # Clear state cache button (rebuilds status.md from the event journal)
        self.clear_cache_btn = QPushButton("↻  Clear State Cache")
        self.clear_cache_btn.setStyleSheet(self.diagnostics_btn.styleSheet())
        self.clear_cache_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_cache_btn.setToolTip(
            "Delete the status.md cache and rebuild it from the event journal "
            "(the source of truth)."
        )
        self.clear_cache_btn.clicked.connect(self._on_clear_state_cache)
        layout.addWidget(self.clear_cache_btn)

        layout.addStretch()

        # Footer
        footer = QLabel("v3.0")
        footer.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 10px;")
        layout.addWidget(footer)

        return sidebar

    def _refresh_projects(self):
        # Clear existing
        while self.project_list_layout.count() > 1:
            item = self.project_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        result = self.api.list_projects_with_status()
        if not result.ok:
            err = QLabel("No projects found")
            err.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
            self.project_list_layout.insertWidget(0, err)
            return

        projects = result.data or []
        for proj in projects:
            item = self._make_project_item(
                proj.name, proj.status_label, proj.status_color, proj.completion_percentage
            )
            item.installEventFilter(self)
            for child in item.findChildren(QWidget):
                child.installEventFilter(self)
            self.project_list_layout.insertWidget(self.project_list_layout.count() - 1, item)

    def _make_project_item(self, name: str, status_label: str, status_color: str, pct: int):
        widget = QWidget()
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
        widget.setProperty("project_name", name)
        widget.setStyleSheet(f"""
            QWidget {{
                background: transparent;
                border-radius: {s.RADIUS_SM}px;
            }}
            QWidget:hover {{
                background: {c.BG_QUATERNARY};
            }}
        """)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY}; font-size: 13px;")
        layout.addWidget(name_lbl, 1)

        from ..components.badge import Badge
        badge = Badge(f"● {status_label}", status_color)
        layout.addWidget(badge)

        pct_lbl = QLabel(f"{pct}%")
        pct_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 11px;")
        layout.addWidget(pct_lbl)

        return widget

    def _on_project_selected(self, name: str):
        result = self.api.select_project(name)
        if result.ok:
            self._current_project_name = name  # V3.2-A.1: Track for filter reset
            status_path = self.api.get_status_file_path()
            if status_path:
                if self.watcher.files():
                    self.watcher.removePaths(self.watcher.files())
                self.watcher.addPath(status_path)
            self.dashboard_page.github_btn.show()

            # If the user is currently on the Diagnostics page, update its
            # project-specific checks in place instead of redirecting them.
            if self.content_stack.currentIndex() == 2:
                self.title_bar.title_label.setText(
                    f"AI Orchestrator — Environment Diagnostics ({name})"
                )
                self.diagnostics_page._run_checks()
                self._refresh_dashboard()
                return

            self.title_bar.title_label.setText(f"AI Orchestrator — {name}")
            self.content_stack.setCurrentIndex(1)
            self._refresh_dashboard()

    # ── Empty page ──

    def _build_empty_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("◈")
        icon.setStyleSheet(f"font-size: 48px; color: {c.BORDER_DEFAULT};")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)

        msg = QLabel("Select a project from the sidebar")
        msg.setStyleSheet(f"font-size: 14px; color: {c.TEXT_TERTIARY};")
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(msg)

        return page

    def _refresh_dashboard(self):
        """Pull fresh data through Interface Layer and update UI."""
        # Preserve active watcher if the target expected file path hasn't changed.
        preserve_watcher = False
        if hasattr(self, "_watch_timer") and self._watch_timer.isActive():
            path_res = self.api.get_expected_file_path()
            if path_res.ok and path_res.data and path_res.data == getattr(self, "_watching_file_path", None):
                preserve_watcher = True

        if not preserve_watcher:
            if hasattr(self, "_watch_timer"):
                self._watch_timer.stop()
            if hasattr(self, "dashboard_page") and hasattr(self.dashboard_page, "response_panel"):
                self.dashboard_page.response_panel.set_watching_state(False)

        import time

        active_phase_name = "Unknown"
        active_task_name = "—"

        # Timeline & Status (V3.2 hierarchical timeline)
        timeline_result = self.api.get_workflow_timeline()
        if timeline_result.ok:
            steps = timeline_result.data or []

            # Track current phase for grouping
            current_phase = "Unknown"
            items = []
            for s in steps:
                if s.type == "PHASE":
                    current_phase = s.id or s.name
                items.append({
                    "id": s.id,
                    "type": s.type,
                    "name": s.name,
                    "status": s.status,
                    "priority": s.priority,
                    "origin": s.origin,
                    "creator": s.creator,
                    "parent_id": s.parent_id,
                    "linked_task": s.linked_task,
                    "is_nested": s.is_nested,
                    "phase_id": current_phase,
                })

            # V3.2-A.1: Pass project_id for filter reset on project switch
            self.dashboard_page.timeline.set_items(items, project_id=self._current_project_name)

            # Update status cards from current context
            current = next((s for s in steps if s.status == "CURRENT"), None)
            if current:
                # Find the phase of the current task
                temp_phase = "Unknown"
                for s in steps:
                    if s.type == "PHASE":
                        temp_phase = s.id or s.name
                    if s.id == current.id:
                        active_phase_name = temp_phase
                        break
                
                active_task_name = f"{current.id} — {current.name}" if current.id else current.name

                self.dashboard_page.phase_card.set_value(active_phase_name)
                self.dashboard_page.task_card.set_value(current.name)
                self.dashboard_page.role_card.set_value(current.origin)
                # V3.2: Update current task indicator
                self.dashboard_page.current_task_indicator.set_task(current.id, current.name)
            else:
                self.dashboard_page.phase_card.set_value("—")
                self.dashboard_page.task_card.set_value("—")
                self.dashboard_page.role_card.set_value("—")
                self.dashboard_page.current_task_indicator.clear()
        elif not timeline_result.ok:
            err = timeline_result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error", 6000)

        # Validation status (for the validation card + controls)
        status_result = self.api.get_checkpoint()
        workflow_step = ""
        if status_result.ok and status_result.data:
            status = status_result.data
            workflow_step = status.workflow_step
            self.dashboard_page.validation_card.set_value(status.validation_state)
            is_submitted = status.validation_state == "SUBMITTED"
            self.dashboard_page.controls.update_states(status.can_advance, is_submitted, workflow_step)

            if active_phase_name == "Unknown" and status.phase:
                active_phase_name = status.phase
            if active_task_name == "—" and status.current_context_id:
                active_task_name = status.current_context_id
        elif not status_result.ok:
            err = status_result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error", 6000)

        # Prompt
        prompt_result = self.api.get_next_prompt()
        if prompt_result.ok and prompt_result.data:
            prompt = prompt_result.data
            self.dashboard_page.prompt_panel.set_prompt(
                prompt.title, prompt.rendered, phase=active_phase_name, task=active_task_name
            )
        elif prompt_result.ok:
            self.dashboard_page.prompt_panel.clear()
        else:
            err = prompt_result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error", 6000)

        # Requirements
        prd_result = self.api.get_prd_files()
        if prd_result.ok and prd_result.data:
            self.dashboard_page.requirements_panel.set_files([
                {"name": f.name, "category": f.category, "size": f.size}
                for f in prd_result.data
            ])
        else:
            self.dashboard_page.requirements_panel.set_files([])

        # GitHub Remote URL Check
        remote_res = self.api.get_project_git_remote()
        if remote_res.ok:
            self.dashboard_page.set_github_remote(remote_res.data)
        else:
            self.dashboard_page.set_github_remote("")

        # Safe mode check
        if self.api.is_safe_mode():
            err = self.api.get_last_error()
            if err:
                self.toast.show(f"SAFE MODE: {err.message}", "error", 8000)

        # Update sync time
        self._last_sync_time = time.time()

    # ── Action handlers ──

    def _on_add_improvement(self):
        """Open file dialog and trigger change request workflow."""
        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Improvement PRD", "", "Markdown Files (*.md);;All Files (*)"
        )
        if not file_path:
            return
        active = self.api.get_active_project_name()
        if not active:
            self.toast.show("No active project", "error")
            return
        result = self.api.trigger_change_request(active, file_path)
        if result.ok:
            self.toast.show("Change request triggered. Workflow moved to PROMPT-100.", "success")
            self._refresh_dashboard()
            self._refresh_projects()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_advance(self):
        result = self.api.advance_workflow()
        if result.ok:
            self.toast.show("Workflow advanced", "success")
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_response_submitted(self, text: str):
        result = self.api.submit_response(text)
        if result.ok:
            self.toast.show("Response submitted", "success")
            self.dashboard_page.response_panel.clear_feedback()
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.dashboard_page.response_panel.set_feedback(err.message, error=True)
                self.toast.show(f"[{err.code}] {err.message}", "error")
            self._refresh_dashboard()

    def _on_launch_agent(self):
        # Always clear response panel textarea and feedback when starting
        self.dashboard_page.response_panel._text.clear()
        self.dashboard_page.response_panel.clear_feedback()

        # 1. Copy prompt to clipboard
        result = self.api.copy_prompt()
        if not result.ok:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")
            return

        # 2. Query expected file path
        path_res = self.api.get_expected_file_path()
        if path_res.ok and path_res.data:
            file_path = path_res.data
            self._watching_file_path = file_path
            
            # Check if file is outdated
            is_outdated = False
            if os.path.exists(file_path):
                status_res = self.api.get_checkpoint()
                if status_res.ok and status_res.data:
                    workflow_step = status_res.data.workflow_step
                    task_id = status_res.data.current_context_id
                    status_file_str = self.api.get_status_file_path()
                    if status_file_str:
                        from pathlib import Path
                        gov_dir = Path(status_file_str).parent
                        review_candidates = []
                        if workflow_step == "PROMPT-001_CORRECTION":
                            review_candidates = [
                                gov_dir / "reports" / "reviews" / f"{task_id}-plan-review.md",
                                gov_dir / "reviews" / f"{task_id}_plan-review.md",
                                gov_dir / "reviews" / f"{task_id}-plan-review.md",
                                gov_dir / "plans" / f"{task_id}_plan-review.md",
                                gov_dir / "plans" / f"{task_id}-plan-review.md",
                                gov_dir / "reports" / f"{task_id}_plan-review.md",
                                gov_dir / "reports" / "reviews" / f"{task_id}_plan-review.md",
                                gov_dir / "reports" / f"{task_id}-plan-review.md",
                                gov_dir / f"{task_id}_plan-review.md",
                                gov_dir / f"{task_id}-plan-review.md",
                            ]
                        elif workflow_step == "PROMPT-003_CORRECTION":
                            review_candidates = [
                                gov_dir / "reports" / "reviews" / f"{task_id}-development-review.md",
                                gov_dir / "reviews" / f"{task_id}_development-review.md",
                                gov_dir / "reviews" / f"{task_id}-development-review.md",
                                gov_dir / "reports" / f"{task_id}_development-review.md",
                                gov_dir / "reports" / "reviews" / f"{task_id}_development-review.md",
                                gov_dir / "reports" / f"{task_id}-development-review.md",
                                gov_dir / "developements" / f"{task_id}_development-review.md",
                                gov_dir / "developements" / f"{task_id}-development-review.md",
                                gov_dir / "developments" / f"{task_id}_development-review.md",
                                gov_dir / "developments" / f"{task_id}-development-review.md",
                                gov_dir / f"{task_id}_development-review.md",
                                gov_dir / f"{task_id}-development-review.md",
                            ]
                        
                        review_file = None
                        for c in review_candidates:
                            if c.exists():
                                review_file = c
                                break
                        
                        if review_file:
                            try:
                                if os.path.getmtime(file_path) < os.path.getmtime(review_file):
                                    is_outdated = True
                            except OSError:
                                pass
            
            if os.path.exists(file_path) and os.path.isdir(file_path):
                # If it's a directory (PROMPT-000), check if all files already exist
                try:
                    res = self.api.validate_and_get_governance_tree()
                    if res.ok and res.data:
                        tree_markdown = res.data["tree_markdown"]
                        all_exist = res.data["all_exist"]
                        if all_exist:
                            self.dashboard_page.response_panel._text.setPlainText(tree_markdown)
                            self.toast.show("Gouvernance déjà initialisée !", "success", 3000)
                            self._on_response_submitted(tree_markdown)
                            return
                except Exception:
                    pass

            # If the file already exists with content and is NOT outdated, load it immediately
            if os.path.exists(file_path) and not os.path.isdir(file_path) and not is_outdated:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    if len(content.strip()) > 10:
                        self.dashboard_page.response_panel._text.setPlainText(content)
                        self.toast.show("Rapport chargé depuis le fichier existant !", "success", 3000)
                        return
                except Exception:
                    pass
                
            self._watching_initial_mtime = None
            if os.path.exists(file_path):
                try:
                    self._watching_initial_mtime = os.path.getmtime(file_path)
                except OSError:
                    pass
            # Start timer & update UI
            self._watch_timer.start()
            self.dashboard_page.response_panel.set_watching_state(True, file_path)
            if is_outdated:
                self.toast.show("Prompt copié & Attente d'une mise à jour du fichier...", "info", 4000)
            else:
                self.toast.show("Prompt copié & Surveillance démarrée !", "success", 3000)
        else:
            self.toast.show("Prompt copié (Fichier attendu non déterminé)", "info", 3000)

    def _on_watch_tick(self):
        # Dynamically query the expected file path on each tick to support alternative candidate paths
        path_res = self.api.get_expected_file_path()
        if not path_res.ok or not path_res.data:
            self._watch_timer.stop()
            self.dashboard_page.response_panel.set_watching_state(False)
            return

        file_path = path_res.data
        if file_path != self._watching_file_path:
            self._watching_file_path = file_path
            self.dashboard_page.response_panel.set_watching_state(True, file_path)

        if os.path.exists(file_path):
            if os.path.isdir(file_path):
                try:
                    res = self.api.validate_and_get_governance_tree()
                    if res.ok and res.data:
                        data = res.data
                        tree_markdown = data["tree_markdown"]
                        all_exist = data["all_exist"]
                        
                        # Update response panel input
                        self.dashboard_page.response_panel._text.setPlainText(tree_markdown)
                        
                        if all_exist:
                            # Stop timer & clear UI watching state
                            self._watch_timer.stop()
                            self.dashboard_page.response_panel.set_watching_state(False)
                            self.toast.show("Gouvernance initialisée avec succès !", "success")
                            self._on_response_submitted(tree_markdown)
                except Exception:
                    pass
                return

            try:
                current_mtime = os.path.getmtime(file_path)
            except OSError:
                return

            # Check if it was newly created or updated
            is_updated = False
            if self._watching_initial_mtime is None:
                is_updated = True
            elif current_mtime > self._watching_initial_mtime:
                is_updated = True
                
            if is_updated:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    if len(content.strip()) > 10:
                        # Update response panel input
                        self.dashboard_page.response_panel._text.setPlainText(content)
                        
                        # Stop timer & clear UI watching state
                        self._watch_timer.stop()
                        self.dashboard_page.response_panel.set_watching_state(False)
                        self.toast.show("Rapport chargé automatiquement !", "success")
                except Exception as e:
                    # Let it retry next tick if read failed (e.g. file is locked during write)
                    pass

    def _on_manual_refresh(self):
        self._fallback_warned = False
        self._refresh_dashboard()
        self.toast.show("Refreshed", "info", 2000)

    def _show_diagnostics_page(self):
        """Switch content stack to show environment diagnostics."""
        self.title_bar.title_label.setText("AI Orchestrator — Environment Diagnostics")
        self.content_stack.setCurrentIndex(2)
        self.diagnostics_page._run_checks()

    def _on_clear_state_cache(self):
        """Clear the status.md cache and rebuild it from the event journal.

        The journal (timeline-events.jsonl) is the source of truth; status.md is
        a regenerable cache, so this is a safe recovery action.
        """
        from PySide6.QtWidgets import QMessageBox

        if not self.api.get_active_project_name():
            self.toast.show("No active project", "error")
            return

        confirm = QMessageBox.question(
            self,
            "Clear State Cache",
            "Delete status.md and rebuild it from the event journal "
            "(the source of truth)?\n\nNo history is lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        clear_res = self.api.clear_status_cache()
        if not clear_res.ok:
            err = clear_res.error
            self.toast.show(
                f"[{err.code}] {err.message}" if err else "Failed to clear cache",
                "error",
            )
            return

        rebuild_res = self.api.rebuild_status_cache()
        if rebuild_res.ok:
            self.toast.show("State cache rebuilt from journal", "success")
        else:
            # Cache cleared; it will auto-heal on next read even without a rebuild.
            self.toast.show("Cache cleared (will rebuild on next read)", "info")
        self._refresh_dashboard()

    def _show_new_project_dialog(self):
        """Open modal dialog to create a new project."""
        from PySide6.QtWidgets import QDialog, QLineEdit, QFileDialog, QDialogButtonBox, QFormLayout

        dlg = QDialog(self)
        dlg.setWindowTitle("Create New Project")
        dlg.setMinimumWidth(400)
        dlg.setStyleSheet(f"""
            QDialog {{
                background-color: {c.BG_TERTIARY};
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
            }}
            QLineEdit {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_SM}px;
                padding: 8px 12px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {c.ACCENT};
            }}
            QPushButton {{
                background-color: {c.ACCENT};
                color: #FFFFFF;
                border: none;
                border-radius: {s.RADIUS_SM}px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {c.ACCENT_HOVER};
            }}
        """)

        layout = QFormLayout(dlg)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        name_input = QLineEdit()
        name_input.setPlaceholderText("project-name")
        layout.addRow("Project Name:", name_input)

        desc_input = QLineEdit()
        desc_input.setPlaceholderText("Short description...")
        layout.addRow("Description:", desc_input)

        prd_path_label = QLabel("No file selected")
        prd_path_label.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 12px;")
        prd_path = [""]

        def pick_prd():
            path, _ = QFileDialog.getOpenFileName(
                dlg, "Select Initial PRD", "", "Markdown Files (*.md);;All Files (*)"
            )
            if path:
                prd_path[0] = path
                prd_path_label.setText(os.path.basename(path))
                prd_path_label.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-size: 12px;")

        prd_btn = QPushButton("Select File")
        prd_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_SM}px;
                padding: 6px 12px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {c.SURFACE_HOVER};
            }}
        """)
        prd_btn.clicked.connect(pick_prd)
        prd_row = QHBoxLayout()
        prd_row.addWidget(prd_btn)
        prd_row.addWidget(prd_path_label, 1)
        layout.addRow("Initial PRD:", prd_row)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addRow(btns)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        name = name_input.text().strip()
        description = desc_input.text().strip()
        if not name or not prd_path[0]:
            self.toast.show("Project name and PRD file are required", "error")
            return

        result = self.api.create_project(name, description, prd_path[0])
        if result.ok:
            self.toast.show(f"Project '{name}' created", "success")
            self._refresh_projects()
            self._on_project_selected(name)
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    # ── File Sync ──

    def _setup_file_watcher(self):
        self.watcher = QFileSystemWatcher()
        self.watcher.fileChanged.connect(self._on_file_changed)

    def _setup_fallback_timer(self):
        self.fallback_timer = QTimer()
        self.fallback_timer.timeout.connect(self._on_fallback_tick)
        self.fallback_timer.start(5000)
        self._fallback_warned = False
        self._last_sync_time = __import__("time").time()

    def _on_fallback_tick(self):
        status_path = self.api.get_status_file_path()
        if not status_path or not os.path.exists(status_path):
            return
        try:
            mtime = os.path.getmtime(status_path)
        except OSError:
            return
        if mtime > self._last_sync_time + 1 and not self._fallback_warned:
            self.toast.show("File sync may have missed changes. Click Refresh to sync.", "warning")
            self._fallback_warned = True

    def _on_file_changed(self, path):
        status_path = self.api.get_status_file_path()
        if status_path == path:
            self._last_sync_time = __import__("time").time()
            self._fallback_warned = False
            if path not in self.watcher.files():
                self.watcher.addPath(path)
            self._refresh_dashboard()

    # ── Review and Ad-Hoc Task Action Handlers ──

    def _on_approve_task(self):
        result = self.api.approve_task()
        if result.ok:
            self.toast.show("Task approved. Git commit created automatically.", "success")
            advance_result = self.api.advance_workflow()
            if advance_result.ok:
                self.toast.show("Workflow advanced to next step.", "success")
            else:
                err = advance_result.error
                if err and err.code != "ADVANCE_BLOCKED":
                    self.toast.show(f"Auto-advance skipped: {err.message}", "info")
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_reject_task(self):
        from PySide6.QtWidgets import QInputDialog
        feedback, ok = QInputDialog.getMultiLineText(
            self, "Reject Task", "Please specify the correction details for the developer:"
        )
        if not ok or not feedback.strip():
            return
        result = self.api.reject_task(feedback)
        if result.ok:
            self.toast.show("Task rejected. Feedback report saved to governance directory.", "success")
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_add_ahwi(self):
        from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QComboBox, QTextEdit, QDialogButtonBox
        dlg = QDialog(self)
        dlg.setWindowTitle("Create Ad-Hoc Task")
        dlg.setMinimumWidth(450)
        dlg.setStyleSheet(f"background-color: {c.BG_SECONDARY}; color: {c.TEXT_PRIMARY};")

        layout = QFormLayout(dlg)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        creator_input = QLineEdit()
        creator_input.setText("User")
        layout.addRow("Creator:", creator_input)

        reason_input = QLineEdit()
        reason_input.setPlaceholderText("Why is this task needed?")
        layout.addRow("Reason:", reason_input)

        impact_input = QLineEdit()
        impact_input.setPlaceholderText("Expected outcome...")
        layout.addRow("Expected Impact:", impact_input)

        priority_combo = QComboBox()
        priority_combo.addItems(["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        priority_combo.setCurrentText("MEDIUM")
        layout.addRow("Priority:", priority_combo)

        prompt_input = QTextEdit()
        prompt_input.setPlaceholderText("Add custom instructions or prompt for the developer agent...")
        prompt_input.setMinimumHeight(120)
        layout.addRow("Custom Prompt:", prompt_input)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addRow(btns)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        creator = creator_input.text().strip()
        reason = reason_input.text().strip()
        impact = impact_input.text().strip()
        priority = priority_combo.currentText()
        custom_prompt = prompt_input.toPlainText().strip()

        if not reason or not impact:
            self.toast.show("Reason and Expected Impact are required", "error")
            return

        result = self.api.create_ad_hoc_task(
            creator=creator,
            reason=reason,
            expected_impact=impact,
            priority=priority,
            custom_prompt=custom_prompt
        )

        if result.ok:
            self.toast.show("Ad-Hoc Task created and activated.", "success")
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_github_link_clicked(self):
        """Show GitHub Integration Manager Dialog."""
        from .github_dialog import GitHubIntegrationDialog
        dlg = GitHubIntegrationDialog(self.api, self)
        
        def handle_project_changed(proj_name):
            self._refresh_projects()
            self._on_project_selected(proj_name)
            self.toast.show(f"Switched to onboarded project '{proj_name}'", "success")

        dlg.project_changed.connect(handle_project_changed)
        dlg.exec()
        self._refresh_dashboard()

