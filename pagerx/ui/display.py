"""Pager dashboard (POCSAG/FLEX feed + message table)."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Deque

from rich import box
from rich.align import Align
from rich.console import Console, Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from pagerx import __app_name__
from pagerx.config import MAX_RECENT_MESSAGES_STORE, RECENT_MESSAGES_DISPLAY, PagerChannel
from pagerx.models.message import PagerMessage
from pagerx.ui.bars import FullWidthBar
from pagerx.ui.sounds import DiscoverySound


@dataclass(frozen=True)
class RecentEntry:
    hhmmss: str
    protocol: str
    capcode: str
    function_bits: str
    text: str
    is_new_capcode: bool


class PagerDisplay:
    def __init__(self, *, sound_enabled: bool = True) -> None:
        self.console = Console()
        self.sound_enabled = sound_enabled
        self._recent: Deque[RecentEntry] = deque(maxlen=MAX_RECENT_MESSAGES_STORE)
        self._seen_capcodes: set[str] = set()

    def push(self, message: PagerMessage) -> None:
        is_new_capcode = message.capcode not in self._seen_capcodes
        self._seen_capcodes.add(message.capcode)
        self._recent.append(
            RecentEntry(
                hhmmss=time.strftime("%H:%M:%S", time.localtime(message.timestamp)),
                protocol=message.protocol,
                capcode=message.capcode,
                function_bits=message.function_bits,
                text=message.text,
                is_new_capcode=is_new_capcode,
            )
        )
        if is_new_capcode and self.sound_enabled:
            DiscoverySound.play()

    def render(self, channel: PagerChannel, *, channel_index: int, channel_count: int) -> Group:
        return Group(
            FullWidthBar(f" {__app_name__} — Pager Monitor "),
            self._status(channel, channel_index=channel_index, channel_count=channel_count),
            self._message_table(),
            self._recent_panel(),
            self._footer(),
        )

    def _status(self, channel: PagerChannel, *, channel_index: int, channel_count: int) -> Text:
        text = Text()
        text.append(channel.name, style="bold yellow")
        text.append("  │  ")
        text.append(f"{channel.freq_mhz:.4f} MHz", style="bold cyan")
        text.append("  │  ")
        text.append(f"ch {channel_index + 1}/{channel_count}", style="bold white")
        text.append("  │  ")
        text.append(f"{len(self._seen_capcodes)} capcodes", style="bold green")
        text.append("  │  ")
        text.append(f"{len(self._recent)} messages", style="dim")
        return text

    def _message_table(self) -> Table:
        table = Table(
            title="Messages",
            box=box.ROUNDED,
            header_style="bold magenta",
            border_style="blue",
            expand=True,
        )
        table.add_column("Time", width=9, no_wrap=True)
        table.add_column("Proto", width=12, no_wrap=True)
        table.add_column("Capcode", width=10, no_wrap=True)
        table.add_column("Func", width=6, no_wrap=True)
        table.add_column("Text", ratio=1)
        rows = list(self._recent)[-20:]
        if not rows:
            table.add_row("—", "—", "—", "—", "Listening for pager traffic…")
            return table
        for row in reversed(rows):
            style = "bold green" if row.is_new_capcode else ""
            table.add_row(
                row.hhmmss,
                row.protocol,
                row.capcode,
                row.function_bits,
                row.text,
                style=style,
            )
        return table

    def _recent_panel(self) -> Panel:
        rows = list(self._recent)[-RECENT_MESSAGES_DISPLAY:]
        if not rows:
            body: RenderableType = Text("Waiting for first decode…", style="dim")
        else:
            lines = []
            for row in reversed(rows):
                line = Text()
                line.append(row.hhmmss, style="dim")
                line.append("  ")
                if row.is_new_capcode:
                    line.append("NEW ", style="bold green")
                line.append(row.capcode, style="bold")
                line.append("  ")
                line.append(row.protocol, style="cyan")
                line.append("  ")
                line.append(row.text)
                lines.append(line)
            body = Text("\n").join(lines)
        return Panel(
            body,
            title=f"Recent feed · last {RECENT_MESSAGES_DISPLAY}",
            border_style="green",
            padding=(0, 1),
            style="none",
        )

    def _footer(self) -> RenderableType:
        text = Text()
        text.append("↑", style="bold cyan")
        text.append(" ")
        text.append("↓", style="bold cyan")
        text.append(" channel", style="dim")
        text.append("  ·  ")
        text.append("[", style="bold cyan")
        text.append(" ")
        text.append("]", style="bold cyan")
        text.append(" squelch", style="dim")
        text.append("  ·  ")
        text.append("P", style="bold cyan")
        text.append(" pager", style="dim")
        text.append("  ·  ")
        text.append("S", style="bold cyan")
        text.append(" scanner", style="dim")
        text.append("  ·  ")
        text.append("Ctrl+C stop", style="dim")
        return Align.center(text)
