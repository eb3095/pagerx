"""Runtime configuration and RF constants for PagerX."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

SAMPLE_RATE = 2_000_000
CHUNK_SAMPLES = 256 * 1024
WAVEFORM_HEIGHT = 7
MAX_RECENT_MESSAGES_STORE = 500
RECENT_MESSAGES_DISPLAY = 12
PAGER_CHANNEL_PAGE_SIZE = 10

HACKRF_BINARY_PATHS = (
    "hackrf_transfer",
    "/opt/homebrew/bin/hackrf_transfer",
    "/usr/local/bin/hackrf_transfer",
)

RTL_SDR_BINARY_PATHS = (
    "rtl_sdr",
    "/opt/homebrew/bin/rtl_sdr",
    "/usr/local/bin/rtl_sdr",
)


@dataclass(frozen=True)
class RadioConfig:
    backend: str = "hackrf"
    lna_gain: int = 24
    vga_gain: int = 40
    amp_enable: bool = True
    tuner_gain: float = 40
    ppm_error: int = 0


DEFAULT_PROTOCOLS: Tuple[str, ...] = ("POCSAG1200", "POCSAG512", "FLEX")


@dataclass(frozen=True)
class PagerChannel:
    channel_id: str
    name: str
    freq_mhz: float
    description: str
    protocols: Tuple[str, ...]
    discovered: bool = False

    @property
    def freq_hz(self) -> int:
        return int(round(self.freq_mhz * 1_000_000))


@dataclass(frozen=True)
class SnifferConfig:
    refresh_hz: float = 2.0
    sound_enabled: bool = True
    radio: RadioConfig = RadioConfig()
    pager_channels: Tuple[PagerChannel, ...] = ()

    @classmethod
    def from_preset(
        cls,
        *,
        refresh_hz: float = 2.0,
        sound_enabled: bool = True,
        lna: int = 24,
        vga: int = 40,
        amp_enable: bool = True,
        backend: str = "hackrf",
        tuner_gain: float = 40,
        ppm_error: int = 0,
        pager_channels: Tuple[PagerChannel, ...] = (),
    ) -> "SnifferConfig":
        return cls(
            refresh_hz=refresh_hz,
            sound_enabled=sound_enabled,
            radio=RadioConfig(
                backend=backend,
                lna_gain=lna,
                vga_gain=vga,
                amp_enable=amp_enable,
                tuner_gain=tuner_gain,
                ppm_error=ppm_error,
            ),
            pager_channels=pager_channels,
        )
