"""Pager message model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PagerMessage:
    capcode: str
    protocol: str
    function_bits: str
    text: str
    timestamp: float
    freq_mhz: float
    error_corrected: bool = False
