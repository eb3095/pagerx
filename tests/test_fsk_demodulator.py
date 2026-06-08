from __future__ import annotations

import numpy as np

from pagerx.config import SAMPLE_RATE
from pagerx.dsp.fsk_demodulator import FSKDemodulator, samples_per_symbol


def test_discriminator_empty():
    d = FSKDemodulator()
    out = d.discriminator(np.array([], dtype=np.complex64))
    assert out.size == 0


def test_discriminator_has_expected_length():
    d = FSKDemodulator()
    iq = np.exp(1j * np.linspace(0, 2.0, 100)).astype(np.complex64)
    out = d.discriminator(iq)
    assert out.size == 99


def test_symbols_downsample():
    d = FSKDemodulator(samples_per_symbol=5)
    disc = np.arange(50, dtype=np.float32)
    syms = d.symbols(disc)
    assert syms.size == 10


def test_bits_slices_around_median():
    d = FSKDemodulator()
    bits = d.bits(np.array([-1.0, 1.0], dtype=np.float32))
    assert bits == [0, 1]


def test_demodulate_bits_round_trip_shape():
    d = FSKDemodulator(samples_per_symbol=2)
    iq = (np.random.randn(128) + 1j * np.random.randn(128)).astype(np.complex64)
    bits = d.demodulate_bits(iq)
    assert len(bits) > 0


def test_samples_per_symbol_pocsag_1200():
    assert samples_per_symbol(1200, SAMPLE_RATE) == 1667


def test_for_baud_sets_symbol_rate():
    demod = FSKDemodulator.for_baud(512)
    assert demod.samples_per_symbol == samples_per_symbol(512)
