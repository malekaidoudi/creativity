"""Main application window — frameless, premium shell.

Connects to Interface Layer (interface/api.py) exclusively.
"""
import sys
import os

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QLabel, QFrame, QSizePolicy, QApplication, QPushButton,
    QDockWidget,
)
from PySide6.QtCore import Qt, QTimer, QFileSystemWatcher, QPoint, QRect
from PySide6.QtGui import QMouseEvent, QCursor, QPainter, QColor, QPen, QShortcut

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from interface.api import OrchestratorInterface, InterfaceResult

from ..design import colors as c
from ..design import spacing as s
from ..design.theme import generate_stylesheet
from ..design.typography import Fonts
from ..design.icons import Icons
from .title_bar import TitleBar
from ..pages.dashboard import DashboardPage
from ..pages.diagnostics import DiagnosticsPage
from ..components.toast import ToastManager
from ..components.governance_health_dialog import GovernanceHealthDialog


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
        self.dashboard_page.push_changes_requested.connect(self._on_push_changes)
        self.dashboard_page.timeline.task_clicked.connect(self._on_timeline_task_clicked)
        self.dashboard_page.report_runtime_bug_requested.connect(self._on_report_runtime_bug)
        self.dashboard_page.delete_project_requested.connect(self._on_delete_project)
        self.dashboard_page.resume_task_requested.connect(self._on_resume_task)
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

        # ── Keyboard Shortcuts (v3.3.1) ──
        self._setup_shortcuts()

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

        # Handle clicks on project list items (ignore buttons like "Mise à niveau")
        if etype == event.Type.MouseButtonPress:
            from PySide6.QtWidgets import QPushButton
            if isinstance(watched, QPushButton):
                return False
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

        # v3.3.1: Show onboarding tour on first launch
        onboarding_res = self.api.is_onboarding_seen()
        if onboarding_res.ok and not onboarding_res.data:
            shortcuts_res = self.api.get_shortcuts()
            shortcuts = shortcuts_res.data if shortcuts_res.ok else {}
            from ..components.onboarding_tour import OnboardingTour
            tour = OnboardingTour(shortcuts, parent=self)
            tour.exec()
            self.api.mark_onboarding_seen()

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

        # Theme toggle button (v3.3.3)
        self.theme_btn = QPushButton("◐  Toggle Theme")
        self.theme_btn.setStyleSheet(self.diagnostics_btn.styleSheet())
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setToolTip("Switch between light and dark mode")
        self.theme_btn.clicked.connect(self._on_toggle_theme)
        layout.addWidget(self.theme_btn)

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
            is_selected = (proj.name == self._current_project_name)
            item = self._make_project_item(
                proj.name,
                proj.status_label,
                proj.status_color,
                proj.completion_percentage,
                proj.gcs,
                proj.migration_needed,
                is_selected,
            )
            item.installEventFilter(self)
            for child in item.findChildren(QWidget):
                child.installEventFilter(self)
            self.project_list_layout.insertWidget(self.project_list_layout.count() - 1, item)

    def _make_project_item(self, name: str, status_label: str, status_color: str, pct: int, gcs: int = 0, migration_needed: bool = False, is_selected: bool = False):
        widget = QWidget()
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
        widget.setProperty("project_name", name)
        # Highlight selected project with a subtle left border accent
        if is_selected:
            widget.setStyleSheet(f"""
                QWidget {{
                    background: {c.BG_QUATERNARY};
                    border-radius: {s.RADIUS_SM}px;
                    border-left: 3px solid {c.ACCENT};
                }}
                QWidget:hover {{
                    background: {c.BG_QUATERNARY};
                }}
            """)
        else:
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

        # GCS badge
        if gcs >= 90:
            badge_text = f"🟢 {name}"
        elif gcs >= 70:
            badge_text = f"🟡 {name} {gcs}"
        else:
            badge_text = f"🔴 {name} {gcs}"
        name_lbl = QLabel(badge_text)
        name_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY}; font-size: 13px;")
        layout.addWidget(name_lbl, 1)

        # Migration needed upgrade button
        if migration_needed:
            mig_btn = QPushButton("Mise à niveau")
            mig_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {c.WARNING_SUBTLE};
                    color: {c.WARNING};
                    border: 1px solid {c.WARNING};
                    border-radius: {s.RADIUS_SM}px;
                    padding: 2px 6px;
                    font-size: 10px;
                    font-weight: 600;
                }}
                QPushButton:hover {{
                    background: {c.WARNING};
                    color: #FFFFFF;
                }}
            """)
            mig_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            mig_btn.setToolTip(f"Governance migration needed (GCS={gcs})")
            mig_btn.clicked.connect(lambda checked=False, n=name: self._on_migration_button_clicked(n))
            layout.addWidget(mig_btn)

        from ..components.badge import Badge
        # Active badge is blue only when selected; otherwise gray
        if status_label == "Active" and not is_selected:
            badge_variant = "default"
        else:
            badge_variant = status_color
        badge = Badge(f"● {status_label}", badge_variant)
        layout.addWidget(badge)

        pct_lbl = QLabel(f"{pct}%")
        pct_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 11px;")
        layout.addWidget(pct_lbl)

        return widget

    def _on_migration_button_clicked(self, project_name: str):
        """Select the project then open governance health dialog."""
        if self._current_project_name != project_name:
            self._on_project_selected(project_name)
        self._open_governance_dialog(project_name)

    def _on_project_selected(self, name: str):
        # v3.3.2: Save layout of previous project before switching
        if hasattr(self, '_current_project_name') and self._current_project_name:
            self._save_current_layout()

        result = self.api.select_project(name)
        if result.ok:
            self._current_project_name = name  # V3.2-A.1: Track for filter reset
            self.title_bar.set_project_name(name)
            status_path = self.api.get_status_file_path()
            if status_path:
                if self.watcher.files():
                    self.watcher.removePaths(self.watcher.files())
                self.watcher.addPath(status_path)
            self.dashboard_page.github_btn.show()

            # Refresh sidebar so selection highlight & Active badge colors update
            self._refresh_projects()

            # If the user is currently on the Diagnostics page, update its
            # project-specific checks in place instead of redirecting them.
            if self.content_stack.currentIndex() == 2:
                self.title_bar.title_label.setText("Environment Diagnostics")
                self.diagnostics_page._run_checks()
                self._refresh_dashboard()
                return

            self.title_bar.title_label.setText("AI Orchestrator")
            self.content_stack.setCurrentIndex(1)
            self._refresh_dashboard()

            # v3.3.2: Restore layout for this project
            self._restore_project_layout()

            # v3.6.2: Interruption check on selection
            interrupted_res = self.api.detect_interrupted_tasks()
            if interrupted_res.ok and interrupted_res.data:
                from .recovery_dialog import RecoveryDialog
                dlg = RecoveryDialog(self.api, interrupted_res.data, self)
                dlg.exec()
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

        # Fetch validation status first (to get workflow_step)
        status_result = self.api.get_checkpoint()
        workflow_step = ""
        status = None
        if status_result.ok and status_result.data:
            status = status_result.data
            workflow_step = status.workflow_step

        active_phase_name = "Unknown"
        active_task_name = "—"

        # Timeline & Status (V3.2 hierarchical timeline)
        timeline_result = self.api.get_workflow_timeline()
        if timeline_result.ok:
            steps = timeline_result.data or []
            if workflow_step in ("PROMPT-000", ""):
                steps = []  # Clear timeline during initialization phase so old tasks are not shown early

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
                    "assigned_profile": s.assigned_profile,
                    "assigned_service": s.assigned_service,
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
                # V3.2: Update current task indicator using next_prompt to align timeline stages precisely
                step_to_use = status.next_prompt if (status and status.next_prompt and status.next_prompt != "N/A") else workflow_step
                self.dashboard_page.current_task_indicator.set_task(current.id, current.name, step_to_use)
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
        if status:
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
        has_remote = False
        if remote_res.ok:
            self.dashboard_page.set_github_remote(remote_res.data)
            has_remote = bool(remote_res.data)
        else:
            self.dashboard_page.set_github_remote("")

        # Push button visibility & Git status card
        self.dashboard_page.push_btn.setVisible(has_remote)
        if has_remote:
            commit_res = self.api.get_last_commit_info()
            if commit_res.ok and commit_res.data:
                info = commit_res.data
                pushed_text = "Synced" if info.get("pushed") else "Unpushed"
                self.dashboard_page.git_card.set_value(
                    f"{info.get('hash', '')} — {pushed_text}"
                )
                self.dashboard_page.git_card.setToolTip(
                    f"{info.get('message', '')}\nAuthor: {info.get('author', '')}\nDate: {info.get('date', '')}"
                )
            else:
                self.dashboard_page.git_card.set_value("—")
        else:
            self.dashboard_page.git_card.set_value("No remote")

        # Git Branches & Interrupted Tasks (v3.6)
        if self._current_project_name:
            branches_res = self.api.get_all_branches()
            active_res = self.api.get_active_branch()
            if branches_res.ok and active_res.ok:
                self.dashboard_page.active_branches_panel.set_branches(
                    branches_res.data or [], active_res.data or ""
                )
            else:
                self.dashboard_page.active_branches_panel.set_branches([], "")

            interrupted_res = self.api.detect_interrupted_tasks()
            if interrupted_res.ok:
                self.dashboard_page.recovery_panel.set_interrupted_tasks(interrupted_res.data or [])
            else:
                self.dashboard_page.recovery_panel.set_interrupted_tasks([])
        else:
            self.dashboard_page.active_branches_panel.set_branches([], "")
            self.dashboard_page.recovery_panel.set_interrupted_tasks([])

        # Safe mode check
        if self.api.is_safe_mode():
            err = self.api.get_last_error()
            if err:
                self.toast.show(f"SAFE MODE: {err.message}", "error", 8000)

        # Update sync time
        self._last_sync_time = time.time()

        # Refresh projects sidebar to keep GCS scores/badges up-to-date in real-time
        self._refresh_projects()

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

    def _show_advance_message_box(self, is_initialization=False):
        status_res = self.api.get_checkpoint()
        if status_res.ok and status_res.data:
            step = status_res.data.workflow_step
            task_id = status_res.data.current_context_id
            
            from PySide6.QtWidgets import QMessageBox
            msg = QMessageBox(self)
            
            if is_initialization:
                msg.setWindowTitle("Initialisation Terminée")
                msg.setIcon(QMessageBox.Information)
                desc = "<b>Félicitations ! L'étape d'initialisation de la gouvernance est terminée avec succès.</b>\n\n"
                desc += "• L'Orchestrateur a généré et configuré les règles et compétences pour vos profils actifs.\n"
                desc += f"• Nouvelle Étape chargée : <b>{step}</b> (Planification des Tâches)\n"
            else:
                msg.setWindowTitle("Changement d'étape")
                msg.setIcon(QMessageBox.Information)
                desc = "Le workflow a progressé vers l'étape suivante :\n\n"
                desc += f"• Nouvelle Étape : <b>{step}</b>\n"
                if task_id:
                    desc += f"• Tâche active : <b>{task_id}</b>\n"
                
            msg.setText(desc)
            msg.setStandardButtons(QMessageBox.Ok)
            
            # Premium dark style matching the CSS design system colors
            msg.setStyleSheet("""
                QMessageBox {
                    background-color: #1e1e2e;
                    color: #cdd6f4;
                    font-family: 'Inter', sans-serif;
                }
                QLabel {
                    color: #cdd6f4;
                    font-size: 13px;
                }
                QPushButton {
                    background-color: #313244;
                    color: #ffffff;
                    border: 1px solid #45475a;
                    border-radius: 6px;
                    padding: 6px 18px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #585b70;
                    border-color: #cba6f7;
                }
            """)
            msg.exec()

    def _on_advance(self):
        result = self.api.advance_workflow()
        if result.ok:
            self.toast.show("Workflow advanced", "success")
            self._refresh_dashboard()
            self._show_advance_message_box()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_resume_task(self, task_id: str):
        result = self.api.resume_task(task_id)
        if result.ok and result.data:
            self.toast.show(f"Resumed task {task_id}.", "success")
            self._refresh_dashboard()
        else:
            err = result.error.message if result.error else "Unknown error"
            self.toast.show(f"Failed to resume task: {err}", "error")

    def _on_response_submitted(self, text: str):
        old_step = None
        status_res = self.api.get_checkpoint()
        if status_res.ok and status_res.data:
            old_step = status_res.data.workflow_step

        # 1. Show a loading spinner / progress dialog to keep user informed during background processing
        from PySide6.QtWidgets import QProgressDialog
        from PySide6.QtCore import Qt, QCoreApplication
        
        progress = QProgressDialog("Génération de la gouvernance et mise à jour...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModal)
        progress.setWindowTitle("AI Orchestrator")
        progress.setCancelButton(None)  # Hide cancel button
        progress.setMinimumDuration(0)
        
        # Premium dark style for the progress dialog (spinner)
        progress.setStyleSheet("""
            QProgressDialog {
                background-color: #1e1e2e;
                color: #cdd6f4;
                font-family: 'Inter', sans-serif;
                border: 1px solid #45475a;
                border-radius: 8px;
            }
            QLabel {
                color: #cdd6f4;
                font-size: 13px;
                margin: 15px;
            }
            QProgressBar {
                background-color: #313244;
                border: none;
                height: 4px;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #cba6f7;
                border-radius: 2px;
            }
        """)
        progress.show()
        
        # Force Qt to process events and render the dialog/spinner
        QCoreApplication.processEvents()

        result = self.api.submit_response(text)
        
        # Process events to keep UI responsive
        QCoreApplication.processEvents()
        
        if result.ok:
            self.toast.show("Response submitted", "success")
            self.dashboard_page.response_panel.clear_feedback()
            self._refresh_dashboard()
            
            # Close spinner
            progress.close()
            
            # Check if step has advanced
            new_status_res = self.api.get_checkpoint()
            if new_status_res.ok and new_status_res.data:
                new_step = new_status_res.data.workflow_step
                if old_step and new_step != old_step:
                    is_init = old_step in ("PROMPT-000", "")
                    self._show_advance_message_box(is_initialization=is_init)
        else:
            progress.close()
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
                        
                        # Add glob search for custom layouts (e.g. PHASE-01_TASK-01-01_review.md)
                        review_dirs = [
                            gov_dir / "reports" / "reviews",
                            gov_dir / "reviews",
                        ]
                        for d in review_dirs:
                            if d.exists() and d.is_dir():
                                for p in d.glob(f"*{task_id}*.md"):
                                    review_candidates.append(p)
                                for p in d.glob(f"*{task_id.replace('-', '_')}*.md"):
                                    review_candidates.append(p)
                                if status_res.data.phase:
                                    for p in d.glob(f"{status_res.data.phase}_*.md"):
                                        review_candidates.append(p)
                        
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
            
            # Initialize watching initial mtimes for progress check
            self._watching_initial_mtimes = {}
            if os.path.exists(file_path) and os.path.isdir(file_path):
                expected_files = self._get_expected_files_list()
                from pathlib import Path
                gov_dir = Path(file_path)
                for rel in expected_files:
                    path = gov_dir / rel
                    if rel == "project-metadata.yaml":
                        path = gov_dir.parent / rel
                    if path.exists():
                        try:
                            self._watching_initial_mtimes[rel] = os.path.getmtime(path)
                        except OSError:
                            pass

            # Initialize progress bar & installer values immediately
            if os.path.exists(file_path) and os.path.isdir(file_path):
                try:
                    res = self.api.validate_and_get_governance_tree()
                    if res.ok and res.data:
                        data = res.data
                        tree_markdown = data["tree_markdown"]
                        
                        # Get real installer progress
                        existing, total, missing = self._get_installer_real_progress(data)
                        
                        self.dashboard_page.response_panel._last_tree_markdown = tree_markdown
                        self.dashboard_page.response_panel.set_progress(existing, total)
                        
                        self.dashboard_page.response_panel.set_installer_data(existing, total, missing)
                        self.dashboard_page.response_panel._text.setPlainText(tree_markdown)
                except Exception:
                    pass
            else:
                self.dashboard_page.response_panel.set_progress(0, 1)

            if is_outdated:
                self.toast.show("Prompt copié & Attente d'une mise à jour du fichier...", "info", 4000)
            else:
                self.toast.show("Prompt copié & Surveillance démarrée !", "success", 3000)
        else:
            self.toast.show("Prompt copié (Fichier attendu non déterminé)", "info", 3000)

    def _get_expected_files_list(self) -> list:
        if not self._watching_file_path:
            return []
            
        from pathlib import Path
        gov_dir = Path(self._watching_file_path)
        project_path = gov_dir.parent
        
        # Determine active profiles
        from orchestrator.core.governance_compatibility_manager import GovernanceCompatibilityManager
        active_profiles = GovernanceCompatibilityManager._detect_active_profiles(project_path)
        
        expected_files = [
            "project-metadata.yaml",
            "status.md",
            "project-context.md",
            "decisions.md",
            "phases.md",
            "architecture.md",
            "skills/skills.md",
            "rules/rules.md",
            "team.md",
            "assignments.md"
        ]
        
        for role in ("architect", "backend", "frontend", "mobile", "devops", "qa"):
            if role in active_profiles:
                expected_files.append(f"skills/skills.{role}.md")
                expected_files.append(f"rules/rules.{role}.md")
        expected_files.append("skills/skills.local.md")
        expected_files.append("rules/rules.local.md")
        
        return expected_files

    def _get_installer_real_progress(self, data):
        """Helper to calculate real progress based on modification times since watcher start."""
        if not self._watching_file_path:
            return data.get("existing_count", 0), data.get("total_count", 1), data.get("missing", [])
            
        from pathlib import Path
        gov_dir = Path(self._watching_file_path)
        project_path = gov_dir.parent
        
        # Determine active profiles
        from orchestrator.core.governance_compatibility_manager import GovernanceCompatibilityManager
        active_profiles = GovernanceCompatibilityManager._detect_active_profiles(project_path)
        
        # Build the sub-files list for rules/ and skills/
        expected_skills_files = ["skills/skills.md", "skills/skills.local.md"]
        for role in ("architect", "backend", "frontend", "mobile", "devops", "qa"):
            if role in active_profiles:
                expected_skills_files.append(f"skills/skills.{role}.md")
                
        expected_rules_files = ["rules/rules.md", "rules/rules.local.md"]
        for role in ("architect", "backend", "frontend", "mobile", "devops", "qa"):
            if role in active_profiles:
                expected_rules_files.append(f"rules/rules.{role}.md")
                
        main_keys = [
            "project-metadata.yaml",
            "status.md",
            "project-context.md",
            "decisions.md",
            "phases.md",
            "architecture.md",
            "skills/",
            "rules/",
            "team.md",
            "assignments.md"
        ]
        
        missing = []
        existing_count = 0
        
        for key in main_keys:
            if key == "project-metadata.yaml":
                path = gov_dir.parent / key
                if not path.exists():
                    missing.append(key)
                else:
                    existing_count += 1
            elif key == "skills/":
                # Check all sub-files in the skills/ directory
                all_skills_ok = True
                for sub in expected_skills_files:
                    path = gov_dir / sub
                    if not path.exists():
                        all_skills_ok = False
                        break
                    # If it's the main skills.md, also check if it's modified by the model
                    if sub == "skills/skills.md" and sub in getattr(self, "_watching_initial_mtimes", {}):
                        init_time = self._watching_initial_mtimes[sub]
                        try:
                            if os.path.getmtime(path) <= init_time + 0.5:
                                all_skills_ok = False
                                break
                        except OSError:
                            all_skills_ok = False
                            break
                if all_skills_ok:
                    existing_count += 1
                else:
                    missing.append(key)
            elif key == "rules/":
                # Check all sub-files in the rules/ directory
                all_rules_ok = True
                for sub in expected_rules_files:
                    path = gov_dir / sub
                    if not path.exists():
                        all_rules_ok = False
                        break
                    # If it's the main rules.md, also check if it's modified by the model
                    if sub == "rules/rules.md" and sub in getattr(self, "_watching_initial_mtimes", {}):
                        init_time = self._watching_initial_mtimes[sub]
                        try:
                            if os.path.getmtime(path) <= init_time + 0.5:
                                all_rules_ok = False
                                break
                        except OSError:
                            all_rules_ok = False
                            break
                if all_rules_ok:
                    existing_count += 1
                else:
                    missing.append(key)
            else:
                # Standard file
                path = gov_dir / key
                if not path.exists():
                    missing.append(key)
                else:
                    if key in getattr(self, "_watching_initial_mtimes", {}):
                        init_time = self._watching_initial_mtimes[key]
                        try:
                            curr_time = os.path.getmtime(path)
                            if curr_time > init_time + 0.5:
                                existing_count += 1
                            else:
                                missing.append(key)
                        except OSError:
                            missing.append(key)
                    else:
                        existing_count += 1
                        
        total_count = len(main_keys)
        return existing_count, total_count, missing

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
                        
                        # Get real installer progress (mtime-based)
                        existing, total, missing = self._get_installer_real_progress(data)
                        all_exist = len(missing) == 0
                        
                        # Store last tree markdown in panel so submit action can access it
                        self.dashboard_page.response_panel._last_tree_markdown = tree_markdown
                        
                        # Update progress bar
                        self.dashboard_page.response_panel.set_progress(existing, total)
                        
                        # Update installer data if applicable
                        self.dashboard_page.response_panel.set_installer_data(existing, total, missing)
                        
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
                        # Update progress bar
                        self.dashboard_page.response_panel.set_progress(1, 1)
                        
                        # Update response panel input
                        self.dashboard_page.response_panel._text.setPlainText(content)
                        
                        # Stop timer & clear UI watching state
                        self._watch_timer.stop()
                        self.dashboard_page.response_panel.set_watching_state(False)
                        self.toast.show("Rapport chargé automatiquement !", "success")
                except Exception as e:
                    # Let it retry next tick if read failed (e.g. file is locked during write)
                    pass

    def _on_governance_bell_clicked(self):
        """v3.5.5 — Open governance health detail popup from sidebar bell."""
        self._open_governance_dialog(self._current_project_name)

    def _open_governance_dialog(self, project_name: str):
        """Open governance health detail popup for the given project."""
        if not project_name:
            self.toast.show("No active project", "error")
            return

        gov_res = self.api.check_governance_compatibility(project_name)
        if not gov_res.ok or not gov_res.data:
            err = gov_res.error
            msg = f"[{err.code}] {err.message}" if err else "Governance check failed"
            self.toast.show(msg, "error")
            return

        report = gov_res.data
        dlg = GovernanceHealthDialog(parent=self)
        dlg.set_data(
            report.gcs,
            report.migration_needed,
            report.schema_version_current,
            report.schema_version_target,
            list(report.missing_files) if report.missing_files else [],
        )
        dlg.migrate_requested.connect(self._on_governance_migrate_clicked)
        dlg.commit_requested.connect(self._on_governance_commit_clicked)
        dlg.refresh_requested.connect(self._on_governance_refresh_clicked)
        dlg.exec()

    def _on_governance_refresh_clicked(self):
        """v3.5.3 — Refresh governance score and re-render card."""
        self._fallback_warned = False
        self._refresh_dashboard()
        self.toast.show("Governance score refreshed", "info", 2000)

    def _on_governance_migrate_clicked(self):
        """v3.5.5 — Generate the contextualized PROMPT-007 for the user to feed to an LLM."""
        if not self._current_project_name:
            self.toast.show("No active project", "error")
            return

        # Propose migration to get rules_tag
        prop_res = self.api.propose_migration(self._current_project_name)
        if not prop_res.ok or not prop_res.data:
            self.toast.show("Migration proposal failed", "error")
            return

        rules_tag = prop_res.data.get("rules_tag", "")
        if not rules_tag:
            self.toast.show("No migration rules applicable", "error")
            return

        # Execute migration in dry-run mode to generate the prompt context
        exec_res = self.api.execute_migration(self._current_project_name, rules_tag, dry_run=True)
        if not exec_res.ok:
            err = exec_res.error
            if err:
                self.toast.show(f"Migration dry-run failed: [{err.code}] {err.message}", "error")
            return

        prompt_text = exec_res.data if isinstance(exec_res.data, str) else str(exec_res.data)
        if not prompt_text:
            self.toast.show("Generated prompt is empty", "error")
            return

        # Copy prompt to clipboard so the user can paste it to an LLM
        clipboard = QApplication.clipboard()
        clipboard.setText(prompt_text)

        self.toast.show("PROMPT-007 copied to clipboard. Paste it to your LLM, then click 'Valider & Commit'.", "info", 5000)

    def _on_governance_commit_clicked(self):
        """v3.5.5 — Commit migration after the user has pasted generated files into .ai-governance/."""
        if not self._current_project_name:
            self.toast.show("No active project", "error")
            return

        # Propose migration to get rules_tag
        prop_res = self.api.propose_migration(self._current_project_name)
        if not prop_res.ok or not prop_res.data:
            self.toast.show("Migration proposal failed", "error")
            return

        rules_tag = prop_res.data.get("rules_tag", "")
        if not rules_tag:
            self.toast.show("No migration rules applicable", "error")
            return

        commit_res = self.api.commit_migration(self._current_project_name, rules_tag)
        if commit_res.ok and commit_res.data:
            self.toast.show("Migration committed successfully", "success")
        else:
            err = commit_res.error
            if err:
                self.toast.show(f"Migration commit failed: [{err.code}] {err.message}", "error")

        self._refresh_dashboard()
        self._refresh_projects()

    def _on_manual_refresh(self):
        self._fallback_warned = False
        self._refresh_dashboard()
        self.toast.show("Refreshed", "info", 2000)

    def _show_diagnostics_page(self):
        """Toggle between dashboard and diagnostics."""
        if self.content_stack.currentIndex() == 2:
            # Return to previous page
            prev = getattr(self, "_prev_content_index", 1)
            self.content_stack.setCurrentIndex(prev)
            self.diagnostics_btn.setText("⚙  Diagnostics")
            if prev == 1:
                self.title_bar.title_label.setText("AI Orchestrator")
            else:
                self.title_bar.title_label.setText("Select a project")
                self.title_bar.set_project_name("")
        else:
            self._prev_content_index = self.content_stack.currentIndex()
            self.diagnostics_btn.setText("📊  Dashboard")
            self.title_bar.title_label.setText("Environment Diagnostics")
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
        from PySide6.QtWidgets import QDialog, QLineEdit, QFileDialog

        dlg = QDialog(self)
        dlg.setWindowTitle("Create New Project")
        dlg.setMinimumWidth(480)
        dlg.setStyleSheet(f"""
            QDialog {{
                background-color: {c.BG_PRIMARY};
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
            }}
            QLineEdit {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 8px 12px;
                font-size: 13px;
                min-height: 20px;
            }}
            QLineEdit:focus {{
                border: 1px solid {c.ACCENT};
            }}
            QPushButton#primary {{
                background-color: {c.ACCENT};
                color: #FFFFFF;
                border: none;
                border-radius: {s.RADIUS_MD}px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#primary:hover {{
                background-color: {c.ACCENT_HOVER};
            }}
            QPushButton#secondary {{
                background-color: transparent;
                color: {c.TEXT_SECONDARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#secondary:hover {{
                background-color: {c.SURFACE_HOVER};
                color: {c.TEXT_PRIMARY};
            }}
        """)

        root = QVBoxLayout(dlg)
        root.setContentsMargins(28, 28, 28, 28)
        root.setSpacing(20)

        # ── Header ──
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(16)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(Icons.folder(24, c.ACCENT).pixmap(24, 24))
        icon_lbl.setFixedSize(32, 32)
        icon_lbl.setStyleSheet(f"""
            QLabel {{
                background-color: {c.ACCENT_SUBTLE};
                border-radius: 8px;
                padding: 4px;
            }}
        """)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(4)
        title = QLabel("Create New Project")
        title.setFont(Fonts.heading(20))
        title.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 700; font-size: 20px;")
        text_col.addWidget(title)
        sub = QLabel("Set up a new project by giving it a name, description, and an initial PRD.")
        sub.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")
        text_col.addWidget(sub)
        header_layout.addLayout(text_col)
        header_layout.addStretch()
        root.addWidget(header)

        # ── Divider ──
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background-color: {c.BORDER_SUBTLE};")
        root.addWidget(divider)

        # ── Form Card ──
        form_card = QFrame()
        form_card.setStyleSheet(f"""
            QFrame {{
                background-color: {c.BG_TERTIARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: {s.RADIUS_MD}px;
            }}
        """)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(16)

        def _form_row(label_text: str, widget):
            row = QVBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
            row.addWidget(lbl)
            row.addWidget(widget)
            return row

        name_input = QLineEdit()
        name_input.setPlaceholderText("my-awesome-project")
        form_layout.addLayout(_form_row("PROJECT NAME", name_input))

        desc_input = QLineEdit()
        desc_input.setPlaceholderText("Short description of what this project does...")
        form_layout.addLayout(_form_row("DESCRIPTION", desc_input))

        prd_path = [""]
        prd_path_label = QLabel("No file selected")
        prd_path_label.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 12px;")

        def pick_prd():
            path, _ = QFileDialog.getOpenFileName(
                dlg, "Select Initial PRD", "", "Markdown Files (*.md);;All Files (*)"
            )
            if path:
                prd_path[0] = path
                prd_path_label.setText(os.path.basename(path))
                prd_path_label.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-size: 12px;")

        prd_btn = QPushButton("Browse")
        prd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        prd_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {c.SURFACE_HOVER};
            }}
        """)
        prd_btn.clicked.connect(pick_prd)

        prd_row = QHBoxLayout()
        prd_row.setSpacing(10)
        prd_row.addWidget(prd_btn)
        prd_row.addWidget(prd_path_label, 1)
        prd_row.addStretch()

        prd_container = QWidget()
        prd_container.setLayout(prd_row)
        form_layout.addLayout(_form_row("INITIAL PRD", prd_container))

        root.addWidget(form_card)
        root.addStretch()

        # ── Buttons ──
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondary")
        cancel_btn.clicked.connect(dlg.reject)
        btn_row.addWidget(cancel_btn)

        create_btn = QPushButton("Create Project")
        create_btn.setObjectName("primary")
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(create_btn)
        root.addLayout(btn_row)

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
            self._last_sync_time = mtime
            self._fallback_warned = True
            self.toast.show("File sync may have missed changes. Click Refresh to sync.", "warning")
            # Auto-refresh dashboard to keep prompt / status up-to-date
            self._refresh_dashboard()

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
        checklist = {
            "feedback": feedback,
            "reasons": [line.strip() for line in feedback.splitlines() if line.strip()],
            "severity": "HIGH",
            "reviewer": "CTO",
        }
        result = self.api.reject_task(checklist)
        if result.ok:
            self.toast.show("Task rejected. Structured correction checklist saved.", "success")
            self._refresh_dashboard()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_timeline_task_clicked(self, task_id: str):
        """Open detail popup for PENDING/IN_PROGRESS tasks, audit popup for COMPLETED tasks."""
        # Determine task status from current timeline data
        timeline_res = self.api.get_workflow_timeline()
        task_status = "PENDING"
        if timeline_res.ok and timeline_res.data:
            for item in timeline_res.data:
                if item.id == task_id:
                    task_status = item.status
                    break

        if task_status == "COMPLETED":
            audit_res = self.api.get_task_audit(task_id)
            if audit_res.ok and audit_res.data:
                from ..components.timeline_audit_popup import TimelineAuditPopup
                popup = TimelineAuditPopup(audit_res.data, parent=self)
                popup.exec()
            else:
                err = audit_res.error
                if err:
                    self.toast.show(f"[{err.code}] {err.message}", "error")
        else:
            details_res = self.api.get_task_details(task_id)
            if details_res.ok and details_res.data:
                from ..components.timeline_detail_popup import TimelineDetailPopup
                popup = TimelineDetailPopup(details_res.data, parent=self)
                popup.exec()
            else:
                err = details_res.error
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
        priority_combo.setMinimumWidth(140)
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

    def _on_push_changes(self):
        result = self.api.push_changes()
        if result.ok:
            self.toast.show("Changes pushed to remote", "success")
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

    # ── v3.3 Keyboard Shortcuts ──

    def _setup_shortcuts(self):
        """Register global keyboard shortcuts via QShortcut."""
        shortcuts_res = self.api.get_shortcuts()
        sc = shortcuts_res.data if shortcuts_res.ok else {}

        def bind(action, callback):
            seq = sc.get(action, "")
            if seq:
                shortcut = QShortcut(seq, self)
                shortcut.activated.connect(callback)

        bind("undo", self._on_undo)
        bind("redo", self._on_redo)
        bind("advance", self._on_advance)
        bind("refresh", self._on_manual_refresh)
        bind("submit", lambda: self.dashboard_page.response_panel.submit_clicked.emit())
        bind("toggle_theme", self._on_toggle_theme)

    def _on_undo(self):
        result = self.api.trigger_undo()
        if result.ok and result.data:
            self.toast.show("Undo successful", "success")
            self._refresh_dashboard()
        elif result.ok:
            self.toast.show("Nothing to undo", "info")
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_redo(self):
        result = self.api.trigger_redo()
        if result.ok and result.data:
            self.toast.show("Redo successful", "success")
            self._refresh_dashboard()
        elif result.ok:
            self.toast.show("Nothing to redo", "info")
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    # ── v3.3 Theme ──

    def _on_toggle_theme(self):
        """Toggle between light and dark mode."""
        from orchestrator.core.theme_manager import DARK_TO_LIGHT_MAP, LIGHT_TO_DARK_MAP

        theme_res = self.api.get_theme()
        current_mode = "dark"
        palette = None
        if theme_res.ok and theme_res.data:
            current_mode = theme_res.data.get("mode", "dark")
            palette = theme_res.data.get("palette")
        new_mode = "light" if current_mode == "dark" else "dark"
        result = self.api.set_theme(new_mode)
        if result.ok:
            self.toast.show(f"Theme switched to {new_mode}", "success")
            # Fetch updated palette after switch
            updated_res = self.api.get_theme()
            updated_palette = None
            if updated_res.ok and updated_res.data:
                updated_palette = updated_res.data.get("palette")

            # Patch colors.py module so NEW widgets get correct colors
            if updated_palette:
                import ui.design.colors as _colors_module
                for key, value in updated_palette.items():
                    if hasattr(_colors_module, key):
                        setattr(_colors_module, key, value)

            # Update inline stylesheets of EXISTING widgets
            color_map = DARK_TO_LIGHT_MAP if new_mode == "light" else LIGHT_TO_DARK_MAP
            self._apply_color_map_to_widgets(self, color_map)

            # Re-apply global stylesheet
            QApplication.instance().setStyleSheet(generate_stylesheet(updated_palette))
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    def _on_delete_project(self):
        """Delete the current project after confirmation."""
        if not self._current_project_name:
            self.toast.show("No active project to delete", "error")
            return
        from PySide6.QtWidgets import QMessageBox
        reply = QMessageBox.question(
            self,
            "Delete Project",
            f"Are you sure you want to delete the project '{self._current_project_name}'?\n\n"
            "This will permanently remove the project folder from the filesystem.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        result = self.api.delete_project(self._current_project_name)
        if result.ok:
            self.toast.show(f"Project '{self._current_project_name}' deleted", "success")
            self._current_project_name = ""
            self.title_bar.set_project_name("")
            self.content_stack.setCurrentIndex(0)
            self._refresh_projects()
        else:
            err = result.error
            if err:
                self.toast.show(f"[{err.code}] {err.message}", "error")

    # ── v3.4.5 Runtime Feedback ──

    def _on_report_runtime_bug(self):
        """Open the Runtime Feedback dialog."""
        from .runtime_feedback_dialog import RuntimeFeedbackDialog
        dlg = RuntimeFeedbackDialog(self.api, self)
        dlg.feedback_submitted.connect(self._on_feedback_submitted)
        dlg.exec()

    def _on_feedback_submitted(self, feedback_id: str):
        """Handle feedback submission — refresh timeline if visible."""
        self.toast.show(f"Runtime feedback {feedback_id} submitted", "success")
        # Refresh timeline to show new AHWI if in timeline view
        if hasattr(self, "timeline_widget") and self.timeline_widget.isVisible():
            self._refresh_timeline()

    def _apply_color_map_to_widgets(self, widget, color_map: dict):
        """Recursively replace colors in inline stylesheets of all widgets."""
        from PySide6.QtWidgets import QWidget
        ss = widget.styleSheet()
        if ss:
            new_ss = ss
            for old_color, new_color in color_map.items():
                new_ss = new_ss.replace(old_color, new_color)
            if new_ss != ss:
                widget.setStyleSheet(new_ss)
        for child in widget.children():
            if isinstance(child, QWidget):
                self._apply_color_map_to_widgets(child, color_map)

    # ── v3.3 Layout Persistence ──

    def _save_current_layout(self):
        """Save splitter sizes and window geometry for current project."""
        if not self._current_project_name:
            return
        config = {
            "splitter_sizes": self.dashboard_page.main_splitter.sizes(),
            "sidebar_visible": self.sidebar.isVisible(),
            "sidebar_width": self.sidebar.width(),
            "window_geometry": {
                "x": self.x(),
                "y": self.y(),
                "width": self.width(),
                "height": self.height(),
                "maximized": self.isMaximized(),
            },
        }
        self.api.save_layout(config)

    def _restore_project_layout(self):
        """Restore layout for the newly selected project."""
        result = self.api.restore_layout()
        if result.ok and result.data:
            layout = result.data
            splitter_sizes = layout.get("splitter_sizes")
            if splitter_sizes and len(splitter_sizes) == 2:
                self.dashboard_page.main_splitter.setSizes(splitter_sizes)
            sidebar_visible = layout.get("sidebar_visible", True)
            self.sidebar.setVisible(sidebar_visible)
            # Always use current design token; ignore saved width to allow sidebar resizing via code
            self.sidebar.setFixedWidth(s.SIDEBAR_WIDTH)
            geom = layout.get("window_geometry", {})
            if geom and not geom.get("maximized"):
                self.setGeometry(
                    geom.get("x", self.x()),
                    geom.get("y", self.y()),
                    geom.get("width", self.width()),
                    geom.get("height", self.height()),
                )
            elif geom.get("maximized"):
                self.showMaximized()

    def closeEvent(self, event):
        """Save layout before closing."""
        self._save_current_layout()
        super().closeEvent(event)

