"""AI Orchestrator Desktop Application.

LAYER SEPARATION:
- This app is part of the SYSTEM LAYER (ai-framework/)
- It is a native desktop UI that governs external PRODUCT LAYER projects (Projects/)
- Projects are runtime contexts only — NEVER part of the app
- Interface Layer (interface/api.py) is the SOLE bridge to orchestrator/core/*
"""
import sys

from PySide6.QtWidgets import QApplication
from ui.window.main_window import MainWindow
from ui.design.theme import generate_stylesheet


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AI Orchestrator")
    app.setApplicationDisplayName("AI Orchestrator")
    app.setStyleSheet(generate_stylesheet())

    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
