"""Scanner dashboard (channel list + waveform + level meter)."""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.console import Console, Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from pagerx import __app_name__
from pagerx.config import PAGER_CHANNEL_PAGE_SIZE, WAVEFORM_HEIGHT
from pagerx.discover.session import DiscoveryUIState
from pagerx.dsp.waveform import WaveformView
from pagerx.pager.monitor import PagerMonitor
from pagerx.ui.bars import FullWidthBar, FullWidthProgressBar
from pagerx.ui.inline_editor import InlineEditor


class ScannerDisplay:
    def __init__(self, monitor: PagerMonitor) -> None:
        self.console = Console()
        self.monitor = monitor
        self.page_index = 0
        self.status_message = ""
        self.discovery: DiscoveryUIState | None = None
        self.editor: InlineEditor | None = None

    def set_status(self, message: str) -> None:
        self.status_message = message

    @property
    def page_count(self) -> int:
        return max(
            1,
            (len(self.monitor.channels) + PAGER_CHANNEL_PAGE_SIZE - 1)
            // PAGER_CHANNEL_PAGE_SIZE,
        )

    def ensure_page_for_selection(self) -> None:
        idx = self.monitor.selected_index
        self.page_index = idx // PAGER_CHANNEL_PAGE_SIZE

    def page_up(self) -> None:
        self.page_index = max(0, self.page_index - 1)

    def page_down(self) -> None:
        self.page_index = min(self.page_count - 1, self.page_index + 1)

    def render(self) -> Group:
        parts: list[RenderableType] = [
            FullWidthBar(f" {__app_name__} — Scanner "),
            self._status(),
        ]
        if self.discovery is not None:
            parts.append(self._discovery_panel())
        if self.editor is not None and self.editor.active:
            parts.append(self._editor_panel())
        parts.extend(
            [
                self._channel_panel(),
                self._waveform_panel(),
                self._footer(),
            ]
        )
        return Group(*parts)

    def _status(self) -> Text:
        text = Text()
        if self.discovery is not None:
            text.append(self.discovery.message, style="bold yellow")
            text.append("  │  ")
            text.append(f"lvl {self.discovery.level:.2f}", style="green")
            if self.discovery.candidates:
                text.append("  │  ")
                text.append(f"{self.discovery.candidates} hit(s)", style="bold cyan")
            return text
        channel = self.monitor.selected_channel()
        if self.status_message:
            text.append(self.status_message, style="bold yellow")
            text.append("  │  ")
        text.append(f"{channel.freq_mhz:.4f} MHz", style="bold cyan")
        text.append("  │  ")
        text.append(channel.name, style="bold yellow")
        text.append("  │  ")
        text.append(
            f"ch {self.monitor.selected_index + 1}/{len(self.monitor.channels)}",
            style="bold white",
        )
        text.append("  │  ")
        text.append(f"lvl {self.monitor.level:.2f}", style="green")
        text.append("  │  ")
        squelch_style = "green" if self.monitor.gate_open else "dim"
        text.append(f"squelch {self.monitor.squelch.threshold:.2f}", style=squelch_style)
        return text

    def _discovery_panel(self) -> Panel:
        state = self.discovery
        assert state is not None
        return Panel(
            FullWidthProgressBar(state.progress),
            title="[bold]Discovery[/bold]",
            border_style="yellow",
            padding=(0, 0),
            expand=True,
            style="none",
        )

    def _editor_panel(self) -> Panel:
        editor = self.editor
        assert editor is not None and editor.active
        body = Text()
        body.append(f"{editor.label()}: ", style="bold cyan")
        body.append(editor.buffer, style="bold white")
        body.append("▌", style="blink bold white")
        return Panel(
            body,
            title="[bold]Editing discovered channel[/bold]",
            border_style="green",
            style="none",
        )

    def _channel_panel(self) -> Panel:
        table = Table(box=box.SIMPLE_HEAVY, expand=True)
        table.add_column("", width=2, justify="center")
        table.add_column("Disc", width=5, justify="center")
        table.add_column("MHz", width=10, justify="right")
        table.add_column("Name", width=18)
        table.add_column("Protocols", width=24)
        table.add_column("Description", ratio=1)
        start = self.page_index * PAGER_CHANNEL_PAGE_SIZE
        rows = self.monitor.channels[start : start + PAGER_CHANNEL_PAGE_SIZE]
        for offset, channel in enumerate(rows):
            idx = start + offset
            marker = "▶" if idx == self.monitor.selected_index else ""
            style = "bold white on blue" if idx == self.monitor.selected_index else ""
            disc = "yes" if channel.discovered else "—"
            disc_style = "bold green" if channel.discovered else "dim"
            table.add_row(
                marker,
                Text(disc, style=disc_style),
                f"{channel.freq_mhz:.4f}",
                channel.name,
                ", ".join(channel.protocols),
                channel.description,
                style=style,
            )
        if not rows:
            table.add_row("", "—", "—", "—", "—", "No channels configured")
        title = (
            f"[bold]Pager channels[/bold] · page {self.page_index + 1}/{self.page_count}"
        )
        return Panel(table, title=title, border_style="cyan", style="none")

    def _waveform_panel(self) -> Panel:
        gate = "open" if self.monitor.gate_open else "closed"
        title = "[bold]Signal[/bold]"
        if self.discovery is not None:
            title = "[bold]Survey activity[/bold]"
        else:
            title = f"[bold]Signal[/bold] — squelch {gate}"
        body = WaveformView(
            self.monitor.waveform,
            gate_open=self.monitor.gate_open if self.discovery is None else True,
            height=WAVEFORM_HEIGHT,
        )
        return Panel(
            body,
            title=title,
            border_style="magenta",
            padding=(0, 0),
            expand=True,
            style="none",
        )

    def _footer(self) -> RenderableType:
        text = Text()
        if self.discovery is not None:
            text.append("Esc", style="bold cyan")
            text.append(" cancel discovery", style="dim")
            text.append("  ·  ")
            text.append("Ctrl+C stop", style="dim")
            return Align.center(text)
        if self.editor is not None and self.editor.active:
            text.append("Enter", style="bold cyan")
            text.append(" save", style="dim")
            text.append("  ·  ")
            text.append("Esc", style="bold cyan")
            text.append(" cancel", style="dim")
            return Align.center(text)
        text.append("↑", style="bold cyan")
        text.append(" ")
        text.append("↓", style="bold cyan")
        text.append(" channel", style="dim")
        text.append("  ·  ")
        text.append("g", style="bold cyan")
        text.append(" ")
        text.append("G", style="bold cyan")
        text.append(" page", style="dim")
        text.append("  ·  ")
        text.append("[", style="bold cyan")
        text.append(" ")
        text.append("]", style="bold cyan")
        text.append(" squelch", style="dim")
        text.append("  ·  ")
        text.append("P", style="bold cyan")
        text.append(" pager", style="dim")
        text.append("  ·  ")
        text.append("n", style="bold cyan")
        text.append(" name", style="dim")
        text.append("  ·  ")
        text.append("d", style="bold cyan")
        text.append(" desc", style="dim")
        text.append("  ·  ")
        text.append("x", style="bold cyan")
        text.append(" remove", style="dim")
        text.append("  ·  ")
        text.append("R", style="bold cyan")
        text.append(" discover", style="dim")
        text.append("  ·  ")
        text.append("Ctrl+C stop", style="dim")
        return Align.center(text)
