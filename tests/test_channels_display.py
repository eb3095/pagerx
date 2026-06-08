from __future__ import annotations

from io import StringIO

from rich.console import Console

from pagerx.config import PagerChannel
from pagerx.pager.monitor import PagerMonitor
from pagerx.ui.scanner_display import ScannerDisplay


def test_scanner_shows_discovered_column_and_edit_footer():
    channels = (
        PagerChannel(
            channel_id="preset",
            name="Preset",
            freq_mhz=929.6125,
            description="preset",
            protocols=("POCSAG1200",),
            discovered=False,
        ),
        PagerChannel(
            channel_id="disc",
            name="Found",
            freq_mhz=931.4250,
            description="found",
            protocols=("POCSAG1200",),
            discovered=True,
        ),
    )
    display = ScannerDisplay(PagerMonitor(channels))
    display.set_status("Added 1 discovered channel(s)")
    console = Console(file=StringIO(), width=180, record=True)
    console.print(display.render())
    text = console.export_text()
    assert "Disc" in text
    assert "yes" in text
    assert "discover" in text
    assert " name" in text
    assert " desc" in text
    assert "remove" in text
    assert "Added 1 discovered channel(s)" in text
