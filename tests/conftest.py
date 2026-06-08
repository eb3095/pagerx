from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _redirect_pagerx_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("PAGERX_LOG_DIR", str(tmp_path / "logs"))
