from __future__ import annotations

from pagerx.decode.tracker import DecodeTracker
from pagerx.models.message import PagerMessage


def _msg(ts: float, text: str = "x") -> PagerMessage:
    return PagerMessage(
        capcode="1234",
        protocol="POCSAG1200",
        function_bits="1",
        text=text,
        timestamp=ts,
        freq_mhz=929.6125,
    )


def test_tracker_accepts_first_message():
    t = DecodeTracker()
    assert t.ingest(_msg(1.0)) is True


def test_tracker_dedupes_within_window():
    t = DecodeTracker()
    assert t.ingest(_msg(1.0)) is True
    assert t.ingest(_msg(2.0)) is False


def test_tracker_allows_after_window():
    t = DecodeTracker(dedupe_seconds=1.0)
    assert t.ingest(_msg(1.0)) is True
    assert t.ingest(_msg(3.0)) is True


def test_tracker_counts_capcode_hits():
    t = DecodeTracker()
    t.ingest(_msg(1.0, "a"))
    t.ingest(_msg(50.0, "b"))
    assert t.capcode_hits["1234"] == 2


def test_tracker_distinguishes_text():
    t = DecodeTracker()
    assert t.ingest(_msg(1.0, "a"))
    assert t.ingest(_msg(2.0, "b"))
