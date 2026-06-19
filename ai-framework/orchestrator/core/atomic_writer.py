"""Atomic file writer — crash-safe file operations.

LAYER: SYSTEM LAYER
RULES:
- Write to temp file first
- Flush and sync to disk
- Atomically replace original
- Never leave half-written files
"""
import os
import tempfile
from pathlib import Path
from typing import Union


class AtomicWriter:
    """Provides crash-safe file writing operations."""

    @staticmethod
    def write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
        """Write text content atomically.

        Algorithm:
        1. Write to temp file in same directory
        2. Flush to OS buffers
        3. fsync to disk
        4. Atomic replace via os.replace()
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Create temp file in same directory (required for atomic replace)
        fd, tmp_path = tempfile.mkstemp(
            suffix=".tmp",
            prefix=f".{path.name}_",
            dir=path.parent,
        )
        try:
            with os.fdopen(fd, "w", encoding=encoding) as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())

            # Atomic replace
            os.replace(tmp_path, path)
        except Exception:
            # Clean up temp file on failure
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    @staticmethod
    def write_bytes(path: Path, content: bytes) -> None:
        """Write binary content atomically."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        fd, tmp_path = tempfile.mkstemp(
            suffix=".tmp",
            prefix=f".{path.name}_",
            dir=path.parent,
        )
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())

            os.replace(tmp_path, path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    @staticmethod
    def write_json(path: Path, data: Union[dict, list], indent: int = 2) -> None:
        """Write JSON content atomically."""
        import json
        content = json.dumps(data, indent=indent, ensure_ascii=False)
        AtomicWriter.write_text(path, content)

    @staticmethod
    def write_yaml(path: Path, data: dict) -> None:
        """Write YAML content atomically."""
        import yaml
        content = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
        AtomicWriter.write_text(path, content)
