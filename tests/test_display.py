from __future__ import annotations

from io import StringIO
from unittest.mock import patch

from rich.console import Console

from pagerx.config_file import UserConfig
from pagerx.models.message import PagerMessage
from pagerx.ui.display import PagerDisplay


def _msg(capcode: str, ts: float = 1.0) -> PagerMessage:
    return PagerMessage(
        capcode=capcode,
        protocol="POCSAG1200",
        function_bits="1",
        text="TEST",
        timestamp=ts,
        freq_mhz=929.6125,
    )


def test_push_increases_recent():
    d = PagerDisplay(sound_enabled=False)
    d.push(_msg("1"))
    assert len(d._recent) == 1


def test_push_marks_new_capcode():
    d = PagerDisplay(sound_enabled=False)
    d.push(_msg("1"))
    assert d._recent[-1].is_new_capcode is True


def test_push_existing_capcode_not_new():
    d = PagerDisplay(sound_enabled=False)
    d.push(_msg("1"))
    d.push(_msg("1", 2.0))
    assert d._recent[-1].is_new_capcode is False


def test_discovery_sound_on_new_capcode():
    d = PagerDisplay(sound_enabled=True)
    with patch("pagerx.ui.display.DiscoverySound.play") as play:
        d.push(_msg("1"))
        d.push(_msg("1", 2.0))
        assert play.call_count == 1


def test_render_contains_headers():
    channel = UserConfig.defaults().to_sniffer_config().pager_channels[0]
    d = PagerDisplay(sound_enabled=False)
    renderable = d.render(channel, channel_index=0, channel_count=7)
    console = Console(file=StringIO(), width=120, record=True)
    console.print(renderable)
    text = console.export_text()
    assert "PagerX" in text
    assert "Messages" in text
    assert channel.name in text


def test_recent_panel_waiting_text():
    d = PagerDisplay(sound_enabled=False)
    panel = d._recent_panel()
    console = Console(file=StringIO(), width=120, record=True)
    console.print(panel)
    assert "Waiting for first decode" in console.export_text()
