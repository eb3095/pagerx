"""Licensed pager band plans used for discovery surveys."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WidebandPlan:
    name: str
    center_hz: int
    sample_rate: int
    start_mhz: float
    stop_mhz: float
    step_mhz: float = 0.025


@dataclass(frozen=True)
class SweepPlan:
    name: str
    start_mhz: float
    stop_mhz: float
    step_mhz: float = 0.025
    sample_rate: int = 2_000_000


UHF_WIDE_PLAN = WidebandPlan(
    name="uhf_upper",
    center_hz=930_500_000,
    sample_rate=4_000_000,
    start_mhz=929.0125,
    stop_mhz=931.9875,
)

VHF_SWEEP_PLAN = SweepPlan(
    name="vhf_paging",
    start_mhz=152.0,
    stop_mhz=159.975,
)


def channel_centers(start_mhz: float, stop_mhz: float, step_mhz: float) -> list[float]:
    centers: list[float] = []
    freq = start_mhz
    while freq <= stop_mhz + 1e-9:
        centers.append(round(freq, 4))
        freq += step_mhz
    return centers
