"""Message de-duplication and capcode activity tracking."""

from __future__ import annotations

import hashlib
from collections import deque
from dataclasses import dataclass, field
from typing import Deque

from pagerx.models.message import PagerMessage


@dataclass
class DecodeTracker:
    dedupe_seconds: float = 20.0
    _recent: dict[str, float] = field(default_factory=dict, init=False)
    _order: Deque[tuple[str, float]] = field(default_factory=deque, init=False)
    capcode_hits: dict[str, int] = field(default_factory=dict, init=False)

    def _fingerprint(self, msg: PagerMessage) -> str:
        key = f"{msg.protocol}|{msg.capcode}|{msg.function_bits}|{msg.text}"
        return hashlib.sha1(key.encode("utf-8")).hexdigest()

    def _expire(self, now: float) -> None:
        while self._order and (now - self._order[0][1]) > self.dedupe_seconds:
            key, ts = self._order.popleft()
            if self._recent.get(key) == ts:
                self._recent.pop(key, None)

    def ingest(self, message: PagerMessage) -> bool:
        self._expire(message.timestamp)
        key = self._fingerprint(message)
        if key in self._recent:
            return False
        self._recent[key] = message.timestamp
        self._order.append((key, message.timestamp))
        self.capcode_hits[message.capcode] = self.capcode_hits.get(message.capcode, 0) + 1
        return True
