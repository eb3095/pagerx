from __future__ import annotations

from pagerx.config import RadioConfig
from pagerx.radio.hackrf import HackRFReceiver
from pagerx.radio.rtlsdr import RtlSdrReceiver


def make_receiver(
    config: RadioConfig,
    *,
    freq_hz: int,
    sample_rate: int | None = None,
):
    backend = (config.backend or "hackrf").strip().lower()
    kwargs = {"freq_hz": freq_hz}
    if sample_rate is not None:
        kwargs["sample_rate"] = sample_rate
    if backend in {"rtl", "rtlsdr", "rtl-sdr"}:
        return RtlSdrReceiver(config, **kwargs)
    return HackRFReceiver(config, **kwargs)
