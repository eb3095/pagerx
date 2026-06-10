"""HackRF spectrum survey for pager channel discovery."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Iterable

import numpy as np

from pagerx.config import RadioConfig
from pagerx.decode.pocsag import POCSAG_PROTOCOL_BAUD, SYNC_WORD
from pagerx.discover.bands import (
    UHF_WIDE_PLAN,
    VHF_SWEEP_PLAN,
    WidebandPlan,
    SweepPlan,
    channel_centers,
)
from pagerx.dsp.fsk_demodulator import FSKDemodulator
from pagerx.dsp.iq import IQConverter
from pagerx.pager.channels import discovery_entry
from pagerx.radio.receiver import make_receiver


@dataclass(frozen=True)
class ChannelHit:
    freq_mhz: float
    score_db: float
    pocsag_hint: bool = False


def _power_db(values: Iterable[float]) -> float:
    arr = np.asarray(list(values), dtype=np.float64)
    if arr.size == 0:
        return -120.0
    return float(10.0 * np.log10(np.mean(arr) + 1e-12))


def _channel_powers(
    iq: np.ndarray,
    sample_rate: int,
    center_hz: int,
    centers_mhz: list[float],
    *,
    bandwidth_hz: float = 12_500.0,
) -> dict[float, float]:
    if iq.size < 256:
        return {freq: 0.0 for freq in centers_mhz}
    window = np.hanning(iq.size).astype(np.float32)
    spectrum = np.abs(np.fft.fftshift(np.fft.fft(iq * window))) ** 2
    freqs = np.fft.fftshift(np.fft.fftfreq(iq.size, d=1.0 / sample_rate))
    absolute = freqs + center_hz
    powers: dict[float, float] = {}
    for center_mhz in centers_mhz:
        target = center_mhz * 1_000_000.0
        mask = np.abs(absolute - target) <= bandwidth_hz
        if not np.any(mask):
            powers[center_mhz] = 0.0
            continue
        powers[center_mhz] = float(np.mean(spectrum[mask]))
    return powers


def _score_hits(
    powers: dict[float, float],
    *,
    min_score_db: float,
) -> list[ChannelHit]:
    if not powers:
        return []
    values = np.array(list(powers.values()), dtype=np.float64)
    noise = float(np.median(values))
    hits: list[ChannelHit] = []
    for freq_mhz, power in sorted(powers.items()):
        score = 10.0 * np.log10((power + 1e-12) / (noise + 1e-12))
        if score >= min_score_db:
            hits.append(ChannelHit(freq_mhz=freq_mhz, score_db=score))
    hits.sort(key=lambda hit: hit.score_db, reverse=True)
    return hits


def _pocsag_sync_hint(iq: np.ndarray) -> bool:
    bits = FSKDemodulator.for_baud(POCSAG_PROTOCOL_BAUD["POCSAG1200"]).demodulate_bits(iq)
    if len(bits) < 64:
        return False
    for offset in range(0, min(len(bits) - 32, 4096), 1):
        word = 0
        for bit in bits[offset : offset + 32]:
            word = (word << 1) | bit
        if word == SYNC_WORD:
            return True
    return False


class DiscoverySurvey:
    def __init__(
        self,
        radio: RadioConfig,
        *,
        min_score_db: float = 6.0,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        self.radio = radio
        self.min_score_db = min_score_db
        self._progress = progress or (lambda _msg: None)

    def run(self, band: str = "uhf", dwell_seconds: float = 12.0) -> list[dict]:
        band_key = band.lower()
        if band_key == "uhf":
            hits = self._survey_wideband(UHF_WIDE_PLAN, dwell_seconds=dwell_seconds)
        elif band_key == "vhf":
            hits = self._survey_sweep(VHF_SWEEP_PLAN, dwell_seconds=dwell_seconds)
        elif band_key == "all":
            hits = self._survey_wideband(UHF_WIDE_PLAN, dwell_seconds=dwell_seconds)
            hits.extend(self._survey_sweep(VHF_SWEEP_PLAN, dwell_seconds=dwell_seconds))
            hits.sort(key=lambda hit: hit.score_db, reverse=True)
        else:
            raise ValueError(f"Unknown discovery band: {band}")
        return [
            discovery_entry(
                hit.freq_mhz,
                score_db=hit.score_db,
                pocsag_hint=hit.pocsag_hint,
            )
            for hit in hits
        ]

    def _collect_iq(
        self,
        receiver: Any,
        dwell_seconds: float,
    ) -> np.ndarray:
        deadline = time.time() + dwell_seconds
        chunks: list[np.ndarray] = []
        while time.time() < deadline:
            raw = receiver.read_chunk(timeout=0.1)
            if not raw:
                if receiver.exited:
                    raise RuntimeError(receiver.exit_message())
                continue
            chunk = IQConverter.from_radio_bytes(raw, self.radio.backend)
            if chunk.size:
                chunks.append(chunk)
        if not chunks:
            return np.array([], dtype=np.complex64)
        return np.concatenate(chunks)

    def _survey_wideband(self, plan: WidebandPlan, *, dwell_seconds: float) -> list[ChannelHit]:
        self._progress(f"Surveying {plan.name} ({plan.start_mhz:.3f}-{plan.stop_mhz:.3f} MHz)…")
        receiver = make_receiver(
            self.radio,
            freq_hz=plan.center_hz,
            sample_rate=plan.sample_rate,
        )
        receiver.start()
        try:
            iq = self._collect_iq(receiver, dwell_seconds)
        finally:
            receiver.stop()
        centers = channel_centers(plan.start_mhz, plan.stop_mhz, plan.step_mhz)
        powers = _channel_powers(
            iq,
            plan.sample_rate,
            plan.center_hz,
            centers,
        )
        hits = _score_hits(powers, min_score_db=self.min_score_db)
        return self._annotate_top_hits(hits[:12], receiver_freq_hz=plan.center_hz)

    def _survey_sweep(self, plan: SweepPlan, *, dwell_seconds: float) -> list[ChannelHit]:
        self._progress(f"Surveying {plan.name} ({plan.start_mhz:.3f}-{plan.stop_mhz:.3f} MHz)…")
        centers = channel_centers(plan.start_mhz, plan.stop_mhz, plan.step_mhz)
        per_channel = max(0.05, dwell_seconds / max(len(centers), 1))
        powers: dict[float, float] = {}
        receiver = make_receiver(
            self.radio,
            freq_hz=int(round(centers[0] * 1_000_000)),
            sample_rate=plan.sample_rate,
        )
        receiver.start()
        try:
            for center_mhz in centers:
                receiver.set_frequency(int(round(center_mhz * 1_000_000)))
                iq = self._collect_iq(receiver, per_channel)
                if iq.size == 0:
                    powers[center_mhz] = 0.0
                    continue
                channel_power = _channel_powers(
                    iq,
                    plan.sample_rate,
                    int(round(center_mhz * 1_000_000)),
                    [center_mhz],
                )
                powers[center_mhz] = channel_power[center_mhz]
        finally:
            receiver.stop()
        return _score_hits(powers, min_score_db=self.min_score_db)

    def _annotate_top_hits(
        self,
        hits: list[ChannelHit],
        *,
        receiver_freq_hz: int,
    ) -> list[ChannelHit]:
        if not hits:
            return hits
        receiver = make_receiver(self.radio, freq_hz=receiver_freq_hz)
        receiver.start()
        try:
            annotated: list[ChannelHit] = []
            for hit in hits[:6]:
                receiver.set_frequency(int(round(hit.freq_mhz * 1_000_000)))
                iq = self._collect_iq(receiver, 0.35)
                annotated.append(
                    ChannelHit(
                        freq_mhz=hit.freq_mhz,
                        score_db=hit.score_db,
                        pocsag_hint=_pocsag_sync_hint(iq),
                    )
                )
            annotated.extend(hit for hit in hits[6:])
            return annotated
        finally:
            receiver.stop()
