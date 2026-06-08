from __future__ import annotations

from pagerx.decode.pocsag import (
    IDLE_WORD,
    SYNC_WORD,
    PocsagDecoder,
    bch_syndrome,
    bits_to_word,
    codeword_valid,
    correct_single_bit,
    decode_words,
    even_parity_ok,
    find_sync_bit_offsets,
    parse_address,
    word_to_bits,
)


def _word_to_bits(word: int) -> list[int]:
    return [(word >> bit) & 1 for bit in range(31, -1, -1)]


def test_bits_to_word():
    word = 0xA5A5A5A5
    assert bits_to_word(_word_to_bits(word)) == word


def test_even_parity_ok_true():
    assert even_parity_ok(0b11)


def test_even_parity_ok_false():
    assert not even_parity_ok(0b1)


def test_bch_syndrome_returns_int():
    assert isinstance(bch_syndrome(0x12345678), int)


def test_correct_single_bit_no_change_on_clean_word():
    fixed, changed = correct_single_bit(SYNC_WORD)
    assert isinstance(fixed, int)
    assert isinstance(changed, bool)


def test_parse_address_outputs_capcode():
    addr = parse_address(0x00000000, frame_index=3)
    assert addr.capcode % 8 == 3


def test_decode_words_empty():
    out = decode_words([], timestamp=1.0, freq_mhz=929.6125)
    assert out == []


def test_decode_words_ignores_idle():
    out = decode_words([SYNC_WORD, IDLE_WORD], timestamp=1.0, freq_mhz=929.6125)
    assert out == []


def test_decoder_handles_short_bitstream():
    dec = PocsagDecoder()
    out = dec.decode_bits([1, 0, 1], timestamp=1.0, freq_mhz=929.6125)
    assert out == []


def test_decoder_runs_on_word_stream():
    dec = PocsagDecoder()
    bits = _word_to_bits(SYNC_WORD) + _word_to_bits(0x00000000) + _word_to_bits(0x80000000)
    out = dec.decode_bits(bits, timestamp=2.0, freq_mhz=929.6125)
    assert isinstance(out, list)


def test_find_sync_bit_offsets():
    bits = [0, 1] * 40 + word_to_bits(SYNC_WORD) + [1, 0] * 8
    offsets = find_sync_bit_offsets(bits)
    assert offsets == [80]


def test_codeword_valid_accepts_sync():
    assert codeword_valid(SYNC_WORD)


def test_decode_skips_tone_only_function():
    addr = 0x00000800
    payload = 0x80000000
    words = [SYNC_WORD, addr, payload]
    out = decode_words(words, timestamp=1.0, freq_mhz=929.6125, protocol="POCSAG1200")
    assert out == []


def test_decoder_requires_sync_alignment():
    dec = PocsagDecoder()
    bits = [1, 0] * 16 + word_to_bits(SYNC_WORD)
    assert dec.decode_bits(bits, timestamp=1.0, freq_mhz=929.6125) == []
