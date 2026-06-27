"""GitHub Integration dialog for Orchestrator Desktop — v3.3.5 redesign.

Modernised with the design-system (no inline QSS massif), custom animated tab bar,
section cards, eye-toggle on the PAT field, and a 4th "Adopt Local Project" tab.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QWidget,
    QFormLayout, QComboBox, QCheckBox, QMessageBox, QStackedWidget,
    QFrame, QListWidget, QFileDialog,
    QGraphicsOpacityEffect, QPushButton, QLineEdit, QLayout,
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, QSize
from PySide6.QtGui import QIcon

from ..design import colors as c
from ..design import spacing as s
from ..design.typography import Fonts
from ..design.icon_registry import IconRegistry
from ..components.input import Input
from ..components.button import Button


# ── helpers ──────────────────────────────────────────────────────────

class _TabButton(QPushButton):
    """Custom tab button with an animated bottom accent indicator."""

    def __init__(self, text: str, icon: QIcon | None = None, parent=None):
        super().__init__(text, parent)
        self._active = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)
        if icon:
            self.setIcon(icon)
            self.setIconSize(QSize(16, 16))
        self._refresh_style()

    def set_active(self, active: bool):
        self._active = active
        self.setChecked(active)
        self._refresh_style()

    def _refresh_style(self):
        color = c.TEXT_PRIMARY if self._active else c.TEXT_SECONDARY
        weight = "600" if self._active else "500"
        border_bottom = f"2px solid {c.ACCENT}" if self._active else "2px solid transparent"
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {color};
                border: none;
                border-bottom: {border_bottom};
                border-radius: 0px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: {weight};
                text-align: center;
            }}
            QPushButton:hover {{
                color: {c.TEXT_PRIMARY};
            }}
            QPushButton:pressed {{
                background-color: rgba(255,255,255,0.03);
            }}
        """)


class _Card(QWidget):
    """Visual card container (section card)."""

    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._inner = QVBoxLayout()
        self._inner.setContentsMargins(s.LG, s.LG, s.LG, s.LG)
        self._inner.setSpacing(s.MD)

        if title:
            title_lbl = QLabel(title)
            title_lbl.setFont(Fonts.heading(size=14))
            title_lbl.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 600;")
            self._inner.addWidget(title_lbl)

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {c.BG_SECONDARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: {s.RADIUS_MD}px;
            }}
        """)
        outer.addLayout(self._inner)

    def layout(self) -> QLayout:  # type: ignore[override]
        return self._inner


class _Separator(QFrame):
    """Horizontal rule using a real QFrame."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFrameShadow(QFrame.Shadow.Plain)
        self.setStyleSheet(f"background-color: {c.BORDER_SUBTLE};")
        self.setFixedHeight(1)


class _StatusBadge(QWidget):
    """Small coloured badge (dot + text)."""

    def __init__(self, text: str, dot_color: str, bg_color: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {bg_color}; border-radius: {s.RADIUS_SM}px;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, 8, 2)
        lay.setSpacing(4)

        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background-color: {dot_color}; border-radius: 4px;")
        lay.addWidget(dot)

        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {dot_color}; font-size: 12px; font-weight: 500;")
        lay.addWidget(lbl)
        lay.addStretch()


# ── main dialog ─────────────────────────────────────────────────────

