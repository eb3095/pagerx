from __future__ import annotations

import json

from pagerx.config_file import ConfigStore, UserConfig


def test_defaults_include_channels():
    cfg = UserConfig.defaults()
    assert cfg.pager_channels is not None
    assert len(cfg.pager_channels) >= 7
    assert cfg.discovered_channels == []


def test_store_ensure_writes_missing_file(tmp_path):
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    cfg = store.ensure()
    assert path.exists()
    assert cfg.pager_channels is not None


def test_store_load_rejects_non_object(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    store = ConfigStore(path)
    try:
        store.load()
        assert False, "expected ValueError"
    except ValueError:
        assert True


def test_to_sniffer_config_maps_channels():
    cfg = UserConfig.defaults().to_sniffer_config()
    assert cfg.pager_channels
    assert cfg.pager_channels[0].channel_id
    assert cfg.pager_channels[0].freq_hz > 100_000_000


def test_from_dict_filters_unknown_fields():
    cfg = UserConfig.from_dict({"lna": 32, "unknown": 5})
    assert cfg.lna == 32
    assert not hasattr(cfg, "unknown")
