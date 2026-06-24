from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QApplication
)
from PySide6.QtCore import Qt, Signal, QThread, QUrl
from PySide6.QtGui import QDesktopServices

from ..design import colors as c
from ..design.typography import Fonts
from ..components.card import Card
from ..components.badge import Badge
from ..components.button import Button


class DiagnosticsPage(QWidget):
    """Diagnostics page for environment dependencies verification."""

    re_run_clicked = Signal()

    def __init__(self, api, parent=None):
        super().__init__(parent=parent)
        self.api = api
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Title block
        header = QHBoxLayout()
        title_lbl = QLabel("Environment Diagnostics")
        title_lbl.setFont(Fonts.heading(24))
        title_lbl.setStyleSheet(f"color: {c.TEXT_PRIMARY}; font-weight: bold;")
        header.addWidget(title_lbl)

        # Status badge
        self._status_badge = Badge("Checking...", "default")
        header.addWidget(self._status_badge)
        header.addStretch()

        # Start project button (enabled only when the project is startable)
        self._start_btn = Button("▶  Démarrer le projet", variant="primary", size="md")
        self._start_btn.clicked.connect(self._on_start_project)
        self._start_btn.setEnabled(False)
        self._start_btn.setToolTip("Vérification de l'environnement...")
        header.addWidget(self._start_btn)

        # Re-run button
        self._run_btn = Button("Re-run Diagnostics", variant="secondary", size="md")
        self._run_btn.clicked.connect(self._run_checks)
        header.addWidget(self._run_btn)
        layout.addLayout(header)

        # Content Card
        self._card = Card(title="System Dependency Status", subtitle="Checks for required and optional development tools")
        
        # Scroll area for checks
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        # Table to display dependencies
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["Name", "Type", "Status", "Version", "Path"])
        self._table.setStyleSheet(
            f"QTableWidget {{"
            f"  background-color: transparent;"
            f"  border: none;"
            f"  gridline-color: {c.BORDER_SUBTLE};"
            f"}}"
            f"QHeaderView::section {{"
            f"  background-color: {c.SURFACE_DEFAULT};"
            f"  color: {c.TEXT_SECONDARY};"
            f"  padding: 8px;"
            f"  font-weight: bold;"
            f"  border: none;"
            f"  border-bottom: 1px solid {c.BORDER_SUBTLE};"
            f"}}"
            f"QTableWidget::item {{"
            f"  padding: 8px;"
            f"  color: {c.TEXT_PRIMARY};"
            f"  border-bottom: 1px solid {c.BORDER_SUBTLE};"
            f"}}"
        )
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self._table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._scroll.setWidget(self._table)
        self._card.add_widget(self._scroll)
        layout.addWidget(self._card)

        # Setup guidelines card
        self._guide_card = Card(title="Setup Guidelines", subtitle="How to resolve missing dependencies")
        self._guide_lbl = QLabel("")
        self._guide_lbl.setFont(Fonts.body(12))
        self._guide_lbl.setWordWrap(True)
        self._guide_lbl.setTextFormat(Qt.TextFormat.RichText)
        self._guide_lbl.setOpenExternalLinks(False)
        self._guide_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._guide_lbl.setStyleSheet(f"color: {c.TEXT_SECONDARY}; line-height: 1.4;")
        self._guide_lbl.linkActivated.connect(self._on_link_activated)
        self._guide_card.add_widget(self._guide_lbl)
        layout.addWidget(self._guide_card)

        # Background command execution state
        self._exec_thread = None

        # Run checks on load
        self._run_checks()

    def _run_checks(self):
        self._status_badge.set_text("Checking...")
        self._status_badge.set_variant("default")
        self._table.setRowCount(0)
        self._start_btn.setEnabled(False)
        self._start_btn.setToolTip("Vérification de l'environnement...")

        # Run checks through API
        res = self.api.run_diagnostics()
        if not res.ok:
            self._status_badge.set_text("Error")
            self._status_badge.set_variant("danger")
            self._start_btn.setToolTip("Diagnostic en échec : impossible de démarrer.")
            return

        deps = res.data
        self._table.setRowCount(len(deps))

        installed_count = 0
        total_required = 0
        required_missing = 0

        for row, dep in enumerate(deps):
            name = dep.get("name", "")
            dep_type = dep.get("type", "")
            installed = dep.get("installed", False)
            version = dep.get("version", "N/A")
            path = dep.get("path", "N/A")

            if installed:
                installed_count += 1
            if dep_type == "Required":
                total_required += 1
                if not installed:
                    required_missing += 1

            # 1. Name
            name_item = QTableWidgetItem(name)
            name_item.setFont(Fonts.heading(12))
            name_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self._table.setItem(row, 0, name_item)

            # 2. Type Badge
            type_widget = QWidget()
            type_layout = QHBoxLayout(type_widget)
            type_layout.setContentsMargins(4, 4, 4, 4)
            type_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
            type_badge = Badge(dep_type, "default" if dep_type == "Required" else "info")
            type_layout.addWidget(type_badge)
            self._table.setCellWidget(row, 1, type_widget)

            # 3. Status Badge
            status_widget = QWidget()
            status_layout = QHBoxLayout(status_widget)
            status_layout.setContentsMargins(4, 4, 4, 4)
            status_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
            status_badge = Badge("Installed" if installed else "Missing", "success" if installed else ("danger" if dep_type == "Required" else "warning"))
            status_layout.addWidget(status_badge)
            self._table.setCellWidget(row, 2, status_widget)

            # 4. Version
            ver_item = QTableWidgetItem(version)
            ver_item.setFont(Fonts.label(11))
            ver_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self._table.setItem(row, 3, ver_item)

            # 5. Path
            path_item = QTableWidgetItem(path)
            path_item.setFont(Fonts.label(10))
            path_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self._table.setItem(row, 4, path_item)

        # Update summary badge
        if required_missing > 0:
            self._status_badge.set_text(f"{installed_count}/{len(deps)} Installed (Missing Required)")
            self._status_badge.set_variant("danger")
        else:
            self._status_badge.set_text(f"{installed_count}/{len(deps)} Installed")
            self._status_badge.set_variant("success")

        # Rebuild the project-specific setup guidelines
        self._update_guidelines(deps)

        # Enable the Start button only when the project can actually run.
        self._update_start_button(deps)

    def _update_start_button(self, deps):
        """Enable the Start button only when the project is startable.

        Reuses the already-computed `deps` to avoid re-scanning. The button is
        active only when a start command exists AND no required tool is missing.
        """
        res = self.api.get_start_plan(deps)
        if not res.ok:
            self._start_btn.setEnabled(False)
            self._start_btn.setToolTip(res.error.message if res.error else "Démarrage indisponible.")
            return

        plan = res.data or {}
        available = bool(plan.get("available"))
        self._start_btn.setEnabled(available)

        if available:
            self._start_btn.setToolTip(f"Démarrer : {plan.get('label', '')}")
            return

        missing = plan.get("missing") or []
        if missing:
            self._start_btn.setToolTip("Dépendances manquantes : " + ", ".join(missing))
        else:
            self._start_btn.setToolTip(
                plan.get("reason") or "Le projet n'est pas encore prêt à être démarré."
            )

    def _update_guidelines(self, deps):
        """Compile interactive setup instructions from the active project's deps."""
        link_style = f"color: {c.INFO}; text-decoration: none; font-weight: bold;"
        pre_style = "background-color: #1e1e1e; color: #d4d4d4; padding: 8px; border-radius: 4px; margin: 4px 0;"

        missing = [d for d in deps if not d.get("installed", False)]

        if not missing:
            self._guide_lbl.setText(
                "<h3>All set</h3>"
                "<p>Every dependency required for this project is installed. "
                "You're ready to go.</p>"
            )
            return

        blocks = ["<h3>Resolve Missing Dependencies</h3>"]
        for dep in missing:
            name = dep.get("name", "")
            dep_type = dep.get("type", "Required")
            install_cmd = dep.get("install_cmd")
            doc_url = dep.get("doc_url")

            blocks.append(f"<p><b>{name}</b> &mdash; <i>{dep_type}</i></p>")

            if install_cmd:
                actions = (
                    f"<a href='copy:{install_cmd}' style='{link_style}'>Copy</a>"
                    f" &nbsp;|&nbsp; "
                    f"<a href='exec:{install_cmd}' style='{link_style}'>Run</a>"
                )
                if doc_url:
                    actions += f" &nbsp;|&nbsp; <a href='{doc_url}' style='{link_style}'>Docs</a>"
                blocks.append(f"<pre style='{pre_style}'>{install_cmd}</pre>")
                blocks.append(f"<p>{actions}</p>")
            elif doc_url:
                blocks.append(
                    f"<p>Install manually. "
                    f"<a href='{doc_url}' style='{link_style}'>Documentation</a></p>"
                )

        self._guide_lbl.setText("".join(blocks))

    def _on_start_project(self):
        """Verify dependencies and start the active project, or explain why not."""
        res = self.api.get_start_plan()
        if not res.ok:
            msg = res.error.message if res.error else "Erreur inconnue."
            QMessageBox.warning(self, "Démarrage impossible", msg)
            self._toast(msg, "error")
            return

        plan = res.data or {}
        missing = plan.get("missing") or []
        command = plan.get("command")
        cwd = plan.get("cwd", "")
        label = plan.get("label", "")
        reason = plan.get("reason", "")

        # Blocked by missing required dependencies.
        if missing:
            names = ", ".join(missing)
            bullets = "\n".join(f"  • {m}" for m in missing)
            QMessageBox.critical(
                self,
                "Démarrage impossible",
                "Le projet ne peut pas démarrer car la/les dépendance(s) suivante(s) "
                "sont manquantes :\n\n"
                f"{bullets}\n\n"
                "Installez-les (voir « Setup Guidelines » ci-dessous) puis relancez "
                "le diagnostic avant de réessayer.",
            )
            self._toast(f"Dépendances manquantes : {names}", "error")
            return

        # No command could be determined.
        if not command:
            explanation = reason or "Aucune commande de démarrage n'a pu être déterminée pour ce projet."
            QMessageBox.warning(self, "Démarrage impossible", explanation)
            self._toast(explanation, "warning")
            return

        # Confirm before launching.
        reply = QMessageBox.question(
            self,
            "Démarrer le projet",
            f"Commande :\n{label or command}\n\nDossier :\n{cwd}\n\nLancer maintenant ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        ok, err = self._launch_in_terminal(command, cwd)
        if ok:
            self._toast("Projet démarré dans le Terminal", "success")
        else:
            QMessageBox.critical(self, "Échec du démarrage", f"Impossible de lancer le projet :\n{err}")
            self._toast("Échec du démarrage", "error")

    def _launch_in_terminal(self, command: str, cwd: str):
        """Launch the command in a new macOS Terminal window (detached).

        Returns (ok, error_message).
        """
        import os
        import stat
        import shlex
        import tempfile
        import subprocess

        try:
            script = (
                "#!/bin/bash\n"
                f"cd {shlex.quote(cwd)} || exit 1\n"
                "echo '▶ AI Orchestrator — starting project...'\n"
                f"{command}\n"
            )
            fd, path = tempfile.mkstemp(suffix=".command", prefix="orchestrator_start_")
            with os.fdopen(fd, "w") as f:
                f.write(script)
            os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
            subprocess.Popen(["open", path])
            return True, ""
        except Exception as e:
            return False, str(e)

    def _toast(self, message, variant="info", duration=None):
        """Show a toast via the top-level window's ToastManager, if available."""
        win = self.window()
        if win is not None and hasattr(win, "toast"):
            win.toast.show(message, variant, duration)

    def _on_link_activated(self, href: str):
        """Handle interactive setup links: copy, exec, or external docs."""
        if href.startswith("copy:"):
            command = href[len("copy:"):]
            QApplication.clipboard().setText(command)
            self._toast("Command copied to clipboard", "success")
            return

        if href.startswith("exec:"):
            command = href[len("exec:"):]
            self._run_command(command)
            return

        # External documentation URL
        QDesktopServices.openUrl(QUrl(href))

    def _run_command(self, command: str):
        """Confirm and execute an install command in a background thread."""
        if self._exec_thread is not None and self._exec_thread.isRunning():
            self._toast("A command is already running", "warning")
            return

        reply = QMessageBox.question(
            self,
            "Run Install Command",
            f"This will execute the following command:\n\n{command}\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._toast(f"Running: {command}", "info")
        self._run_btn.setEnabled(False)

        self._exec_thread = _CommandWorker(command)
        self._exec_thread.finished_with_result.connect(self._on_command_finished)
        self._exec_thread.start()

    def _on_command_finished(self, success: bool, output: str):
        self._run_btn.setEnabled(True)
        if success:
            self._toast("Command completed successfully", "success")
            self._run_checks()
        else:
            self._toast(f"Command failed: {output[:120]}", "error")
        self._exec_thread = None


class _CommandWorker(QThread):
    """Runs a shell command off the UI thread and reports the result."""

    finished_with_result = Signal(bool, str)

    def __init__(self, command: str, parent=None):
        super().__init__(parent)
        self._command = command

    def run(self):
        import subprocess
        try:
            res = subprocess.run(
                self._command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=600,
            )
            output = (res.stdout or "").strip()
            self.finished_with_result.emit(res.returncode == 0, output)
        except Exception as e:
            self.finished_with_result.emit(False, str(e))
