"""Non-blocking terminal key polling for PagerX controls."""

from __future__ import annotations

import atexit
import os
import select
import sys
import termios
import tty
from contextlib import contextmanager
from typing import Iterator, Optional

_saved_termios: Optional[list[int]] = None


def enable_raw_mode() -> None:
    global _saved_termios
    if not sys.stdin.isatty():
        return
    fd = sys.stdin.fileno()
    if _saved_termios is None:
        _saved_termios = termios.tcgetattr(fd)
    new = termios.tcgetattr(fd)
    new[tty.LFLAG] &= ~(termios.ECHO | termios.ICANON)
    termios.tcsetattr(fd, termios.TCSADRAIN, new)


def restore_terminal() -> None:
    if sys.stdout.isatty():
        sys.stdout.write("\x1b[?25h\x1b[?1049l\x1b[0m")
        sys.stdout.flush()
    if _saved_termios is not None and sys.stdin.isatty():
        try:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _saved_termios)
        except termios.error:
            pass


atexit.register(restore_terminal)


@contextmanager
def terminal_session() -> Iterator[None]:
    global _saved_termios
    if not sys.stdin.isatty():
        yield
        return
    fd = sys.stdin.fileno()
    _saved_termios = termios.tcgetattr(fd)
    new = termios.tcgetattr(fd)
    new[tty.LFLAG] &= ~(termios.ECHO | termios.ICANON)
    termios.tcsetattr(fd, termios.TCSADRAIN, new)
    try:
        yield
    finally:
        restore_terminal()


def _read_available() -> str:
    chunks: list[bytes] = []
    fd = sys.stdin.fileno()
    while select.select([sys.stdin], [], [], 0)[0]:
        part = os.read(fd, 64)
        if not part:
            break
        chunks.append(part)
    return b"".join(chunks).decode("utf-8", errors="replace")


def _decode_key(raw: str) -> Optional[str]:
    if raw in ("\x03", "\x04"):
        return "quit"
    if raw in ("p", "P"):
        return "dashboard_pager"
    if raw in ("s", "S"):
        return "dashboard_scanner"
    if raw == "g":
        return "first"
    if raw == "G":
        return "last"
    if raw == "[":
        return "squelch_down"
    if raw in ("]", "/"):
        return "squelch_up"
    if raw == "\x1b":
        return "cancel"
    if raw in ("n", "N"):
        return "edit_name"
    if raw in ("d",):
        return "edit_description"
    if raw in ("x", "X"):
        return "channel_remove"
    if raw in ("r", "R"):
        return "run_discovery"
    if raw == "\x1b[A":
        return "channel_up"
    if raw == "\x1b[B":
        return "channel_down"
    return None


def poll_key() -> Optional[str]:
    if not sys.stdin.isatty():
        return None
    if not select.select([sys.stdin], [], [], 0)[0]:
        return None
    data = _read_available()
    if not data:
        return None
    if data.startswith("\x1b[") and len(data) >= 3:
        return _decode_key(data[:3])
    return _decode_key(data[0])


def drain_keys() -> list[str]:
    keys: list[str] = []
    while True:
        key = poll_key()
        if key is None:
            break
        keys.append(key)
    return keys


def _decode_edit_event(raw: str) -> str | None:
    if raw in ("\x03", "\x04"):
        return "quit"
    if raw == "\x1b":
        return "cancel"
    if raw in ("\r", "\n"):
        return "save"
    if raw in ("\x7f", "\x08"):
        return "backspace"
    if len(raw) == 1 and raw.isprintable():
        return f"char:{raw}"
    return None


def drain_edit_events() -> list[str]:
    if not sys.stdin.isatty():
        return []
    if not select.select([sys.stdin], [], [], 0)[0]:
        return []
    data = _read_available()
    if not data:
        return []
    events: list[str] = []
    idx = 0
    while idx < len(data):
        ch = data[idx]
        if ch == "\x1b" and idx + 2 < len(data) and data[idx + 1] == "[":
            idx += 3
            continue
        event = _decode_edit_event(ch)
        if event:
            events.append(event)
        idx += 1
    return events
