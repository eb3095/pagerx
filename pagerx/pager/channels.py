"""Pager channel parsing, merge, and config mutations."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, MutableMapping, Sequence

from pagerx.config import DEFAULT_PROTOCOLS, PagerChannel

DEFAULT_CHANNEL_PROTOCOLS = list(DEFAULT_PROTOCOLS)


def channel_id_for_freq(freq_mhz: float, *, prefix: str = "disc") -> str:
    label = f"{freq_mhz:.4f}".rstrip("0").rstrip(".")
    return f"{prefix}-{label.replace('.', '-')}"


def channel_from_dict(
    data: Mapping[str, Any],
    *,
    discovered: bool = False,
) -> PagerChannel:
    freq_mhz = float(data["freq_mhz"])
    channel_id = str(data.get("id") or channel_id_for_freq(freq_mhz))
    name = str(data.get("name") or f"{freq_mhz:.4f} MHz")
    description = str(data.get("description") or "")
    protocols = tuple(str(p) for p in data.get("protocols") or DEFAULT_CHANNEL_PROTOCOLS)
    return PagerChannel(
        channel_id=channel_id,
        name=name,
        freq_mhz=freq_mhz,
        description=description,
        protocols=protocols,
        discovered=discovered,
    )


def channel_to_dict(channel: PagerChannel) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": channel.channel_id,
        "name": channel.name,
        "freq_mhz": round(channel.freq_mhz, 4),
        "description": channel.description,
        "protocols": list(channel.protocols),
    }
    return payload


def discovery_entry(
    freq_mhz: float,
    *,
    score_db: float,
    pocsag_hint: bool = False,
) -> dict[str, Any]:
    hint = " · POCSAG sync hint" if pocsag_hint else ""
    return {
        "id": channel_id_for_freq(freq_mhz),
        "name": f"{freq_mhz:.4f} MHz",
        "freq_mhz": round(freq_mhz, 4),
        "description": f"Discovered carrier (+{score_db:.1f} dB){hint}",
        "protocols": list(DEFAULT_CHANNEL_PROTOCOLS),
        "score_db": round(score_db, 1),
    }


def merge_channel_lists(
    pager_channels: Sequence[Mapping[str, Any]] | None,
    discovered_channels: Sequence[Mapping[str, Any]] | None,
) -> tuple[PagerChannel, ...]:
    preset_freqs: set[float] = set()
    merged: list[PagerChannel] = []
    for raw in pager_channels or ():
        channel = channel_from_dict(raw, discovered=False)
        merged.append(channel)
        preset_freqs.add(round(channel.freq_mhz, 4))
    for raw in discovered_channels or ():
        channel = channel_from_dict(raw, discovered=True)
        if round(channel.freq_mhz, 4) in preset_freqs:
            continue
        merged.append(channel)
    return tuple(merged)


def find_channel_index(
    entries: list[dict[str, Any]],
    channel: PagerChannel,
) -> int | None:
    for idx, raw in enumerate(entries):
        if str(raw.get("id")) == channel.channel_id:
            return idx
        if round(float(raw["freq_mhz"]), 4) == round(channel.freq_mhz, 4):
            return idx
    return None


def update_channel_entry(
    entries: list[dict[str, Any]],
    channel: PagerChannel,
    *,
    name: str | None = None,
    description: str | None = None,
) -> bool:
    idx = find_channel_index(entries, channel)
    if idx is None:
        return False
    if name is not None:
        entries[idx]["name"] = name
    if description is not None:
        entries[idx]["description"] = description
    return True


def remove_channel_entry(
    entries: list[dict[str, Any]],
    channel: PagerChannel,
) -> bool:
    idx = find_channel_index(entries, channel)
    if idx is None:
        return False
    entries.pop(idx)
    return True


def append_discovered_entries(
    existing: list[dict[str, Any]],
    new_entries: Iterable[Mapping[str, Any]],
    *,
    preset_freqs: Iterable[float],
) -> list[dict[str, Any]]:
    known = {round(float(item["freq_mhz"]), 4) for item in existing}
    known.update(round(freq, 4) for freq in preset_freqs)
    added: list[dict[str, Any]] = []
    for raw in new_entries:
        freq = round(float(raw["freq_mhz"]), 4)
        if freq in known:
            continue
        known.add(freq)
        added.append(dict(raw))
    return added
