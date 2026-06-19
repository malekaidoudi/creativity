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
        if not PYPERCLIP_AVAILABLE:
            Logger.error("pyperclip not installed. Run: pip install pyperclip")
            return False
        try:
            pyperclip.copy(text)
            return True
        except Exception as e:
            Logger.error(f"Clipboard copy failed: {e}")
            return False

    @staticmethod
    def paste() -> str:
        if not PYPERCLIP_AVAILABLE:
            Logger.error("pyperclip not installed.")
            return ""
        try:
            return pyperclip.paste()
        except Exception as e:
            Logger.error(f"Clipboard paste failed: {e}")
            return ""

    @staticmethod
    def is_available() -> bool:
        return PYPERCLIP_AVAILABLE
