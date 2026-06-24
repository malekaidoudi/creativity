"""GitHub Integration dialog for Orchestrator Desktop."""
import os
import re
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget, QWidget,
    QFormLayout, QComboBox, QCheckBox, QDialogButtonBox, QMessageBox, QLineEdit
)
from PySide6.QtCore import Qt, Signal

from ..design import colors as c
from ..design import spacing as s
from ..components.input import Input
from ..components.button import Button


class GitHubIntegrationDialog(QDialog):
    """Premium dialog for GitHub account and repository settings."""
    
    project_changed = Signal(str)  # Emitted when a new project is cloned and should be loaded

    def __init__(self, api_facade, parent=None):
        super().__init__(parent)
        self.api = api_facade
        self.setWindowTitle("GitHub Integration Manager")
        self.setMinimumSize(550, 420)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c.BG_TERTIARY};
            }}
            QLabel {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
            }}
            QTabWidget::pane {{
                border: 1px solid {c.BORDER_SUBTLE};
                background-color: {c.BG_SECONDARY};
                border-radius: 8px;
                padding: 12px;
            }}
            QTabBar::tab {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_SECONDARY};
                padding: 8px 16px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: {c.BG_SECONDARY};
                color: {c.ACCENT};
                font-weight: 600;
                border-bottom: 2px solid {c.ACCENT};
            }}
            QComboBox {{
                background-color: {c.BG_QUATERNARY};
                color: {c.TEXT_PRIMARY};
                border: 1px solid {c.BORDER_DEFAULT};
                border-radius: {s.RADIUS_SM}px;
                padding: 8px;
                font-size: 13px;
            }}
            QComboBox:focus {{
                border: 1px solid {c.ACCENT};
            }}
            QComboBox QAbstractItemView {{
                background-color: {c.BG_SECONDARY};
                color: {c.TEXT_PRIMARY};
                selection-background-color: {c.ACCENT};
            }}
            QCheckBox {{
                color: {c.TEXT_PRIMARY};
                font-size: 13px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # Title
        title_lbl = QLabel("◈ GitHub Integration")
        title_lbl.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.TEXT_PRIMARY};")
        layout.addWidget(title_lbl)

        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._build_auth_tab()
        self._build_repo_tab()
        self._build_clone_tab()

        # Dialog buttons (Close)
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btn_box.rejected.connect(self.reject)
        # Apply style to QDialogButtonBox close button
        close_btn = btn_box.button(QDialogButtonBox.StandardButton.Close)
        if close_btn:
            close_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {c.BG_QUATERNARY};
                    color: {c.TEXT_PRIMARY};
                    border: 1px solid {c.BORDER_DEFAULT};
                    border-radius: {s.RADIUS_SM}px;
                    padding: 8px 16px;
                }}
                QPushButton:hover {{
                    background-color: {c.SURFACE_HOVER};
                }}
            """)
        layout.addWidget(btn_box)

        # Load initial values
        self._load_current_state()

    def _load_current_state(self):
        """Fetch credentials and repositories to populate UI."""
        res_creds = self.api.get_github_credentials()
        if res_creds.ok and res_creds.data:
            creds = res_creds.data
            self.username_input.setText(creds.get("username", ""))
            self.token_input.setText(creds.get("token", ""))
            
            if creds.get("token"):
                self.auth_status_lbl.setText(f"Connected as @{creds.get('username')}")
                self.auth_status_lbl.setStyleSheet(f"color: {c.SUCCESS}; font-weight: bold;")
                self.list_repos_btn.setEnabled(True)
                self._load_repo_list()
            else:
                self.auth_status_lbl.setText("Not Connected")
                self.auth_status_lbl.setStyleSheet(f"color: {c.TEXT_TERTIARY};")
                self.list_repos_btn.setEnabled(False)
        
        # Load active project's remote origin
        active_proj = self.api.get_active_project_name()
        if active_proj:
            res_remote = self.api.get_project_git_remote()
            if res_remote.ok and res_remote.data:
                self.current_url_lbl.setText(res_remote.data)
            else:
                self.current_url_lbl.setText("None (Local repository only)")
        else:
            self.current_url_lbl.setText("No active project loaded")

    def _build_auth_tab(self):
        tab = QWidget()
        form = QFormLayout(tab)
        form.setSpacing(12)
        form.setContentsMargins(12, 12, 12, 12)

        self.auth_status_lbl = QLabel("Checking credentials...")
        form.addRow("Status:", self.auth_status_lbl)

        self.username_input = Input("GitHub Username")
        form.addRow("Username:", self.username_input)

        self.token_input = Input("Personal Access Token (PAT)")
        self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Token (PAT):", self.token_input)

        # Buttons
        btn_layout = QHBoxLayout()
        self.save_auth_btn = Button("Verify & Save Connection", variant="primary")
        self.save_auth_btn.clicked.connect(self._on_save_auth)
        self.disconnect_btn = Button("Disconnect / Clear", variant="ghost")
        self.disconnect_btn.clicked.connect(self._on_disconnect_auth)
        btn_layout.addWidget(self.save_auth_btn)
        btn_layout.addWidget(self.disconnect_btn)
        form.addRow("", btn_layout)

        self.tabs.addTab(tab, "1. Authentication")

    def _build_repo_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 12)

        # Section: Current Remote Origin
        layout.addWidget(QLabel("<b>Current Project Remote Origin:</b>"))
        self.current_url_lbl = QLabel("None")
        self.current_url_lbl.setWordWrap(True)
        self.current_url_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY}; padding-bottom: 8px;")
        layout.addWidget(self.current_url_lbl)

        # Form for linking repository
        link_group = QWidget()
        link_form = QFormLayout(link_group)
        link_form.setContentsMargins(0, 0, 0, 0)
        link_form.setSpacing(10)

        self.repo_combo = QComboBox()
        self.repo_combo.addItem("Click 'Fetch Repositories' to load...")
        
        self.list_repos_btn = Button("Fetch Repositories", size="sm")
        self.list_repos_btn.clicked.connect(self._load_repo_list)
        
        repo_select_layout = QHBoxLayout()
        repo_select_layout.addWidget(self.repo_combo, 1)
        repo_select_layout.addWidget(self.list_repos_btn)
        link_form.addRow("Select GitHub Repo:", repo_select_layout)

        self.custom_url_input = Input("https://github.com/username/repo.git")
        self.link_custom_btn = Button("Link Custom Origin", size="sm")
        self.link_custom_btn.clicked.connect(self._on_link_custom)
        
        custom_link_layout = QHBoxLayout()
        custom_link_layout.addWidget(self.custom_url_input, 1)
        custom_link_layout.addWidget(self.link_custom_btn)
        link_form.addRow("Or Custom URL:", custom_link_layout)

        layout.addWidget(link_group)

        # Divider
        divider = QLabel()
        divider.setStyleSheet(f"background-color: {c.BORDER_SUBTLE}; max-height: 1px;")
        layout.addWidget(divider)

        # Sub-form: Create & Link New Repository
        layout.addWidget(QLabel("<b>Create & Link New Repository:</b>"))
        new_repo_form = QFormLayout()
        new_repo_form.setContentsMargins(0, 0, 0, 0)
        new_repo_form.setSpacing(8)

        self.new_repo_name = Input("repository-name")
        new_repo_form.addRow("Repo Name:", self.new_repo_name)

        self.new_repo_desc = Input("Repository description...")
        new_repo_form.addRow("Description:", self.new_repo_desc)

        self.new_repo_private = QCheckBox("Private Repository")
        self.new_repo_private.setChecked(True)
        new_repo_form.addRow("", self.new_repo_private)

        self.create_repo_btn = Button("Create & Link Repository", variant="primary")
        self.create_repo_btn.clicked.connect(self._on_create_repo)
        new_repo_form.addRow("", self.create_repo_btn)

        layout.addLayout(new_repo_form)
        self.tabs.addTab(tab, "2. Link / Create Repository")

    def _build_clone_tab(self):
        tab = QWidget()
        form = QFormLayout(tab)
        form.setSpacing(12)
        form.setContentsMargins(12, 12, 12, 12)

        form.addRow(QLabel("<b>Onboard Project by Cloning GitHub Repository:</b>"))

        self.clone_combo = QComboBox()
        self.clone_combo.addItem("Authenticate first to load repositories...")
        self.clone_combo.currentIndexChanged.connect(self._on_clone_selection_changed)
        form.addRow("Repository to Clone:", self.clone_combo)

        self.clone_name_input = Input("local-folder-name")
        form.addRow("Local Folder Name:", self.clone_name_input)

        self.clone_btn = Button("Clone & Onboard Project", variant="primary")
        self.clone_btn.clicked.connect(self._on_clone_project)
        form.addRow("", self.clone_btn)

        self.tabs.addTab(tab, "3. Clone Repository")

    def _load_repo_list(self):
        """Load the list of owner repos and update repository dropdowns."""
        self.repo_combo.clear()
        self.clone_combo.clear()
        
        self.repo_combo.addItem("Fetching repositories...")
        self.clone_combo.addItem("Fetching repositories...")
        self.list_repos_btn.set_loading(True)
        
        # Process events to show loading text
        self.repo_combo.repaint()
        self.clone_combo.repaint()
        
        res = self.api.list_github_repositories()
        self.list_repos_btn.set_loading(False)
        
        self.repo_combo.clear()
        self.clone_combo.clear()
        
        if res.ok and res.data:
            repos = res.data
            for repo in repos:
                fullname = repo.get("full_name", "")
                clone_url = repo.get("clone_url", "")
                self.repo_combo.addItem(fullname, clone_url)
                self.clone_combo.addItem(fullname, clone_url)
        else:
            self.repo_combo.addItem("No repositories found or check connection.")
            self.clone_combo.addItem("No repositories found or check connection.")

    def _on_clone_selection_changed(self, index):
        if index < 0:
            return
        fullname = self.clone_combo.currentText()
        if fullname and "/" in fullname:
            repo_name = fullname.split("/")[-1]
            self.clone_name_input.setText(repo_name)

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
            self._load_current_state()
        else:
            err_msg = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Connection Failed", f"Failed to authenticate: {err_msg}")

    def _on_disconnect_auth(self):
        reply = QMessageBox.question(
            self, "Clear Connection",
            "Are you sure you want to remove your stored GitHub connection credentials?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            from core.github_client import GitHubClient
            GitHubClient.clear_credentials()
            self.username_input.clear()
            self.token_input.clear()
            self.repo_combo.clear()
            self.clone_combo.clear()
            self._load_current_state()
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

        # Preflight validation: alphanumeric + hyphen
        if not re.match(r"^[a-zA-Z0-9-]+$", name):
            QMessageBox.warning(self, "Input Error", "Repository name must be alphanumeric and contain hyphens only.")
            return

        self.create_repo_btn.set_loading(True)
        res = self.api.create_github_repository(name, desc, is_private)
        self.create_repo_btn.set_loading(False)

        if res.ok:
            QMessageBox.information(
                self, "Success",
                f"Repository '{name}' created on GitHub and linked to the active project successfully."
            )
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
            QMessageBox.information(
                self, "Success",
                f"Repository cloned to Projects/{proj_name} and onboarded successfully!"
            )
            # Emit project changed so main window reloads and selects the newly cloned project
            self.project_changed.emit(proj_name)
            self.accept()
        else:
            err = res.error.message if res.error else "Unknown error"
            QMessageBox.critical(self, "Clone Failed", f"Failed to clone repository: {err}")
