"""Incremental in-app discovery that yields to the live UI loop."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

from pagerx.config import RadioConfig
from pagerx.decode.pocsag import POCSAG_PROTOCOL_BAUD
from pagerx.discover.bands import UHF_WIDE_PLAN, channel_centers
from pagerx.discover.survey import _channel_powers, _score_hits
from pagerx.dsp.fsk_demodulator import FSKDemodulator
from pagerx.dsp.iq import IQConverter
from pagerx.dsp.waveform import WaveformScope
from pagerx.pager.channels import discovery_entry
from pagerx.radio.receiver import make_receiver

DiscoveryStatus = Literal["running", "done", "cancelled", "error"]


@dataclass
class DiscoveryUIState:
    message: str = ""
    progress: float = 0.0
    elapsed_s: float = 0.0
    total_s: float = 12.0
    level: float = 0.0
    candidates: int = 0


@dataclass
class DiscoverySession:
    radio: RadioConfig
    dwell_seconds: float = 12.0
    min_score_db: float = 6.0
    waveform: WaveformScope | None = None
    _plan: object = field(default_factory=lambda: UHF_WIDE_PLAN, repr=False)
    _receiver: Any | None = field(default=None, repr=False)
    _chunks: list = field(default_factory=list, repr=False)
    _started_at: float = field(default=0.0, repr=False)
    _deadline: float = field(default=0.0, repr=False)
    _cancelled: bool = field(default=False, repr=False)
    _results: list[dict] = field(default_factory=list, repr=False)
    _error: str | None = field(default=None, repr=False)
    ui: DiscoveryUIState = field(default_factory=DiscoveryUIState)

    @property
    def active(self) -> bool:
        return self._receiver is not None

    def start(self) -> None:
        plan = UHF_WIDE_PLAN
        self._plan = plan
        self._chunks = []
        self._results = []
        self._error = None
        self._cancelled = False
        self._started_at = time.time()
        self._deadline = self._started_at + self.dwell_seconds
        self.ui = DiscoveryUIState(
            message=f"Scanning {plan.start_mhz:.3f}–{plan.stop_mhz:.3f} MHz",
            total_s=self.dwell_seconds,
        )
        self._receiver = make_receiver(
            self.radio,
            freq_hz=plan.center_hz,
            sample_rate=plan.sample_rate,
        )
        self._receiver.start()

    def cancel(self) -> None:
        self._cancelled = True

    def stop(self) -> None:
        self._shutdown()

    def tick(self) -> DiscoveryStatus:
        if not self._receiver:
            return "done"
        if self._cancelled:
            self._shutdown()
            return "cancelled"
        if self._error:
            self._shutdown()
            return "error"

        now = time.time()
        self.ui.elapsed_s = max(0.0, now - self._started_at)
        self.ui.progress = min(1.0, self.ui.elapsed_s / max(self.dwell_seconds, 0.1))
        self.ui.message = (
            f"Scanning UHF {self.ui.elapsed_s:.1f}s / {self.dwell_seconds:.0f}s "
            f"· Esc cancel"
        )

        raw = self._receiver.read_chunk(timeout=0.05)
        if raw:
            iq = IQConverter.from_radio_bytes(raw, self.radio.backend)
            if iq.size:
                self._chunks.append(iq)
                self._feed_waveform(iq)

        if self._receiver.exited:
            self._error = self._receiver.exit_message()
            self._shutdown()
            return "error"

        if now < self._deadline:
            return "running"

        self._analyze()
        self._shutdown()
        return "done"

    def results(self) -> list[dict]:
        return list(self._results)

    def error_message(self) -> str:
        return self._error or "Discovery failed."

    def _feed_waveform(self, iq: np.ndarray) -> None:
        demod = FSKDemodulator.for_baud(POCSAG_PROTOCOL_BAUD["POCSAG1200"])
        disc = demod.discriminator(iq)
        if disc.size == 0:
            return
        self.ui.level = float(np.sqrt(np.mean(np.square(disc))))
        if self.waveform is not None:
            self.waveform.feed(disc)

    def _analyze(self) -> None:
        plan = UHF_WIDE_PLAN
        if not self._chunks:
            self.ui.message = "No IQ captured"
            return
        iq = np.concatenate(self._chunks)
        centers = channel_centers(plan.start_mhz, plan.stop_mhz, plan.step_mhz)
        powers = _channel_powers(iq, plan.sample_rate, plan.center_hz, centers)
        hits = _score_hits(powers, min_score_db=self.min_score_db)
        self.ui.candidates = len(hits)
        self._results = [
            discovery_entry(hit.freq_mhz, score_db=hit.score_db, pocsag_hint=False)
            for hit in hits
        ]
        self.ui.progress = 1.0
        self.ui.message = f"Analysis complete · {len(hits)} candidate(s)"

    def _shutdown(self) -> None:
        if self._receiver:
            self._receiver.stop(fast=True)
            self._receiver = None
