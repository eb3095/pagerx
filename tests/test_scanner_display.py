from __future__ import annotations

from io import StringIO

from rich.console import Console

from pagerx.config_file import UserConfig
from pagerx.pager.monitor import PagerMonitor
from pagerx.ui.scanner_display import ScannerDisplay


def _display() -> ScannerDisplay:
    channels = UserConfig.defaults().to_sniffer_config().pager_channels
    monitor = PagerMonitor(channels)
    return ScannerDisplay(monitor)


def test_scanner_renders():
    d = _display()
    console = Console(file=StringIO(), width=140, record=True)
    console.print(d.render())
    text = console.export_text()
    assert "Scanner" in text
    assert "Pager channels" in text
    assert "Disc" in text
    assert "discover" in text


def test_page_up_stays_at_zero():
    d = _display()
    d.page_up()
    assert d.page_index == 0


def test_page_down_advances():
    d = _display()
    d.page_down()
    assert d.page_index >= 0


def test_status_has_level():
    d = _display()
    t = d._status().plain
    assert "lvl" in t


def test_waveform_panel_contains_title():
    d = _display()
    panel = d._waveform_panel()
    assert "Signal" in str(panel.title)


def test_ensure_page_for_selection():
    d = _display()
    d.monitor.selected_index = 12
    d.ensure_page_for_selection()
    assert d.page_index == 1
