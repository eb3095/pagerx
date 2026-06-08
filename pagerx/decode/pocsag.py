"""POCSAG decode helpers (pure Python)."""

from __future__ import annotations

from dataclasses import dataclass

from pagerx.models.message import PagerMessage

SYNC_WORD = 0x7CD215D8
IDLE_WORD = 0x7A89C197
_BCH_POLY = 0xED200000  # x^10 + x^9 + x^8 + x^6 + x^5 + x^3 + 1 aligned to bit 31

POCSAG_PROTOCOL_BAUD = {
    "POCSAG512": 512,
    "POCSAG1200": 1200,
    "POCSAG2400": 2400,
}

NUMERIC_MAP = {
    0x0: "0",
    0x1: "1",
    0x2: "2",
    0x3: "3",
    0x4: "4",
    0x5: "5",
    0x6: "6",
    0x7: "7",
    0x8: "8",
    0x9: "9",
    0xA: " ",
    0xB: "-",
    0xC: ")",
    0xD: "(",
    0xE: "/",
    0xF: "U",
}


@dataclass(frozen=True)
class PocsagAddress:
    capcode: int
    function_bits: int


def word_to_bits(word: int) -> list[int]:
    return [(word >> bit) & 1 for bit in range(31, -1, -1)]


def bits_to_word(bits: list[int]) -> int:
    value = 0
    for bit in bits[:32]:
        value = (value << 1) | (1 if bit else 0)
    return value


def even_parity_ok(word: int) -> bool:
    return (word.bit_count() % 2) == 0


def bch_syndrome(word: int) -> int:
    reg = word & 0xFFFFFFFF
    for bit in range(32):
        if reg & (1 << (31 - bit)):
            reg ^= _BCH_POLY >> bit
    return reg & 0x3FF


def correct_single_bit(word: int) -> tuple[int, bool]:
    if bch_syndrome(word) == 0 and even_parity_ok(word):
        return word, False
    for idx in range(32):
        cand = word ^ (1 << idx)
        if bch_syndrome(cand) == 0 and even_parity_ok(cand):
            return cand, True
    return word, False


def codeword_valid(word: int) -> bool:
    fixed, _ = correct_single_bit(word)
    return bch_syndrome(fixed) == 0 and even_parity_ok(fixed)


def find_sync_bit_offsets(bits: list[int]) -> list[int]:
    sync_bits = word_to_bits(SYNC_WORD)
    width = len(sync_bits)
    offsets: list[int] = []
    for start in range(0, len(bits) - width + 1):
        if bits[start : start + width] == sync_bits:
            offsets.append(start)
    return offsets


def parse_address(word: int, frame_index: int) -> PocsagAddress:
    addr_field = (word >> 13) & 0x3FFFF
    function_bits = (word >> 11) & 0x3
    capcode = (addr_field << 3) | (frame_index & 0x7)
    return PocsagAddress(capcode=capcode, function_bits=function_bits)


def _decode_alpha(payload_bits: list[int]) -> str:
    chars: list[str] = []
    for idx in range(0, len(payload_bits) - 6, 7):
        val = 0
        for bit in payload_bits[idx : idx + 7]:
            val = (val << 1) | bit
        if val == 0:
            continue
        if 32 <= val <= 126:
            chars.append(chr(val))
        else:
            chars.append("?")
    return "".join(chars).strip()


def _decode_numeric(payload_bits: list[int]) -> str:
    chars: list[str] = []
    for idx in range(0, len(payload_bits) - 3, 4):
        val = 0
        for bit in payload_bits[idx : idx + 4]:
            val = (val << 1) | bit
        chars.append(NUMERIC_MAP.get(val, "U"))
    text = "".join(chars).strip()
    if not text or text.count("U") > len(text) // 2:
        return ""
    return text


def _message_text(function_bits: int, payload: list[int]) -> str:
    if function_bits in (1, 2):
        return ""
    if function_bits == 0:
        return _decode_numeric(payload)
    if function_bits == 3:
        return _decode_alpha(payload)
    return ""


def decode_words(
    words: list[int],
    *,
    timestamp: float,
    freq_mhz: float,
    protocol: str = "POCSAG1200",
) -> list[PagerMessage]:
    out: list[PagerMessage] = []
    current_addr: PocsagAddress | None = None
    payload: list[int] = []
    corrected = False
    frame = 0

    def flush() -> None:
        nonlocal payload, corrected
        if current_addr is None or not payload:
            payload = []
            corrected = False
            return
        text = _message_text(current_addr.function_bits, payload)
        if not text:
            payload = []
            corrected = False
            return
        out.append(
            PagerMessage(
                capcode=str(current_addr.capcode),
                protocol=protocol,
                function_bits=str(current_addr.function_bits),
                text=text,
                timestamp=timestamp,
                freq_mhz=freq_mhz,
                error_corrected=corrected,
            )
        )
        payload = []
        corrected = False

    for raw in words:
        if raw == SYNC_WORD or raw == IDLE_WORD:
            flush()
            current_addr = None
            continue
        fixed, was_corrected = correct_single_bit(raw)
        if not codeword_valid(fixed):
            flush()
            current_addr = None
            continue
        corrected = corrected or was_corrected
        if (fixed >> 31) & 0x1 == 0:
            flush()
            current_addr = parse_address(fixed, frame_index=frame % 8)
        else:
            if current_addr is not None:
                payload.extend([(fixed >> bit) & 1 for bit in range(30, 10, -1)])
        frame += 1
    flush()
    return out


class PocsagDecoder:
    def decode_bits(
        self,
        bits: list[int],
        *,
        timestamp: float,
        freq_mhz: float,
        protocol: str = "POCSAG1200",
    ) -> list[PagerMessage]:
        if not bits:
            return []
        results: list[PagerMessage] = []
        seen: set[tuple[str, str, str]] = set()
        for invert in (False, True):
            stream = bits if not invert else [1 - bit for bit in bits]
            for offset in find_sync_bit_offsets(stream):
                frame_bits = stream[offset + 32 :]
                words = []
                for idx in range(0, len(frame_bits) - 31, 32):
                    words.append(bits_to_word(frame_bits[idx : idx + 32]))
                if not words:
                    continue
                decoded = decode_words(
                    words[:128],
                    timestamp=timestamp,
                    freq_mhz=freq_mhz,
                    protocol=protocol,
                )
                for msg in decoded:
                    key = (msg.capcode, msg.text, msg.function_bits)
                    if key in seen:
                        continue
                    seen.add(key)
                    results.append(msg)
        return results
