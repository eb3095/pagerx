"""Mutable channel list backed by pagerx config.json."""

from __future__ import annotations

from pagerx.config import PagerChannel, SnifferConfig
from pagerx.config_file import ConfigStore, UserConfig
from pagerx.pager.channels import (
    append_discovered_entries,
    channel_from_dict,
    channel_to_dict,
    discovery_entry,
    merge_channel_lists,
    remove_channel_entry,
    update_channel_entry,
)


class ChannelStore:
    def __init__(self, store: ConfigStore) -> None:
        self.store = store
        self.user = store.load()

    def reload(self) -> None:
        self.user = self.store.load()

    def merged_channels(self) -> tuple[PagerChannel, ...]:
        return merge_channel_lists(self.user.pager_channels, self.user.discovered_channels)

    def to_sniffer_config(self) -> SnifferConfig:
        base = self.user.to_sniffer_config()
        return SnifferConfig(
            refresh_hz=base.refresh_hz,
            sound_enabled=base.sound_enabled,
            radio=base.radio,
            pager_channels=self.merged_channels(),
        )

    def _preset_freqs(self) -> set[float]:
        return {
            round(float(raw["freq_mhz"]), 4)
            for raw in (self.user.pager_channels or [])
        }

    def _entries_for(self, channel: PagerChannel) -> list[dict]:
        if channel.discovered:
            return self._discovered_entries()
        return self._pager_entries()

    def _pager_entries(self) -> list[dict]:
        if self.user.pager_channels is None:
            self.user.pager_channels = []
        return self.user.pager_channels

    def _discovered_entries(self) -> list[dict]:
        if self.user.discovered_channels is None:
            self.user.discovered_channels = []
        return self.user.discovered_channels

    def save(self) -> None:
        self.store.write(self.user)

    def update_selected(
        self,
        channel: PagerChannel,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> bool:
        if not channel.discovered:
            return False
        entries = self._discovered_entries()
        if not update_channel_entry(entries, channel, name=name, description=description):
            return False
        self.save()
        return True

    def remove_selected(self, channel: PagerChannel) -> bool:
        if not channel.discovered:
            return False
        entries = self._discovered_entries()
        if not remove_channel_entry(entries, channel):
            return False
        self.save()
        return True

    def add_discovered_manual(
        self,
        freq_mhz: float,
        *,
        name: str,
        description: str,
    ) -> PagerChannel | None:
        freq = round(freq_mhz, 4)
        if freq in self._preset_freqs():
            return None
        entries = self._discovered_entries()
        for raw in entries:
            if round(float(raw["freq_mhz"]), 4) == freq:
                return channel_from_dict(raw, discovered=True)
        entry = discovery_entry(freq, score_db=0.0)
        entry["name"] = name
        entry["description"] = description
        entries.append(entry)
        self.save()
        return channel_from_dict(entry, discovered=True)

    def merge_discovery_results(self, discovered: list[dict]) -> int:
        entries = self._discovered_entries()
        added = append_discovered_entries(entries, discovered, preset_freqs=self._preset_freqs())
        if not added:
            return 0
        entries.extend(added)
        self.save()
        return len(added)
