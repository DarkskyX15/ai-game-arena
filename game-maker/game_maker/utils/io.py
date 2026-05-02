"""File I/O utilities for game module generation."""

from pathlib import Path


def ensure_output_dir(output_dir: str) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    (path / "docs" / "build").mkdir(parents=True, exist_ok=True)
    (path / "renderer").mkdir(parents=True, exist_ok=True)
    return path


def write_doc(output_dir: str, filename: str, content: str) -> Path:
    path = Path(output_dir) / "docs" / "build" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def write_code(output_dir: str, filename: str, content: str) -> Path:
    path = Path(output_dir) / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def load_doc(docs_dir: str, filename: str) -> str:
    path = Path(docs_dir) / filename
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""