class GitHubIntegrationDialog(QDialog):
    """Premium GitHub Integration Manager — redesigned v3.3.5."""

    project_changed = Signal(str)

    def __init__(self, api_facade, parent=None):
        super().__init__(parent)
        self.api = api_facade
        self._current_tab = 0
        self._tab_buttons: list[_TabButton] = []
        self._animations_enabled = True
        self._fade_anim: QPropertyAnimation | None = None
        self._first_tab_set = True
        self._setup_window()
        self._build_ui()
        self._load_current_state()

    # ── window chrome ──

    def _setup_window(self):
        self.setWindowTitle("GitHub Integration Manager")
        self.setMinimumSize(620, 520)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c.BG_PRIMARY};
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
            }}
            QComboBox {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 2px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 6px 10px;
                font-size: 13px;
                max-height: 24px;
            }}
            QComboBox:focus {{
                border: 2px solid {c.ACCENT};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 24px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {c.BG_SECONDARY};
                color: {c.TEXT_PRIMARY};
                selection-background-color: {c.ACCENT};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 4px;
            }}
            QCheckBox {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: {s.RADIUS_SM}px;
                border: 2px solid {c.BORDER_DEFAULT};
                background-color: {c.BG_QUATERNARY};
            }}
            QCheckBox::indicator:checked {{
                background-color: {c.ACCENT};
                border-color: {c.ACCENT};
            }}
            QListWidget {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_MD}px;
                padding: 6px;
                font-size: 12px;
            }}
            QListWidget::item {{
                padding: 4px 8px;
                border-radius: {s.RADIUS_SM}px;
            }}
            QListWidget::item:selected {{
                background-color: {c.ACCENT_SUBTLE};
                color: {c.ACCENT};
            }}
        """)
        try:
            anim_res = self.api.get_animation_enabled()
            self._animations_enabled = anim_res.ok and bool(anim_res.data)
        except Exception:
            self._animations_enabled = True

    # ── top-level build ──

    def _build_ui(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(s.XL, s.XL, s.XL, s.XL)
        main.setSpacing(s.LG)

        main.addWidget(self._build_header())
        main.addWidget(self._build_tab_bar())

        self._content_stack = QStackedWidget()
        self._content_stack.setStyleSheet(f"""
            QStackedWidget {{
                background-color: {c.BG_SECONDARY};
                border: 1px solid {c.BORDER_SUBTLE};
                border-radius: {s.RADIUS_LG}px;
            }}
        """)
        main.addWidget(self._content_stack, 1)
        main.addWidget(self._build_footer())

        self._build_auth_page()
        self._build_repo_page()
        self._build_clone_page()
        self._build_adopt_page()

        self._set_tab(0)

    def _build_header(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        title = QLabel("GitHub Integration")
        title.setFont(Fonts.heading())
        title.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: 600; font-size: 18px;")
        lay.addWidget(title)
        sub = QLabel("Manage your GitHub connection, repositories, and local project adoption.")
        sub.setStyleSheet(f"color: {c.TEXT_SECONDARY}; font-size: 13px;")
        lay.addWidget(sub)
        return w

    def _build_tab_bar(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        lay.setAlignment(Qt.AlignmentFlag.AlignLeft)
        tabs = [
            ("Authentication", IconRegistry.get("settings", size=14)),
            ("Link / Create", IconRegistry.get("link", size=14)),
            ("Clone", IconRegistry.get("download", size=14)),
            ("Adopt Local", IconRegistry.get("folder", size=14)),
        ]
        for idx, (text, icon) in enumerate(tabs):
            btn = _TabButton(text, icon)
            btn.clicked.connect(lambda checked=False, i=idx: self._set_tab(i))
            self._tab_buttons.append(btn)
            lay.addWidget(btn)
        lay.addStretch()
        return w

    def _build_footer(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addStretch()
        close_btn = Button("Close", variant="secondary")
        close_btn.clicked.connect(self.reject)
        lay.addWidget(close_btn)
        return w

    def _set_tab(self, index: int):
        if index == self._current_tab and not self._first_tab_set:
            return
        self._current_tab = index
        for i, btn in enumerate(self._tab_buttons):
            btn.set_active(i == index)
        self._content_stack.setCurrentIndex(index)
        if self._animations_enabled and not self._first_tab_set:
            self._animate_fade_in()
        self._first_tab_set = False

    def _animate_fade_in(self):
        widget = self._content_stack.currentWidget()
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        self._fade_anim = QPropertyAnimation(effect, b"opacity")
        self._fade_anim.setDuration(150)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._fade_anim.finished.connect(lambda: widget.setGraphicsEffect(None))
        self._fade_anim.start()

    @staticmethod
    def _form_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY}; font-size: 12px; font-weight: 500;")
        return lbl

    # ── 1. Authentication ──

    def _build_auth_page(self):
        page = QWidget()
        page.setStyleSheet(f"background-color: {c.BG_SECONDARY};")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(s.XL, s.XL, s.XL, s.XL)
        lay.setSpacing(s.LG)

        status_card = _Card()
        self.auth_status_lbl = QLabel("Checking credentials...")
        self.auth_status_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")
        status_card.layout().addWidget(self.auth_status_lbl)
        lay.addWidget(status_card)

        cred_card = _Card("GitHub Credentials")
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(s.MD)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)

        self.username_input = Input("GitHub Username")
        self.username_input.setAccessibleName("GitHub Username")
        self.username_input.setAccessibleDescription("Enter your GitHub username")
        form.addRow(self._form_label("Username"), self.username_input)

        token_row = QHBoxLayout()
        token_row.setSpacing(4)
        token_row.setContentsMargins(0, 0, 0, 0)
        self.token_input = Input("Personal Access Token (PAT)")
        self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_input.setAccessibleName("GitHub Personal Access Token")
        self.token_input.setAccessibleDescription("Enter your GitHub PAT for authentication")
        token_row.addWidget(self.token_input, 1)

        self.token_eye_btn = Button("", variant="ghost", size="sm")
        self.token_eye_btn.setFixedSize(34, 34)
        self.token_eye_btn.setIcon(IconRegistry.get("eye", size=14))
        self.token_eye_btn.setAccessibleName("Toggle token visibility")
        self.token_eye_btn.clicked.connect(self._on_toggle_token_visibility)
        token_row.addWidget(self.token_eye_btn)
        form.addRow(self._form_label("Token (PAT)"), token_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(s.SM)
        self.save_auth_btn = Button("Verify & Save", variant="primary")
        self.save_auth_btn.clicked.connect(self._on_save_auth)
        self.disconnect_btn = Button("Disconnect", variant="ghost")
        self.disconnect_btn.clicked.connect(self._on_disconnect_auth)
        btn_row.addWidget(self.save_auth_btn)
        btn_row.addWidget(self.disconnect_btn)
        btn_row.addStretch()
        form.addRow("", btn_row)
        cred_card.layout().addLayout(form)
        lay.addWidget(cred_card)
        lay.addStretch()
        self._content_stack.addWidget(page)

    def _on_toggle_token_visibility(self):
        if self.token_input.echoMode() == QLineEdit.EchoMode.Password:
            self.token_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.token_eye_btn.setIcon(IconRegistry.get("eye_slash", size=14))
        else:
            self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.token_eye_btn.setIcon(IconRegistry.get("eye", size=14))

    # ── 2. Link / Create Repository ──

    def _build_repo_page(self):
        page = QWidget()
        page.setStyleSheet(f"background-color: {c.BG_SECONDARY};")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(s.XL, s.XL, s.XL, s.XL)
        lay.setSpacing(s.LG)

        origin_card = _Card("Current Project Remote Origin")
        self.current_url_lbl = QLabel("No active project loaded")
        self.current_url_lbl.setWordWrap(True)
        self.current_url_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")
        origin_card.layout().addWidget(self.current_url_lbl)
        lay.addWidget(origin_card)

        link_card = _Card("Link Existing Repository")
        link_lay = link_card.layout()
        form_link = QFormLayout()
        form_link.setContentsMargins(0, 0, 0, 0)
        form_link.setSpacing(s.MD)
        form_link.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form_link.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)

        sel_row = QHBoxLayout()
        sel_row.setSpacing(s.SM)
        self.repo_combo = QComboBox()
        self.repo_combo.setAccessibleName("Select GitHub repository")
        self.repo_combo.addItem("Click 'Fetch Repositories' to load...")
        sel_row.addWidget(self.repo_combo, 1)
        self.list_repos_btn = Button("Fetch", variant="secondary", size="sm")
        self.list_repos_btn.clicked.connect(self._load_repo_list)
        sel_row.addWidget(self.list_repos_btn)
        form_link.addRow(self._form_label("GitHub Repo"), sel_row)

        custom_row = QHBoxLayout()
        custom_row.setSpacing(s.SM)
        self.custom_url_input = Input("https://github.com/username/repo.git")
        self.custom_url_input.setAccessibleName("Custom repository URL")
        custom_row.addWidget(self.custom_url_input, 1)
        self.link_custom_btn = Button("Link", variant="secondary", size="sm")
        self.link_custom_btn.clicked.connect(self._on_link_custom)
        custom_row.addWidget(self.link_custom_btn)
        form_link.addRow(self._form_label("Custom URL"), custom_row)
        link_lay.addLayout(form_link)
        lay.addWidget(link_card)

        lay.addWidget(_Separator())

        create_card = _Card("Create & Link New Repository")
        create_lay = create_card.layout()
        form_create = QFormLayout()
        form_create.setContentsMargins(0, 0, 0, 0)
        form_create.setSpacing(s.MD)
        form_create.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form_create.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.new_repo_name = Input("repository-name")
        self.new_repo_name.setAccessibleName("New repository name")
        form_create.addRow(self._form_label("Repo Name"), self.new_repo_name)
        self.new_repo_desc = Input("Repository description...")
        self.new_repo_desc.setAccessibleName("New repository description")
        form_create.addRow(self._form_label("Description"), self.new_repo_desc)
        self.new_repo_private = QCheckBox("Private Repository")
        self.new_repo_private.setChecked(True)
        self.new_repo_private.setAccessibleName("Make repository private")
        form_create.addRow("", self.new_repo_private)
        create_btn_row = QHBoxLayout()
        create_btn_row.setSpacing(s.SM)
        self.create_repo_btn = Button("Create & Link Repository", variant="primary")
        self.create_repo_btn.clicked.connect(self._on_create_repo)
        create_btn_row.addWidget(self.create_repo_btn)
        create_btn_row.addStretch()
        form_create.addRow("", create_btn_row)
        create_lay.addLayout(form_create)
        lay.addWidget(create_card)
        lay.addStretch()
        self._content_stack.addWidget(page)
    # ── 3. Clone Repository ──

    def _build_clone_page(self):
        page = QWidget()
        page.setStyleSheet(f"background-color: {c.BG_SECONDARY};")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(s.XL, s.XL, s.XL, s.XL)
        lay.setSpacing(s.LG)

        card = _Card("Clone & Onboard GitHub Repository")
        card_lay = card.layout()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(s.MD)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.clone_combo = QComboBox()
        self.clone_combo.setAccessibleName("Repository to clone")
        self.clone_combo.addItem("Authenticate first to load repositories...")
        self.clone_combo.currentIndexChanged.connect(self._on_clone_selection_changed)
        form.addRow(self._form_label("Repository"), self.clone_combo)
        self.clone_name_input = Input("local-folder-name")
        self.clone_name_input.setAccessibleName("Local folder name for clone")
        form.addRow(self._form_label("Local Folder Name"), self.clone_name_input)
        clone_btn_row = QHBoxLayout()
        clone_btn_row.setSpacing(s.SM)
        self.clone_btn = Button("Clone & Onboard Project", variant="primary")
        self.clone_btn.clicked.connect(self._on_clone_project)
        clone_btn_row.addWidget(self.clone_btn)
        clone_btn_row.addStretch()
        form.addRow("", clone_btn_row)
        card_lay.addLayout(form)
        lay.addWidget(card)
        lay.addStretch()
        self._content_stack.addWidget(page)

    # ── 4. Adopt Local Project ──

    def _build_adopt_page(self):
        page = QWidget()
        page.setStyleSheet(f"background-color: {c.BG_SECONDARY};")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(s.XL, s.XL, s.XL, s.XL)
        lay.setSpacing(s.LG)

        folder_card = _Card("Select Local Folder")
        folder_lay = folder_card.layout()
        form_adopt = QFormLayout()
        form_adopt.setContentsMargins(0, 0, 0, 0)
        form_adopt.setSpacing(s.MD)
        form_adopt.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form_adopt.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)

        path_row = QHBoxLayout()
        path_row.setSpacing(s.SM)
        self.adopt_path_input = Input("Click Browse to select a folder...")
        self.adopt_path_input.setReadOnly(True)
        self.adopt_path_input.setAccessibleName("Selected local folder path")
        path_row.addWidget(self.adopt_path_input, 1)
        browse_btn = Button("Browse...", variant="secondary", size="sm")
        browse_btn.clicked.connect(self._on_browse_folder)
        path_row.addWidget(browse_btn)
        form_adopt.addRow(self._form_label("Folder Path"), path_row)

        self.adopt_name_input = Input("project-name")
        self.adopt_name_input.setAccessibleName("Project name for adoption")
        form_adopt.addRow(self._form_label("Project Name"), self.adopt_name_input)

        hint = QLabel("Only alphanumeric characters and hyphens allowed.")
        hint.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 11px;")
        form_adopt.addRow("", hint)
        folder_lay.addLayout(form_adopt)
        lay.addWidget(folder_card)

        preview_card = _Card("Preview")
        preview_lay = preview_card.layout()
        badges = QHBoxLayout()
        badges.setSpacing(s.SM)
        self.git_badge = _StatusBadge("Git repository detected", c.SUCCESS, c.SUCCESS_SUBTLE)
        self.git_badge.setVisible(False)
        self.gov_badge = _StatusBadge("Governance already present", c.WARNING, c.WARNING_SUBTLE)
        self.gov_badge.setVisible(False)
        badges.addWidget(self.git_badge)
        badges.addWidget(self.gov_badge)
        badges.addStretch()
        preview_lay.addLayout(badges)

        self.preview_list = QListWidget()
        self.preview_list.setMaximumHeight(200)
        self.preview_list.setAccessibleName("Folder preview list")
        preview_lay.addWidget(self.preview_list)
        lay.addWidget(preview_card)

        action_card = _Card()
        action_lay = action_card.layout()
        adopt_btn_row = QHBoxLayout()
        adopt_btn_row.setSpacing(s.SM)
        self.adopt_btn = Button("Adopt & Onboard Project", variant="primary")
        self.adopt_btn.clicked.connect(self._on_adopt_project)
        self.adopt_btn.setEnabled(False)
        adopt_btn_row.addWidget(self.adopt_btn)
        adopt_btn_row.addStretch()
        action_lay.addLayout(adopt_btn_row)
        lay.addWidget(action_card)
        lay.addStretch()
        self._content_stack.addWidget(page)

    def _on_browse_folder(self):
        res = self.api.browse_local_project()
        if res.ok and res.data:
            path = res.data
            self.adopt_path_input.setText(path)
            safe_name = re.sub(r"[^a-zA-Z0-9-]", "-", Path(path).name).strip("-").lower()
            if safe_name:
                self.adopt_name_input.setText(safe_name)
            self._update_folder_preview(path)
            self.adopt_btn.setEnabled(True)
        elif not res.ok and res.error and res.error.code == "CANCELLED":
            pass
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.warning(self, "Browse Failed", f"Could not browse folder: {err}")

    def _update_folder_preview(self, path: str):
        self.preview_list.clear()
        self.git_badge.setVisible(False)
        self.gov_badge.setVisible(False)
        p = Path(path)
        if not p.exists() or not p.is_dir():
            return
        if (p / ".git").is_dir():
            self.git_badge.setVisible(True)
        if (p / ".ai-governance").is_dir() or (p / "ai-governance").is_dir():
            self.gov_badge.setVisible(True)
        items = []
        try:
            for entry in p.iterdir():
                items.append(entry)
                if len(items) >= 10:
                    break
        except PermissionError:
            pass
        for entry in items:
            name = entry.name
            if entry.is_dir():
                name += "/"
            self.preview_list.addItem(name)
        if not items:
            self.preview_list.addItem("(folder is empty)")

    def _on_adopt_project(self):
        source = self.adopt_path_input.text().strip()
        name = self.adopt_name_input.text().strip()
        if not source or not Path(source).exists():
            QMessageBox.warning(self, "Input Error", "Please select a valid local folder.")
            return
        if not name:
            QMessageBox.warning(self, "Input Error", "Please provide a project name.")
            return
        if not re.match(r"^[a-zA-Z0-9-]+$", name):
            QMessageBox.warning(self, "Validation Error",
                                "Project name must be alphanumeric with hyphens only.")
            return
        self.adopt_btn.set_loading(True)
        res = self.api.adopt_existing_project(source=source, project_name=name, from_github=False)
        self.adopt_btn.set_loading(False)
        if res.ok:
            QMessageBox.information(self, "Success",
                                    f"Project '{name}' adopted and onboarded successfully!")
            self.project_changed.emit(name)
            self.accept()
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Adoption Failed", f"Failed to adopt project: {err}")

    # ── shared state ──

    def _load_current_state(self):
        res_creds = self.api.get_github_credentials()
        if res_creds.ok and res_creds.data:
            creds = res_creds.data
            self.username_input.setText(creds.get("username", ""))
            self.token_input.setText(creds.get("token", ""))
            if creds.get("token"):
                self._set_auth_connected(creds.get("username", ""))
                self.list_repos_btn.setEnabled(True)
                self._load_repo_list()
            else:
                self._set_auth_disconnected()
        else:
            self._set_auth_disconnected()

        active_proj = self.api.get_active_project_name()
        if active_proj:
            res_remote = self.api.get_project_git_remote()
            if res_remote.ok and res_remote.data:
                self.current_url_lbl.setText(res_remote.data)
                self.current_url_lbl.setStyleSheet(f"color: {c.ACCENT}; font-size: 13px;")
            else:
                self.current_url_lbl.setText("None (Local repository only)")
                self.current_url_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")
        else:
            self.current_url_lbl.setText("No active project loaded")
            self.current_url_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")

    def _set_auth_connected(self, username: str):
        self.auth_status_lbl.setText(f"Connected as @{username}")
        self.auth_status_lbl.setStyleSheet(f"color: {c.SUCCESS}; font-weight: 600; font-size: 13px;")

    def _set_auth_disconnected(self):
        self.auth_status_lbl.setText("Not Connected")
        self.auth_status_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY}; font-size: 13px;")
        self.list_repos_btn.setEnabled(False)

    def _load_repo_list(self):
        self.repo_combo.clear()
        self.clone_combo.clear()
        self.repo_combo.addItem("Fetching repositories...")
        self.clone_combo.addItem("Fetching repositories...")
        self.list_repos_btn.set_loading(True)
        self.list_repos_btn.repaint()
        res = self.api.list_github_repositories()
        self.list_repos_btn.set_loading(False)
        self.repo_combo.clear()
        self.clone_combo.clear()
        if res.ok and res.data:
            for repo in res.data:
                fullname = repo.get("full_name", "")
                clone_url = repo.get("clone_url", "")
                self.repo_combo.addItem(fullname, clone_url)
                self.clone_combo.addItem(fullname, clone_url)
        else:
            self.repo_combo.addItem("No repositories found or check connection.")
            self.clone_combo.addItem("No repositories found or check connection.")

    def _on_clone_selection_changed(self, index: int):
        if index < 0:
            return
        fullname = self.clone_combo.currentText()
        if fullname and "/" in fullname:
            self.clone_name_input.setText(fullname.split("/")[-1])

    # ── action handlers ──

    def _on_save_auth(self):
        username = self.username_input.text().strip()
        token = self.token_input.text().strip()
        if not token:
            QMessageBox.warning(self, "Validation Error", "Personal Access Token is required.")
            return
        self.save_auth_btn.set_loading(True)
        res = self.api.set_github_credentials(username, token)
        self.save_auth_btn.set_loading(False)
        if res.ok:
            login = res.data
            QMessageBox.information(self, "Success", f"Connected successfully as @{login}!")
            self._set_auth_connected(login)
            self._load_repo_list()
        else:
            err_msg = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Connection Failed", f"Failed to authenticate: {err_msg}")

    def _on_disconnect_auth(self):
        reply = QMessageBox.question(
            self, "Clear Connection",
            "Are you sure you want to remove your stored GitHub connection credentials?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            from core.github_client import GitHubClient
            GitHubClient.clear_credentials()
            self.username_input.clear()
            self.token_input.clear()
            self.repo_combo.clear()
            self.clone_combo.clear()
            self._set_auth_disconnected()
            QMessageBox.information(self, "Disconnected", "GitHub connection credentials cleared.")

    def _on_link_custom(self):
        url = self.custom_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please provide a valid Git URL.")
            return
        res = self.api.set_project_git_remote(url)
        if res.ok:
            QMessageBox.information(self, "Success", "Project linked to remote origin successfully.")
            self._load_current_state()
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Action Failed", f"Failed to link remote URL: {err}")

    def _on_create_repo(self):
        name = self.new_repo_name.text().strip()
        desc = self.new_repo_desc.text().strip()
        is_private = self.new_repo_private.isChecked()
        if not name:
            QMessageBox.warning(self, "Input Error", "Repository name is required.")
            return
        if not re.match(r"^[a-zA-Z0-9-]+$", name):
            QMessageBox.warning(self, "Input Error", "Repository name must be alphanumeric and contain hyphens only.")
            return
        self.create_repo_btn.set_loading(True)
        res = self.api.create_github_repository(name, desc, is_private)
        self.create_repo_btn.set_loading(False)
        if res.ok:
            QMessageBox.information(self, "Success",
                                    f"Repository '{name}' created on GitHub and linked to the active project successfully.")
            self.new_repo_name.clear()
            self.new_repo_desc.clear()
            self._load_current_state()
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Creation Failed", f"Failed to create repository: {err}")

    def _on_clone_project(self):
        url = self.clone_combo.currentData()
        proj_name = self.clone_name_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please select a repository to clone.")
            return
        if not proj_name:
            QMessageBox.warning(self, "Input Error", "Please specify a local folder name.")
            return
        self.clone_btn.set_loading(True)
        res = self.api.clone_github_repository(url, proj_name)
        self.clone_btn.set_loading(False)
        if res.ok:
            QMessageBox.information(self, "Success",
                                    f"Repository cloned to Projects/{proj_name} and onboarded successfully!")
            self.project_changed.emit(proj_name)
            self.accept()
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Clone Failed", f"Failed to clone repository: {err}")
