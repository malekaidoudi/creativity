"""Cross-platform clipboard operations."""
try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except ImportError:
    PYPERCLIP_AVAILABLE = False

from orchestrator.utils.logger import Logger


class ClipboardManager:
    """Copies prompts to the system clipboard."""

    @staticmethod
    def copy(text: str) -> bool:
        if PYPERCLIP_AVAILABLE:
            try:
                pyperclip.copy(text)
                return True
            except Exception as e:
                Logger.error(f"pyperclip copy failed, trying PySide6 fallback: {e}")
        
        # PySide6 fallback
        try:
            from PySide6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            if clipboard:
                clipboard.setText(text)
                return True
        except Exception as e:
            Logger.error(f"PySide6 clipboard copy failed: {e}")
            
        Logger.error("pyperclip not installed and PySide6 fallback failed.")
        return False

    @staticmethod
    def paste() -> str:
        if PYPERCLIP_AVAILABLE:
            try:
                return pyperclip.paste()
            except Exception as e:
                Logger.error(f"pyperclip paste failed, trying PySide6 fallback: {e}")
                
        # PySide6 fallback
        try:
            from PySide6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            if clipboard:
                return clipboard.text()
        except Exception as e:
            Logger.error(f"PySide6 clipboard paste failed: {e}")
            
        Logger.error("pyperclip not installed and PySide6 fallback failed.")
        return ""

    @staticmethod
    def is_available() -> bool:
        if PYPERCLIP_AVAILABLE:
            return True
        try:
            from PySide6.QtWidgets import QApplication
            return QApplication.instance() is not None
        except Exception:
            return False
