from __future__ import annotations

from pagerx.app.sniffer import PagerXSniffer
from pagerx.config_file import UserConfig


def _sniffer() -> PagerXSniffer:
    return PagerXSniffer(UserConfig.defaults().to_sniffer_config())


def test_dashboard_default_is_pager():
    s = _sniffer()
    assert s.dashboard == "pager"


def test_set_dashboard_scanner():
    s = _sniffer()
    s.set_dashboard("scanner")
    assert s.dashboard == "scanner"


def test_channel_retune_on_down():
    s = _sniffer()
    start = s.receiver.freq_hz
    s.monitor.channel_down()
    s._retune_selected_channel()
    assert s.receiver.freq_hz != start


def test_channel_up_moves_to_lower_index():
    s = _sniffer()
    s.monitor.selected_index = 2
    s.monitor.channel_up()
    assert s.monitor.selected_index == 1
