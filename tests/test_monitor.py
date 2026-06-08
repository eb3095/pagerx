from __future__ import annotations

import numpy as np

from pagerx.config_file import UserConfig
from pagerx.pager.monitor import PagerMonitor


def _monitor() -> PagerMonitor:
    return PagerMonitor(UserConfig.defaults().to_sniffer_config().pager_channels)


def test_selected_channel_defaults_first():
    m = _monitor()
    assert m.selected_index == 0


def test_channel_up_moves_to_lower_index():
    m = _monitor()
    m.selected_index = 2
    m.channel_up()
    assert m.selected_index == 1


def test_channel_down_moves_to_higher_index():
    m = _monitor()
    m.channel_down()
    assert m.selected_index == 1


def test_channel_up_not_below_zero():
    m = _monitor()
    m.channel_up()
    assert m.selected_index == 0


def test_process_iq_empty_chunk():
    m = _monitor()
    out = m.process_iq(b"", now=1.0)
    assert out == []


def test_waveform_level_updates():
    m = _monitor()
    samples = (np.ones(2000, dtype=np.int8).tobytes()) * 2
    m.process_iq(samples, now=1.0)
    assert m.level >= 0.0


def test_process_iq_squelched_returns_no_messages():
    m = _monitor()
    m.squelch.threshold = 1.0
    samples = (np.ones(2000, dtype=np.int8).tobytes()) * 2
    assert m.process_iq(samples, now=1.0) == []
