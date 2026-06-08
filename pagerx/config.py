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


@dataclass(frozen=True)
class RadioConfig:
    lna_gain: int = 24
    vga_gain: int = 40
    amp_enable: bool = True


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
