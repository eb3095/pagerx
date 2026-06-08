"""Shared full-width terminal bar renderables."""

from __future__ import annotations

from typing import Iterator

from rich.console import Console
from rich.segment import Segment
from rich.text import Text


class FullWidthBar:
    def __init__(self, content: str, style: str = "bold white on blue") -> None:
        self._content = content
        self._style = style

    def __rich_console__(self, console: Console, options) -> Iterator[Segment]:  # noqa: ANN001
        line = Text(self._content, style=self._style, justify="center")
        for row in console.render_lines(line, options, pad=True):
            yield from row
            yield Segment("\x1b[0m")
            yield Segment.line()


class FullWidthProgressBar:
    def __init__(
        self,
        progress: float,
        *,
        fill_style: str = "bold cyan",
        empty_style: str = "dim",
        label_style: str = "bold white",
    ) -> None:
        self._progress = max(0.0, min(1.0, progress))
        self._fill_style = fill_style
        self._empty_style = empty_style
        self._label_style = label_style

    def __rich_console__(self, console: Console, options) -> Iterator[Segment]:  # noqa: ANN001
        width = max(20, options.max_width or console.width)
        label = f" {int(self._progress * 100):3d}%"
        bar_width = max(1, width - len(label))
        filled = int(self._progress * bar_width)
        body = Text()
        body.append("█" * filled, style=self._fill_style)
        body.append("░" * (bar_width - filled), style=self._empty_style)
        body.append(label, style=self._label_style)
        for row in console.render_lines(body, options, pad=False):
            yield from row
            yield Segment.line()
