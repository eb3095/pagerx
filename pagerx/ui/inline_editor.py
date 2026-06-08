"""Non-blocking inline field editor for the scanner dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pagerx.config import PagerChannel

EditField = Literal["name", "description"]


@dataclass
class InlineEditor:
    field: EditField | None = None
    buffer: str = ""
    channel_id: str = ""

    @property
    def active(self) -> bool:
        return self.field is not None

    def start(self, field: EditField, channel: PagerChannel) -> bool:
        if not channel.discovered:
            return False
        self.field = field
        self.channel_id = channel.channel_id
        self.buffer = channel.name if field == "name" else channel.description
        return True

    def clear(self) -> None:
        self.field = None
        self.buffer = ""
        self.channel_id = ""

    def label(self) -> str:
        if self.field == "name":
            return "Name"
        if self.field == "description":
            return "Description"
        return ""

    def handle(
        self, event: str
    ) -> tuple[Literal["continue", "save", "cancel"], str, EditField | None, str]:
        if event == "cancel":
            self.clear()
            return "cancel", "", None, ""
        if event == "save":
            value = self.buffer.strip()
            field = self.field
            channel_id = self.channel_id
            self.clear()
            return "save", value, field, channel_id
        if event == "backspace":
            self.buffer = self.buffer[:-1]
            return "continue", "", None, ""
        if event.startswith("char:"):
            self.buffer += event[5:]
            return "continue", "", None, ""
        return "continue", "", None, ""
