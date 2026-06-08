"""Append-only session logs under ~/.pagerx/logs/."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import TextIO

from pagerx.models.message import PagerMessage


def default_log_dir() -> Path:
    override = os.environ.get("PAGERX_LOG_DIR")
    if override:
        return Path(override)
    return Path.home() / ".pagerx" / "logs"


class LogWriter:
    def __init__(self, log_dir: Path | None = None) -> None:
        self._dir = log_dir or default_log_dir()
        self._files: dict[str, TextIO] = {}
        self._lock = threading.Lock()

    def _append(self, stem: str, line: str) -> None:
        text = line.replace("\n", " ").replace("\r", " ").strip()
        if not text:
            return
        with self._lock:
            handle = self._files.get(stem)
            if handle is None:
                self._dir.mkdir(parents=True, exist_ok=True)
                handle = open(self._dir / f"{stem}.log", "a", encoding="utf-8", buffering=1)
                self._files[stem] = handle
            handle.write(text + "\n")
            handle.flush()

    def log_message(self, message: PagerMessage) -> None:
        stem = "flex" if message.protocol.startswith("FLEX") else "pocsag"
        self._append(
            stem,
            (
                f"{message.timestamp:.3f} {message.protocol} "
                f"{message.capcode} {message.function_bits} {message.text}"
            ),
        )

    def close(self) -> None:
        with self._lock:
            for handle in self._files.values():
                handle.close()
            self._files.clear()
