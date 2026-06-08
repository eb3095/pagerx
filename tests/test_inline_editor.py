from __future__ import annotations

from pagerx.config import PagerChannel
from pagerx.ui.inline_editor import InlineEditor


def _discovered() -> PagerChannel:
    return PagerChannel(
        channel_id="disc-1",
        name="Found",
        freq_mhz=931.425,
        description="local",
        protocols=("POCSAG1200",),
        discovered=True,
    )


def test_editor_rejects_preset_channel():
    editor = InlineEditor()
    preset = PagerChannel(
        channel_id="preset",
        name="Preset",
        freq_mhz=929.6125,
        description="",
        protocols=("POCSAG1200",),
        discovered=False,
    )
    assert editor.start("name", preset) is False


def test_editor_save_returns_field_and_channel():
    editor = InlineEditor()
    channel = _discovered()
    assert editor.start("name", channel)
    action, value, field, channel_id = editor.handle("char:X")
    assert action == "continue"
    action, value, field, channel_id = editor.handle("save")
    assert action == "save"
    assert field == "name"
    assert channel_id == "disc-1"
    assert value.endswith("X")
    assert not editor.active
