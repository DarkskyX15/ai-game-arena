"""Checkpoint management for LangGraph pipeline."""

import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.memory import MemorySaver


def create_memory_saver() -> MemorySaver:
    return MemorySaver()


def create_sqlite_saver(db_path: str) -> SqliteSaver:
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file), check_same_thread=False)
    return SqliteSaver(conn)