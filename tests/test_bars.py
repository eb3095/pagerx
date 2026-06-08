from __future__ import annotations

from io import StringIO

from rich.console import Console

from pagerx.ui.bars import FullWidthProgressBar


def test_progress_bar_uses_available_width():
    console = Console(file=StringIO(), width=80, record=True)
    console.print(FullWidthProgressBar(0.5))
    text = console.export_text()
    assert "50%" in text
    assert "█" in text
    assert "░" in text
    # bar + label should span most of the line (not a tiny fixed chunk).
    assert len(text.strip()) >= 70
