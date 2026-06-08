"""Simple FSK discriminator and slicer for pager signals."""

from __future__ import annotations

import numpy as np

from pagerx.config import SAMPLE_RATE


def samples_per_symbol(baud: int, sample_rate: int = SAMPLE_RATE) -> int:
    return max(1, round(sample_rate / baud))


class FSKDemodulator:
    def __init__(self, samples_per_symbol: int = 20) -> None:
        self.samples_per_symbol = max(1, int(samples_per_symbol))

    @classmethod
    def for_baud(cls, baud: int, sample_rate: int = SAMPLE_RATE) -> "FSKDemodulator":
        return cls(samples_per_symbol(baud, sample_rate))

    def discriminator(self, iq: np.ndarray) -> np.ndarray:
        if iq.size < 2:
            return np.zeros(0, dtype=np.float32)
        x = iq.astype(np.complex64)
        # dphi = angle(x[n] * conj(x[n-1])) -> FM discriminator.
        dphi = np.angle(x[1:] * np.conjugate(x[:-1]))
        return dphi.astype(np.float32)

    def symbols(self, discriminator: np.ndarray) -> np.ndarray:
        if discriminator.size == 0:
            return np.zeros(0, dtype=np.float32)
        spp = self.samples_per_symbol
        count = discriminator.size // spp
        if count == 0:
            return np.zeros(0, dtype=np.float32)
        trimmed = discriminator[: count * spp]
        return trimmed.reshape(count, spp).mean(axis=1).astype(np.float32)

    def bits(self, symbols: np.ndarray) -> list[int]:
        if symbols.size == 0:
            return []
        threshold = float(np.median(symbols))
        return [1 if val > threshold else 0 for val in symbols]

    def demodulate_bits(self, iq: np.ndarray, *, invert: bool = False) -> list[int]:
        bits = self.bits(self.symbols(self.discriminator(iq)))
        if invert:
            return [1 - bit for bit in bits]
        return bits
