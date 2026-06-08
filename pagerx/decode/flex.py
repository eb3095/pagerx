"""Lightweight FLEX frame parser."""

from __future__ import annotations

from dataclasses import dataclass

from pagerx.models.message import PagerMessage

FLEX_SYNC_WORDS = (0xAAAA5555, 0x5555AAAA)


@dataclass(frozen=True)
class FlexWordGroup:
    ric: int
    function: int
    text: str


def bits_to_words(bits: list[int]) -> list[int]:
    words: list[int] = []
    for idx in range(0, len(bits) - 31, 32):
        value = 0
        for bit in bits[idx : idx + 32]:
            value = (value << 1) | bit
        words.append(value)
    return words


def find_sync_index(words: list[int]) -> int:
    for idx, word in enumerate(words):
        if word in FLEX_SYNC_WORDS:
            return idx
    return -1


def parse_groups(words: list[int]) -> list[FlexWordGroup]:
    groups: list[FlexWordGroup] = []
    for idx in range(0, len(words), 2):
        if idx + 1 >= len(words):
            break
        a = words[idx]
        b = words[idx + 1]
        ric = (a >> 11) & 0x1FFFF
        function = (a >> 9) & 0x3
        payload = b & 0x1FFFFF
        text = f"0x{payload:06X}"
        groups.append(FlexWordGroup(ric=ric, function=function, text=text))
    return groups


class FlexDecoder:
    def decode_bits(self, bits: list[int], *, timestamp: float, freq_mhz: float) -> list[PagerMessage]:
        words = bits_to_words(bits)
        sync = find_sync_index(words)
        if sync < 0:
            return []
        data = words[sync + 1 :]
        out: list[PagerMessage] = []
        for group in parse_groups(data):
            out.append(
                PagerMessage(
                    capcode=str(group.ric),
                    protocol="FLEX",
                    function_bits=str(group.function),
                    text=group.text,
                    timestamp=timestamp,
                    freq_mhz=freq_mhz,
                )
            )
        return out
