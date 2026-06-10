"""Pager protocol monitor that demods IQ and runs decoders."""

from __future__ import annotations

import numpy as np

from pagerx.config import PagerChannel
from pagerx.decode.flex import FlexDecoder
from pagerx.decode.pocsag import POCSAG_PROTOCOL_BAUD, PocsagDecoder
from pagerx.dsp.fsk_demodulator import FSKDemodulator
from pagerx.dsp.iq import IQConverter
from pagerx.dsp.waveform import WaveformScope
from pagerx.models.message import PagerMessage
from pagerx.radio.squelch import SquelchGate


class PagerMonitor:
    def __init__(self, channels: tuple[PagerChannel, ...], *, backend: str = "hackrf") -> None:
        self.channels = channels
        self._backend = backend
        self.selected_index = 0
        self.pocsag = PocsagDecoder()
        self.flex = FlexDecoder()
        self.waveform = WaveformScope()
        self.squelch = SquelchGate()
        self.level = 0.0

    def set_channels(self, channels: tuple[PagerChannel, ...]) -> None:
        self.channels = channels
        if not channels:
            self.selected_index = 0
            return
        self.selected_index = min(self.selected_index, len(channels) - 1)

    def selected_channel(self) -> PagerChannel:
        return self.channels[self.selected_index]

    def channel_up(self) -> None:
        if self.channels:
            self.selected_index = max(0, self.selected_index - 1)

    def channel_down(self) -> None:
        if self.channels:
            self.selected_index = min(len(self.channels) - 1, self.selected_index + 1)

    @property
    def gate_open(self) -> bool:
        return self.squelch.gate_open

    def _pocsag_protocols(self, protocols: set[str]) -> list[str]:
        ordered = ("POCSAG1200", "POCSAG512", "POCSAG2400")
        enabled = {p.upper() for p in protocols if p.upper().startswith("POCSAG")}
        return [proto for proto in ordered if proto in enabled]

    def process_iq(self, chunk: bytes, now: float) -> list[PagerMessage]:
        iq = IQConverter.from_radio_bytes(chunk, self._backend)
        if iq.size == 0:
            return []
        channel = self.selected_channel()
        protocols = {p.upper() for p in channel.protocols}
        level_demod = FSKDemodulator.for_baud(POCSAG_PROTOCOL_BAUD["POCSAG1200"])
        disc = level_demod.discriminator(iq)
        gated, level, gate_open = self.squelch.gate_audio(disc)
        self.level = level
        self.waveform.feed(gated)
        if not gate_open:
            return []

        messages: list[PagerMessage] = []
        seen: set[tuple[str, str, str]] = set()
        for proto in self._pocsag_protocols(protocols):
            baud = POCSAG_PROTOCOL_BAUD[proto]
            bits = FSKDemodulator.for_baud(baud).demodulate_bits(iq)
            for msg in self.pocsag.decode_bits(
                bits, timestamp=now, freq_mhz=channel.freq_mhz, protocol=proto
            ):
                key = (msg.protocol, msg.capcode, msg.text)
                if key in seen:
                    continue
                seen.add(key)
                messages.append(msg)
        if "FLEX" in protocols:
            flex_bits = FSKDemodulator.for_baud(1600).demodulate_bits(iq)
            for msg in self.flex.decode_bits(
                flex_bits, timestamp=now, freq_mhz=channel.freq_mhz
            ):
                key = (msg.protocol, msg.capcode, msg.text)
                if key in seen:
                    continue
                seen.add(key)
                messages.append(msg)
        return messages
