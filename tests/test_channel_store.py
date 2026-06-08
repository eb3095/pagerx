from __future__ import annotations

from pagerx.app.channel_store import ChannelStore
from pagerx.config_file import ConfigStore, UserConfig


def test_channel_store_merge_discovery(tmp_path):
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    store.write(UserConfig.defaults())
    channel_store = ChannelStore(store)
    added = channel_store.merge_discovery_results(
        [
            {
                "id": "disc-931-4250",
                "name": "931.4250 MHz",
                "freq_mhz": 931.4250,
                "description": "Discovered carrier (+8.0 dB)",
                "protocols": ["POCSAG1200", "POCSAG512", "FLEX"],
            }
        ]
    )
    assert added == 1
    merged = channel_store.merged_channels()
    assert any(ch.discovered and ch.freq_mhz == 931.4250 for ch in merged)


def test_channel_store_rejects_preset_remove_and_edit(tmp_path):
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    store.write(UserConfig.defaults())
    channel_store = ChannelStore(store)
    preset = channel_store.merged_channels()[0]
    assert preset.discovered is False
    assert channel_store.remove_selected(preset) is False
    assert channel_store.update_selected(preset, name="Nope") is False


def test_channel_store_update_and_remove(tmp_path):
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    user = UserConfig.defaults()
    user.discovered_channels = [
        {
            "id": "disc-test",
            "name": "Test",
            "freq_mhz": 931.2,
            "description": "old",
            "protocols": ["POCSAG1200"],
        }
    ]
    store.write(user)
    channel_store = ChannelStore(store)
    channel = next(ch for ch in channel_store.merged_channels() if ch.discovered)
    assert channel_store.update_selected(channel, name="Renamed", description="new desc")
    channel_store.reload()
    updated = next(ch for ch in channel_store.merged_channels() if ch.discovered)
    assert updated.name == "Renamed"
    assert updated.description == "new desc"
    assert channel_store.remove_selected(updated)
    channel_store.reload()
    assert not any(ch.discovered for ch in channel_store.merged_channels())
