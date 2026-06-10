"""Persistent user configuration at ~/.config/pagerx/config.json."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Optional

from pagerx.config import SnifferConfig
from pagerx.pager.channels import merge_channel_lists

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "pagerx"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"

DEFAULT_PAGER_CHANNELS = [
    {
        "id": "us-929-6125",
        "name": "US Paging A",
        "freq_mhz": 929.6125,
        "description": "Common nationwide paging carrier",
        "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
    },
    {
        "id": "us-931-9375",
        "name": "US Paging B",
        "freq_mhz": 931.9375,
        "description": "Common regional paging carrier",
        "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
    },
    {
        "id": "us-929-9875",
        "name": "US Paging C",
        "freq_mhz": 929.9875,
        "description": "Common regional paging carrier",
        "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
    },
    {
        "id": "us-930-4125",
        "name": "US Paging D",
        "freq_mhz": 930.4125,
        "description": "Common metro paging carrier",
        "protocols": ["POCSAG1200", "POCSAG2400", "FLEX"],
    },
    {
        "id": "us-931-1250",
        "name": "US Paging E",
        "freq_mhz": 931.1250,
        "description": "Common metro paging carrier",
        "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
    },
    {
        "id": "us-931-3125",
        "name": "US Paging F",
        "freq_mhz": 931.3125,
        "description": "Common metro paging carrier",
        "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
    },
    {
        "id": "vhf-152-0075",
        "name": "VHF Paging Example",
        "freq_mhz": 152.0075,
        "description": "Example VHF paging carrier",
        "protocols": ["POCSAG1200"],
    },
]


@dataclass
class UserConfig:
    lna: int = 24
    vga: int = 40
    amp_enable: bool = True
    backend: str = "auto"
    tuner_gain: float = 40
    ppm_error: int = 0
    sound_enabled: bool = True
    refresh_hz: float = 2.0
    show_banner: bool = True
    replay_file: Optional[str] = None
    pager_channels: list[dict[str, Any]] | None = None
    discovered_channels: list[dict[str, Any]] | None = None

    @classmethod
    def defaults(cls) -> "UserConfig":
        return cls(
            pager_channels=[dict(ch) for ch in DEFAULT_PAGER_CHANNELS],
            discovered_channels=[],
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UserConfig":
        known = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_sniffer_config(self) -> SnifferConfig:
        channels = merge_channel_lists(
            self.pager_channels or DEFAULT_PAGER_CHANNELS,
            self.discovered_channels,
        )
        from pagerx.radio.backends import resolve_backend

        return SnifferConfig.from_preset(
            refresh_hz=self.refresh_hz,
            sound_enabled=self.sound_enabled,
            lna=self.lna,
            vga=self.vga,
            amp_enable=self.amp_enable,
            backend=resolve_backend(self.backend),
            tuner_gain=self.tuner_gain,
            ppm_error=self.ppm_error,
            pager_channels=tuple(channels),
        )


class ConfigStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or DEFAULT_CONFIG_PATH

    def ensure(self) -> UserConfig:
        if not self.path.exists():
            self.write(UserConfig.defaults())
        return self.load()

    def load(self) -> UserConfig:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"Config must be a JSON object: {self.path}")
        return UserConfig.from_dict(raw)

    def write(self, config: UserConfig) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(config.to_dict(), indent=2, sort_keys=True)
        self.path.write_text(payload + "\n", encoding="utf-8")
