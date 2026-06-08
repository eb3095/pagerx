from __future__ import annotations

from pagerx.discover.session import DiscoverySession


def test_discovery_session_cancel_before_start_is_safe():
    session = DiscoverySession.__new__(DiscoverySession)
    session._receiver = None
    session._cancelled = True
    assert session.tick() == "done"
