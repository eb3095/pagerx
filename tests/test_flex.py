from __future__ import annotations

from pagerx.decode.flex import (
    FLEX_SYNC_WORDS,
    FlexDecoder,
    bits_to_words,
    find_sync_index,
    parse_groups,
)


def _word_to_bits(word: int) -> list[int]:
    return [(word >> bit) & 1 for bit in range(31, -1, -1)]


def test_bits_to_words_empty():
    assert bits_to_words([]) == []


def test_find_sync_index_found():
    words = [1, FLEX_SYNC_WORDS[0], 2]
    assert find_sync_index(words) == 1


def test_find_sync_index_missing():
    assert find_sync_index([1, 2, 3]) == -1


def test_parse_groups_pairs_words():
    groups = parse_groups([0x12345678, 0x9ABCDEF0])
    assert len(groups) == 1
    assert groups[0].text.startswith("0x")


def test_flex_decoder_no_sync_returns_empty():
    dec = FlexDecoder()
    assert dec.decode_bits([1] * 64, timestamp=0.0, freq_mhz=931.9375) == []


def test_flex_decoder_decodes_basic_frame():
    dec = FlexDecoder()
    bits = _word_to_bits(FLEX_SYNC_WORDS[0]) + _word_to_bits(0x12345678) + _word_to_bits(0x9ABCDEF0)
    out = dec.decode_bits(bits, timestamp=1.0, freq_mhz=931.9375)
    assert len(out) == 1
    assert out[0].protocol == "FLEX"
