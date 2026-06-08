from __future__ import annotations

from unittest.mock import patch

from pagerx.ui.keyboard import _decode_key, drain_keys, poll_key


def test_decode_dashboard_keys():
    assert _decode_key("P") == "dashboard_pager"
    assert _decode_key("S") == "dashboard_scanner"


def test_decode_page_keys():
    assert _decode_key("g") == "first"
    assert _decode_key("G") == "last"


def test_decode_squelch_keys():
    assert _decode_key("[") == "squelch_down"
    assert _decode_key("]") == "squelch_up"
    assert _decode_key("/") == "squelch_up"


def test_decode_arrow_keys():
    assert _decode_key("\x1b[A") == "channel_up"
    assert _decode_key("\x1b[B") == "channel_down"


def test_decode_quit_keys():
    assert _decode_key("\x03") == "quit"
    assert _decode_key("\x04") == "quit"


def test_decode_channel_editor_keys():
    assert _decode_key("n") == "edit_name"
    assert _decode_key("d") == "edit_description"
    assert _decode_key("x") == "channel_remove"
    assert _decode_key("R") == "run_discovery"
    assert _decode_key("\x1b") == "cancel"


def test_decode_ignores_unknown():
    assert _decode_key("z") is None


def test_poll_key_reads_escape_sequence():
    with patch("pagerx.ui.keyboard.sys.stdin.isatty", return_value=True):
        with patch("pagerx.ui.keyboard.select.select", return_value=([object()], [], [])):
            with patch("pagerx.ui.keyboard._read_available", return_value="\x1b[A"):
                assert poll_key() == "channel_up"


def test_drain_keys_returns_empty_when_no_input():
    with patch("pagerx.ui.keyboard.sys.stdin.isatty", return_value=True):
        with patch("pagerx.ui.keyboard.select.select", return_value=([], [], [])):
            assert drain_keys() == []
