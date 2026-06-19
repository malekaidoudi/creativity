"""Simple console logger."""
from datetime import datetime


class Logger:
    """Minimal CLI logger with timestamps."""

    @staticmethod
    def info(message: str) -> None:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] INFO  | {message}")

    @staticmethod
    def warn(message: str) -> None:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] WARN  | {message}")

    @staticmethod
    def error(message: str) -> None:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR | {message}")

    @staticmethod
    def success(message: str) -> None:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] OK    | {message}")
