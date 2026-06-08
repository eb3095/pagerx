from __future__ import annotations

import numpy as np

from pagerx.discover.survey import _channel_powers, _score_hits


def test_channel_powers_finds_offset_tone():
    sample_rate = 2_000_000
    center_hz = 930_000_000
    offset_hz = -387_500.0
    duration = 0.05
    n = int(sample_rate * duration)
    t = np.arange(n, dtype=np.float64) / sample_rate
    tone = np.exp(2j * np.pi * offset_hz * t).astype(np.complex64)
    noise = (np.random.randn(n) + 1j * np.random.randn(n)).astype(np.complex64) * 0.01
    iq = tone * 5.0 + noise
    powers = _channel_powers(
        iq,
        sample_rate,
        center_hz,
        [929.6125, 931.1250],
    )
    assert powers[929.6125] > powers[931.1250]


def test_score_hits_returns_strong_bins():
    powers = {929.6125: 10.0, 929.6375: 0.5, 931.1250: 0.4}
    hits = _score_hits(powers, min_score_db=6.0)
    assert hits
    assert hits[0].freq_mhz == 929.6125
    assert hits[0].score_db >= 6.0
