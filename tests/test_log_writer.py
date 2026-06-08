from __future__ import annotations

from pathlib import Path

from pagerx.log_writer import LogWriter, default_log_dir
from pagerx.models.message import PagerMessage


def _msg(proto: str) -> PagerMessage:
    return PagerMessage(
        capcode="1001",
        protocol=proto,
        function_bits="2",
        text="HELLO",
        timestamp=123.0,
        freq_mhz=929.6125,
    )


def test_default_log_dir_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("PAGERX_LOG_DIR", str(tmp_path / "logs"))
    assert default_log_dir() == Path(tmp_path / "logs")


def test_log_writer_writes_pocsag(tmp_path):
    w = LogWriter(tmp_path)
    w.log_message(_msg("POCSAG1200"))
    w.close()
    assert (tmp_path / "pocsag.log").exists()


def test_log_writer_writes_flex(tmp_path):
    w = LogWriter(tmp_path)
    w.log_message(_msg("FLEX"))
    w.close()
    assert (tmp_path / "flex.log").exists()


def test_log_writer_sanitizes_newlines(tmp_path):
    w = LogWriter(tmp_path)
    dirty = PagerMessage("1", "FLEX", "-", "A\nB\rC", 1.0, 930.0)
    w.log_message(dirty)
    w.close()
    text = (tmp_path / "flex.log").read_text(encoding="utf-8")
    assert "\n" in text
    assert "A B C" in text
