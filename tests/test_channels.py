from __future__ import annotations

from pagerx.config import PagerChannel
from pagerx.config_file import UserConfig
from pagerx.pager.channels import (
    append_discovered_entries,
    channel_from_dict,
    merge_channel_lists,
    update_channel_entry,
)


def test_merge_puts_discovered_after_presets():
    preset = {"id": "a", "name": "A", "freq_mhz": 929.6125, "description": "", "protocols": []}
    discovered = {
        "id": "disc-b",
        "name": "B",
        "freq_mhz": 931.1250,
        "description": "found",
        "protocols": ["POCSAG1200"],
    }
    merged = merge_channel_lists([preset], [discovered])
    assert len(merged) == 2
    assert merged[0].discovered is False
    assert merged[1].discovered is True


def test_merge_skips_discovered_duplicates_of_preset_freq():
    preset = {"id": "a", "name": "A", "freq_mhz": 929.6125, "description": "", "protocols": []}
    discovered = {
        "id": "disc-a",
        "name": "Dup",
        "freq_mhz": 929.6125,
        "description": "found",
        "protocols": ["POCSAG1200"],
    }
    merged = merge_channel_lists([preset], [discovered])
    assert len(merged) == 1
    assert merged[0].discovered is False


def test_user_config_includes_discovered_section():
    cfg = UserConfig.defaults()
    assert cfg.discovered_channels == []


def test_update_channel_entry_by_id():
    entries = [{"id": "x", "name": "Old", "freq_mhz": 929.6125, "description": "d", "protocols": []}]
    channel = channel_from_dict(entries[0], discovered=True)
    assert update_channel_entry(entries, channel, name="New", description="updated")
    assert entries[0]["name"] == "New"
    assert entries[0]["description"] == "updated"


def test_append_discovered_entries_dedupes():
    existing = [{"id": "a", "freq_mhz": 929.6125, "name": "A", "description": "", "protocols": []}]
    new = [
        {"id": "b", "freq_mhz": 931.1250, "name": "B", "description": "", "protocols": []},
        {"id": "c", "freq_mhz": 931.1250, "name": "B2", "description": "", "protocols": []},
    ]
    added = append_discovered_entries(existing, new, preset_freqs=[929.6125])
    assert len(added) == 1
    assert added[0]["freq_mhz"] == 931.1250


def test_channel_from_dict_marks_discovered_flag():
    ch = channel_from_dict({"id": "d", "name": "D", "freq_mhz": 152.0, "description": ""}, discovered=True)
    assert isinstance(ch, PagerChannel)
    assert ch.discovered is True
