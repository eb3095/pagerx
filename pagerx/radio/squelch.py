"""Simple scanner squelch gate based on RMS threshold."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SquelchGate:
    threshold: float = 0.08
    min_threshold: float = 0.0
    max_threshold: float = 2.0
    step: float = 0.02
    last_rms: float = 0.0
    gate_open: bool = False

    def gate_audio(self, audio: np.ndarray) -> tuple[np.ndarray, float, bool]:
        if audio.size == 0:
            self.last_rms = 0.0
            self.gate_open = False
            return audio, 0.0, False
        self.last_rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
        self.gate_open = self.last_rms >= self.threshold
        level = min(1.0, self.last_rms / max(self.threshold * 2.0, 1e-8))
        if self.gate_open:
            return audio.astype(np.float32), level, True
        return np.zeros_like(audio, dtype=np.float32), level, False

    def up(self) -> float:
        self.threshold = min(self.max_threshold, self.threshold + self.step)
        return self.threshold

    def down(self) -> float:
        self.threshold = max(self.min_threshold, self.threshold - self.step)
        return self.threshold
